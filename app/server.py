#!/usr/bin/env python3
"""PawDeck LAN server for Windows."""
import hashlib
import hmac
import ipaddress
import json
import logging
import logging.handlers
import os
import secrets
import sys
import threading
import time
import urllib.parse
import webbrowser
import ets2
import minecraft
from launchers import ICON_NAMES, ROW_LIMIT
from network import lan_addresses
from windows_controls import Backend
import custom
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import segno
except ImportError:  # An older environment still works, without the QR code.
    segno = None

ROOT = Path(__file__).resolve().parent
# An update replaces the whole folder of the installed app, so that version keeps your files in %APPDATA%.
DATA = Path(os.environ["APPDATA"]) / "PawDeck" if getattr(sys, "frozen", False) else ROOT
DATA.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = DATA / "config.json"
SECRETS_FILE = DATA / "secrets.json"
minecraft.GAME_FOLDERS = DATA / "minecraft-folders.json"
DEFAULT_CONFIG = {
    "port": 8787,
    "name": "PawDeck",
    "theme": "dark", "accentMode": "cover", "color": "#8eefca",
    "prefer_player": "spotify",
    "sensors_url": "http://127.0.0.1:8085/data.json",
    "hot": {"cpu": 85, "gpu": 83},
}

log = logging.getLogger("deck")
log.setLevel(logging.INFO)
_file = logging.handlers.RotatingFileHandler(DATA / "deck.log", maxBytes=300_000, backupCount=1, encoding="utf-8")
_file.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
log.addHandler(_file)
if sys.stdout is not None:
    log.addHandler(logging.StreamHandler(sys.stdout))


def load_json(path):
    try:
        return json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        log.error("Invalid JSON in %s (%s)", path.name, e)
        sys.exit(1)


def save_json(path, data, mode=0o644):
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


config = {**DEFAULT_CONFIG, **load_json(CONFIG_FILE)}
config.pop("city", None)
config.pop("disk", None)
save_json(CONFIG_FILE, config)
PORT = int(config["port"])

secret = load_json(SECRETS_FILE)
first_start = not secret
if first_start:
    secret = {"pin": f"{secrets.randbelow(10**6):06d}", "token": secrets.token_urlsafe(32)}
    save_json(SECRETS_FILE, secret, 0o600)

backend = Backend(config)
custom.FILE = CONFIG_FILE.with_name("buttons.json")


lock = threading.Lock()
state = {"media": {"status": "closed"}, "media_at": 0.0, "volume": None, "mixer": [], "stats": []}
last_seen = spotify_seen = 0.0
wake = threading.Event()
_last_error = {}


def guarded(fn, fallback=None):
    """Cache each distinct sensor error without stopping other data sources."""
    name = getattr(fn, "__name__", str(fn))
    try:
        value = fn()
        _last_error.pop(name, None)
        return value
    except Exception as e:
        text = f"[{name}] {type(e).__name__}: {e}"
        if _last_error.get(name) != text:
            _last_error[name] = text
            log.warning(text)
        return fallback


def active():
    return time.time() - last_seen < 10


def media_loop():
    idle=False
    while True:
        if active():
            idle=False
            media = guarded(backend.media, {"status": "idle"})
            at = time.time()
            spotify = media if media.get("app")=="Spotify" else (
                guarded(backend.spotify, {"status":"closed"}) if at-spotify_seen<5 else {"status":"closed"})
            volume, mixer = guarded(backend.volume), guarded(backend.mixer, [])
            ctx = guarded(backend.context)
            with lock:
                state.update(spotify=spotify, media=media, media_at=at, volume=volume, mixer=mixer, ctx=ctx)
        elif not idle:
            idle=True
            with lock:
                state.update(media={"status":"closed"},spotify={"status":"closed"})
            guarded(backend.rest)
        wake.wait(0.85 if active() else 5)
        wake.clear()


def stats_loop():
    while True:
        if active():
            stats = guarded(backend.stats, [])
            with lock:
                state["stats"] = stats
        time.sleep(2)


PALETTE = ("#8eefca","#83c5ff","#b7a3ff","#ff9ec7","#ff968c","#ffbf69","#ffe589","#adf184")
def appearance():
    return {k:config[k] for k in ("name","theme","accentMode","color")}

def customize(body):
    name=body.get("name")
    if not isinstance(name,str) or not 1<=len(name.strip())<=24 or not name.isprintable():
        raise ValueError()
    if body.get('theme') not in ('dark','light') or body.get('accentMode') not in ('cover','fixed') or body.get('color') not in PALETTE:
        raise ValueError()
    with lock:
        candidate={**config,'name':name.strip(),'theme':body['theme'],'accentMode':body['accentMode'],'color':body['color']}
        save_json(CONFIG_FILE,candidate)
        config.update(candidate)
        return appearance()


def choose_apps(ids):
    """Save the launcher row picked on a tablet. None brings back the one in launchers.py."""
    row = None if ids is None else backend.pick(ids)
    with lock:
        candidate = {**config, "apps": row}
        save_json(CONFIG_FILE, candidate)
        config.update(candidate)
        backend.show_row(row)
    return {"row": [app["id"] for app in backend.row]}


def snapshot(spotify_only=False):
    game = guarded(ets2.status)
    mc = guarded(minecraft.status)
    with lock:
        media = dict(state.get("spotify",{"status":"closed"}) if spotify_only else state["media"])
        if media["status"] == "playing":
            media["pos"] = media["pos"] + int((time.time() - state["media_at"]) * 1000)
            if media["dur"]:
                media["pos"] = min(media["dur"], media["pos"])
        key = media.pop("art_key", "")
        media["art"] = "/art?k=" + urllib.parse.quote(key, safe="") if key else ""
        return {"appearance":appearance(),"buttons": guarded(custom.signature, ""),"minecraft": mc, "ets2": game, "ctx": state.get("ctx"), "media": media, "volume": state["volume"], "mixer": state["mixer"], "name": config["name"],
                "stats": state["stats"]}


pin_fails = []
allowed_hosts = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
lan_servers = {}


WEB = ROOT / "web"
ASSETS = {"/dashboard.css": "text/css", "/dashboard.js": "text/javascript", "/symbols.js": "text/javascript"}

def page_version():
    """Invalidate the tablet when any part of the interface is updated."""
    paths = [WEB / "dashboard.html", *(WEB / url[1:] for url in ASSETS)]
    stamps = tuple(path.stat().st_mtime_ns for path in paths)
    if getattr(page_version, "stamps", None) != stamps:
        page_version.tag = hashlib.sha256(b"\0".join(path.read_bytes() for path in paths)).hexdigest()[:12]
        page_version.stamps = stamps
    return page_version.tag



def connect_page():
    """Show the address, the PIN and a QR code that holds both. Only this PC can open the page."""
    codes = []
    for ip in list(lan_servers):
        address = f"http://{ip}:{PORT}/"
        code = segno.make(f"{address}#pin={secret['pin']}", error="m", micro=False).svg_inline(omitsize=True) if segno else ""
        codes.append(f"<figure>{code}<figcaption>{address}</figcaption></figure>")
    waiting = "<p>Connect this PC to your network. Its address appears here.</p>"
    hint = "This PC is on more than one network. If a code does not open, try the next one." if len(codes) > 1 else ""
    html = (WEB / "connect.html").read_text("utf-8")
    return html.replace("__CODES__", "".join(codes) or waiting).replace("__HINT__", hint).replace("__PIN__", secret["pin"])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "deck"
    sys_version = ""
    timeout = 60

    def log_message(self, *args):
        pass

    def send(self, code, body=b"", kind="application/json", extra=(), cache="no-store"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", cache),
                     ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"), *extra):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def trusted(self):
        """Require a LAN client and an explicit, local Host header."""
        ip = ipaddress.ip_address(self.client_address[0])
        return (ip.is_private or ip.is_loopback) and self.headers.get("Host", "") in allowed_hosts

    def paired(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except Exception:
            return False
        return "deck" in c and hmac.compare_digest(c["deck"].value.encode(), secret["token"].encode())

    def local(self):
        """Accept only pages opened on this PC. A tablet can tap the custom buttons but not define them."""
        host = "http://" + self.headers.get("Host", "")
        return ipaddress.ip_address(self.client_address[0]).is_loopback and self.headers.get("Origin", host) == host

    def do_GET(self):
        global last_seen, spotify_seen
        if not self.trusted():
            return self.send(403, {"error": "Access denied"})
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        if url.path == "/connect":
            if not ipaddress.ip_address(self.client_address[0]).is_loopback:
                return self.send(403, {"error": "Open this page on the PC"})
            return self.send(200, connect_page().encode(), "text/html; charset=utf-8")
        if url.path == "/":
            if not self.paired():
                return self.send(200, (WEB / "pair.html").read_bytes(), "text/html; charset=utf-8")
            html = (WEB / "dashboard.html").read_text("utf-8").replace("__VERSION__", page_version())
            return self.send(200, html.encode(), "text/html; charset=utf-8")
        if url.path == "/buttons":
            if not self.local():
                return self.send(403, {"error": "Open this page on the PC"})
            page = "buttons.html" if self.paired() else "pair.html"
            return self.send(200, (WEB / page).read_bytes(), "text/html; charset=utf-8")
        if not self.paired():
            return self.send(401, {"error": "Pairing required"})
        try:
            if url.path in ASSETS:
                return self.send(200,(WEB / url.path[1:]).read_bytes(),ASSETS[url.path]+"; charset=utf-8")
            if url.path == "/api/state":
                if q.get("v") != page_version():
                    return self.send(401, {"error": "Reload required"})
                was_active, last_seen = active(), time.time()
                spotify_only=q.get("player")=="spotify"
                start_player=spotify_only and last_seen-spotify_seen>=5
                if spotify_only: spotify_seen=last_seen
                if not was_active or start_player:
                    wake.set()
                return self.send(200, snapshot(spotify_only))
            if url.path == "/api/buttons":
                return self.send(200, {"buttons": custom.public()})
            if url.path == "/api/editor" and self.local():
                return self.send(200, {"buttons": custom.buttons(), "limits": [custom.MAX_BUTTONS, custom.MAX_STEPS],
                                       "colors": custom.COLORS, "keys": sorted(custom.SCAN)})
            if url.path in {"/icons/"+n+".png" for n in ICON_NAMES}:
                icon=DATA / "icons" / url.path.split("/")[-1]
                if not icon.is_file(): icon=ROOT / "icons" / "PawDeck.png"
                return self.send(200,icon.read_bytes(),"image/png",cache="private, max-age=604800")
            if url.path == "/api/apps":
                return self.send(200, {"apps": backend.app_choices(), "row": backend.row, "limit": ROW_LIMIT})
            if url.path.startswith("/appicon/"):
                icon = backend.app_icon(url.path[9:].removesuffix(".png"))
                if icon:
                    return self.send(200, icon, "image/png", cache="private, max-age=86400")
            if url.path.startswith("/mixicon/"):
                icon=backend.mixer_icons.get(url.path)
                if icon:
                    return self.send(200,icon,"image/png",cache="private, max-age=86400")
            if url.path == "/api/outputs":
                return self.send(200, {"outputs": guarded(backend.outputs, [])})
            if url.path == "/art":
                art = backend.art(q.get("k", ""))
                if art:
                    return self.send(200, art[0], art[1], cache="private, max-age=86400")
        except (OSError, ValueError, KeyError) as e:
            log.warning("[GET %s] %s: %s", url.path, type(e).__name__, e)
            return self.send(502, {"error": "Service unavailable"})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 <= length <= (200_000 if self.path == "/api/editor" else 4096):
            self.close_connection = True
            return self.send(413, {"error": "Request too large"})
        raw = self.rfile.read(length)

        if not self.trusted() or self.headers.get("X-Deck") != "1":
            return self.send(403, {"error": "Access denied"})
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return self.send(400, {"error": "Invalid request"})
        if self.path == "/api/pair":
            return self.pair(body)
        if not self.paired():
            return self.send(401, {"error": "Pairing required"})
        if self.path == "/api/appearance":
            try:
                return self.send(200,customize(body))
            except ValueError:
                return self.send(400,{"error":"Invalid name or preferences."})
            except OSError:
                return self.send(500,{"error":"Unable to save settings."})
        if self.path == "/api/apps":
            try:
                reply = choose_apps(body["apps"])
                wake.set()
                return self.send(200, reply)
            except (KeyError, ValueError, TypeError):
                return self.send(400, {"error": "Choose from one to eight apps of the list."})
            except OSError:
                return self.send(500, {"error": "Unable to save settings."})
        if self.path == "/api/litematica":
            try:
                return self.send(200,minecraft.setup(body))
            except (KeyError,ValueError,TypeError):
                return self.send(400,{"error":"Invalid instance or configuration."})
            except RuntimeError as err:
                return self.send(409,{"error":str(err)})
            except Exception:
                return self.send(500,{"error":"Check the configured Minecraft folders."})
        if self.path == "/api/gps":
            try:
                jpeg = ets2.gps(body)
            except ValueError:
                return self.send(400,{"error":"Invalid crop"})
            except RuntimeError as exc:
                return self.send(409,{"error":str(exc)})
            except Exception as exc:
                log.warning("[GPS] %s: %s",type(exc).__name__,exc)
                return self.send(503,{"error":"GPS unavailable. Try borderless windowed mode."})
            return self.send(200,jpeg,"image/jpeg",extra=(("X-Deck-Lights", str(ets2.lights(ets2.running()))),)) if jpeg else self.send(204)
        if self.path == "/api/editor":
            if not self.local():
                return self.send(403, {"error": "Edit the buttons on the PC"})
            try:
                return self.send(200, {"buttons": custom.save(body.get("buttons"))})
            except ValueError as e:
                return self.send(400, {"error": str(e)})
            except OSError:
                return self.send(500, {"error": "Unable to save the buttons."})
        if self.path == "/api/library":
            try:
                return self.send(200,backend.library(body.get("kind"),body.get("offset",0)))
            except RuntimeError as e:
                return self.send(503,{"error":str(e)})
            except (TypeError,ValueError):
                return self.send(400,{"error":"Invalid request"})
        if self.path == "/api/action":
            return self.action(body)
        self.send(404, {"error": "Not found"})

    def pair(self, body):
        with lock:
            now = time.time()
            pin_fails[:] = [t for t in pin_fails if now - t < 60]
            blocked = len(pin_fails) >= 5
            good = not blocked and hmac.compare_digest(str(body.get("pin", "")).encode(), secret["pin"].encode())
            if not blocked and not good:
                pin_fails.append(now)
        if blocked:
            return self.send(429, {"error": "Too many attempts. Try again in a minute."})
        if not good:
            return self.send(403, {"error": "Incorrect PIN"})
        cookie = f"deck={secret['token']}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000"
        self.send(200, {"ok": True}, extra=[("Set-Cookie", cookie)])

    def action(self, body):
        """Execute only actions supported by the backend."""
        try:
            if body.get("id")=="litematica":
                note = minecraft.command(str(body.get("value", "")))
            elif body.get("id") == "button":
                note = custom.press(str(body.get("value", "")))
            elif body.get("id") == "button_editor":
                webbrowser.open(f"http://127.0.0.1:{PORT}/buttons#pin={secret['pin']}")
                note = "The editor is open on the PC"
            else:
                note = backend.action(str(body.get("id", "")), body.get("value"))
        except KeyError:
            return self.send(404, {"error": "Unknown action"})
        except (TypeError, ValueError):
            return self.send(400, {"error": "Invalid value"})
        except RuntimeError as e:
            return self.send(500, {"error": str(e)})
        except Exception as e:
            log.warning("[action %s] %s: %s", body.get("id"), type(e).__name__, e)
            return self.send(500, {"error": "Action failed"})
        wake.set()
        reply={"ok":True,"note":note}
        if body.get("id") in ("dc_mute","dc_deaf"):
            ctx=guarded(backend.context)
            if ctx and ctx.get("voice"):
                with lock:
                    state["ctx"]=ctx
                reply["ctx"]=ctx
        self.send(200,reply)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    allow_reuse_address = os.name != "nt"


def follow_network(servers):
    """Serve the current local addresses. Keep the last ones while the PC is offline."""
    wanted = guarded(lan_addresses, [])
    for ip in wanted:
        if ip in servers:
            continue
        try:
            servers[ip] = Server((ip, PORT), Handler)
        except OSError as e:
            log.warning("[network] %s: %s", ip, e)
            continue
        allowed_hosts.add(f"{ip}:{PORT}")
        threading.Thread(target=servers[ip].serve_forever, daemon=True).start()
        log.info("Open this address on the tablet http://%s:%s", ip, PORT)
    for ip in [ip for ip in servers if wanted and ip not in wanted]:
        old = servers.pop(ip)
        allowed_hosts.discard(f"{ip}:{PORT}")
        old.shutdown()
        old.server_close()


def lan_loop():
    while True:
        follow_network(lan_servers)
        time.sleep(10)


def main():
    try:
        local = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        log.error("Port %s is already in use. Check if PawDeck is already running.", PORT)
        return 1
    for target in (media_loop, stats_loop, lan_loop):
        threading.Thread(target=target, daemon=True).start()
    if first_start:
        webbrowser.open(f"http://127.0.0.1:{PORT}/connect")
    try:
        local.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
