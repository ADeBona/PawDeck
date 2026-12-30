#!/usr/bin/env python3
"""PawDeck LAN server for Windows."""
import hashlib
import access
import sources
from access import save as save_json
import transport
from language import LANGUAGES, Language, windows_language
import socket
import ssl
import re
from html import escape
import ipaddress
import json
import logging
import logging.handlers
import os
import sys
import threading
import time
import urllib.parse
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
    "language": "en",
    "theme": "dark", "accentMode": "cover", "color": "#8eefca",
    **sources.DEFAULTS,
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


first_start = not CONFIG_FILE.exists()
config = access.settings(CONFIG_FILE, {**DEFAULT_CONFIG, "language": windows_language()} if first_start else DEFAULT_CONFIG)
PORT = config["port"]
if config.get("legacy_bridge"):
    ets2.LEGACY_BRIDGE = config["legacy_bridge"]
    minecraft.BRIDGES.add(ets2.LEGACY_BRIDGE.lower())
auth = access.Access(SECRETS_FILE)
fingerprints = {}


backend = Backend(config)
custom.FILE = CONFIG_FILE.with_name("buttons.json")


lock = threading.Lock()
state = {"media": {"status": "closed"}, "media_at": 0.0, "volume": None, "mixer": [], "stats": []}
last_seen = player_seen = 0.0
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
            selection = tuple(config[k] for k in ("prefer_player","webSession","homeMedia"))
            media = guarded(backend.media, {"status": "idle"})
            at = time.time()
            preferred = media if media.get("preferred") or config["homeMedia"]=="preferred" else (
                guarded(backend.preferred, {"status":"closed"}) if at-player_seen<5 else {"status":"closed"})
            volume, mixer = guarded(backend.volume), guarded(backend.mixer, [])
            ctx = guarded(backend.context)
            with lock:
                if selection == tuple(config[k] for k in ("prefer_player","webSession","homeMedia")):
                    state.update(preferred=preferred, media=media, media_at=at)
                state.update(volume=volume, mixer=mixer, ctx=ctx)
        elif not idle:
            idle=True
            with lock:
                state.update(media={"status":"closed"},preferred={"status":"closed"})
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
    return {k:config[k] for k in ("name","theme","accentMode","color","language",*sources.OPTIONS)}

def customize(body):
    name=body.get("name")
    if not isinstance(name,str) or not 1<=len(name.strip())<=24 or not name.isprintable():
        raise ValueError()
    if body.get('theme') not in ('dark','light') or body.get('accentMode') not in ('cover','fixed') or body.get('color') not in PALETTE:
        raise ValueError()
    global translate
    language=body.get("language",config["language"])
    if language not in LANGUAGES:
        raise ValueError()
    with lock:
        candidate={**config,'language':language,'name':name.strip(),'theme':body['theme'],'accentMode':body['accentMode'],'color':body['color']}
        for key, choices in sources.OPTIONS.items():
            value = body.get(key, config[key])
            if value not in choices:
                raise ValueError()
            candidate[key] = value
        if any(config[k] != candidate[k] for k in ("prefer_player", "webSession", "homeMedia")):
            state.update(preferred={"status":"closed"}, media={"status":"closed"})
            wake.set()
        save_json(CONFIG_FILE,candidate)
        config.update(candidate)
        if translate.code != language:
            translate = Language(WEB,language)  # The new page version makes every tablet reload.
            page_version.stamps = None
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


def catalog_loop():
    while True:
        if active():
            guarded(sources.catalog.scan)
            time.sleep(60)
        else:
            time.sleep(2)


def game_loop():
    while True:
        if active():
            game = guarded(ets2.status)
            mc = guarded(minecraft.status)
            signature = guarded(custom.signature, "")
            with lock:
                state.update(ets2=game, minecraft=mc, buttons=signature)
        time.sleep(.8 if active() else 1.5)


def snapshot(player_only=False):
    with lock:
        media = dict(state.get("preferred",{"status":"closed"}) if player_only else state["media"])
        if media["status"] == "playing":
            media["pos"] = media["pos"] + int((time.time() - state["media_at"]) * 1000)
            if media["dur"]:
                media["pos"] = min(media["dur"], media["pos"])
        key = media.pop("art_key", "")
        media["art"] = "/art?k=" + urllib.parse.quote(key, safe="") if key else ""
        return {"launchers": sources.catalog.public() if sources.catalog.scanned else None,
                "appearance":appearance(),"buttons": state.get("buttons",""),"minecraft": state.get("minecraft"), "ets2": state.get("ets2"), "ctx": state.get("ctx"), "media": media, "volume": state["volume"], "mixer": state["mixer"], "name": config["name"],
                "stats": [localized(item) for item in state["stats"]]}


def localized(item):
    """Translate the texts of a reading, such as "Network" and "of 16 GB"."""
    note = item.get("note","")
    if note.startswith("of "):
        note = translate("of ")+note[3:]
    return {**item,"label":translate(item["label"]),**({"note":note} if note else {})}


allowed_hosts = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
lan_servers = {}


WEB = ROOT / "web"
translate = Language(WEB,config["language"])
ASSETS = {"/dashboard.css": "text/css", "/dashboard.js": "text/javascript", "/symbols.js": "text/javascript", "/request.js": "text/javascript"}

def page_version():
    """Invalidate the tablet when any part of the interface is updated."""
    paths = [WEB / "dashboard.html", *(WEB / url[1:] for url in ASSETS)]
    stamps = tuple(path.stat().st_mtime_ns for path in paths)
    if getattr(page_version, "stamps", None) != stamps:
        page_version.tag = hashlib.sha256(b"\0".join(translate.page(path.name).encode() for path in paths)).hexdigest()[:12]
        page_version.stamps = stamps
    return page_version.tag



def connect_page():
    pin = auth.current_pin()
    codes = []
    for ip in list(lan_servers):
        address = f"https://{ip}:{PORT}/"
        code = segno.make(address, error="m", micro=False).svg_inline(omitsize=True) if segno and pin else ""
        codes.append(f"<figure>{code}<figcaption>{address}</figcaption><code>SHA-256 {fingerprints.get(ip,'')}</code></figure>")
    waiting = "<p>Connect this PC to your network. Its address appears here.</p>"
    hint = "This PC is on more than one network. If a code does not open, try the next one." if len(codes) > 1 else ""
    html = translate.page("connect.html")
    seconds = max(0,int(auth.until-time.monotonic())) if pin else 0
    return html.replace("__CODES__", "".join(codes) or waiting).replace("__HINT__", translate(hint)).replace("__PIN__", pin or translate("Closed")).replace("__SECONDS__",str(seconds))


def unlocked():
    """Only allow remote use on the interactive Windows desktop."""
    import ctypes as c
    user = c.WinDLL("user32")
    user.OpenInputDesktop.restype = c.c_void_p
    desktop = user.OpenInputDesktop(0,False,1)
    if not desktop:
        return False
    try:
        name = c.create_unicode_buffer(128)
        n = c.c_ulong()
        return bool(user.GetUserObjectInformationW(c.c_void_p(desktop),2,name,c.sizeof(name),c.byref(n)) and name.value.lower()=="default")
    finally:
        user.CloseDesktop(c.c_void_p(desktop))


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "deck"
    sys_version = ""
    timeout = 12

    def log_message(self, *args):
        pass

    def send(self, code, body=b"", kind="application/json", extra=(), cache="no-store"):
        if isinstance(body,dict):
            for field in ("error","note"):
                if isinstance(body.get(field),str):
                    body[field]=translate(body[field])
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", cache),
                     ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy","no-referrer"),
                     ("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"), ("X-Frame-Options", "DENY"), *extra):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def trusted(self):
        ip = ipaddress.ip_address(self.client_address[0])
        hosts = self.headers.get_all("Host", [])
        if len(hosts)!=1 or hosts[0] not in allowed_hosts or not ip.is_private:
            return False
        local = self.local()
        protocol = "http://" if local else "https://"
        if not local and (not isinstance(self.connection,ssl.SSLSocket) or not unlocked()):
            return False
        origin = protocol + hosts[0]
        return self.headers.get_all("Origin",[origin]) == [origin] and self.headers.get("Sec-Fetch-Site")!="cross-site"

    def local(self):
        return (ipaddress.ip_address(self.client_address[0]).is_loopback and
                self.server.server_address[0]=="127.0.0.1" and self.headers.get("Host","").split(":")[0] in ("localhost","127.0.0.1"))

    def identity(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
            key = "paw_admin" if self.local() else "__Host-paw"
            if key in c:
                return auth.session(c[key].value,self.local())
        except (ValueError,TypeError):
            pass
        return None

    def admin(self):
        return self.local() and (self.identity() or {}).get("role")=="admin"

    def denied(self):
        return self.send(403,{"error":"Use the PawDeck tray menu on the PC."})

    def do_GET(self):
        try:
            return self.get_page()
        except (OSError,ValueError,TypeError,KeyError,RuntimeError,RecursionError):
            return self.send(503,{"error":"Service unavailable."})

    def get_page(self):
        global last_seen, player_seen
        if not self.trusted():
            return self.send(403, {"error": "Access denied"})
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        user = self.identity()
        if url.path=="/request.js":
            return self.send(200,translate.page("request.js").encode(),"text/javascript; charset=utf-8")
        if url.path=="/local" and self.local():
            return self.send(200,translate.page("local.html").encode(),"text/html; charset=utf-8")
        if url.path in ("/connect","/devices","/buttons","/api/devices","/api/editor"):
            if not self.admin():
                return self.denied()
            if url.path=="/api/devices":
                return self.send(200,{"devices":auth.listed()})
            if url.path=="/connect":
                return self.send(200,connect_page().encode(),"text/html; charset=utf-8")
            if url.path in ("/devices","/buttons"):
                return self.send(200,translate.page(url.path[1:]+".html").encode(),"text/html; charset=utf-8")
        if url.path == "/":
            if not user:
                page="local.html" if self.local() else "pair.html"
                return self.send(200,translate.page(page).encode(),"text/html; charset=utf-8")
            html = translate.page("dashboard.html").replace("__VERSION__",page_version()).replace("__DECK_NAME__",escape(config["name"]))
            return self.send(200, html.encode(), "text/html; charset=utf-8")
        if not user:
            return self.send(401, {"error": "Pairing required"})
        try:
            if url.path in ASSETS:
                return self.send(200,translate.page(url.path[1:]).encode(),ASSETS[url.path]+"; charset=utf-8")
            if url.path == "/api/state":
                if q.get("v") != page_version():
                    return self.send(401, {"error": "Reload required"})
                was_active, last_seen = active(), time.time()
                player_only=q.get("player") in ("preferred","spotify")
                start_player=player_only and last_seen-player_seen>=5
                if player_only: player_seen=last_seen
                if not was_active or start_player:
                    wake.set()
                return self.send(200,dict(snapshot(player_only),access=user))
            if url.path == "/room.jpg":
                return self.send(200, (WEB/"room.jpg").read_bytes(), "image/jpeg", cache="private, max-age=604800")
            if url.path == "/api/buttons":
                return self.send(200, {"buttons": custom.public()})
            if url.path == "/api/editor" and self.admin():
                found = custom.drafts()
                return self.send(200, {"buttons": found, "missing": custom.missing(found), "limits": [custom.MAX_BUTTONS, custom.MAX_STEPS],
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
        except (OSError, ValueError, KeyError, RuntimeError) as e:
            log.warning("[GET %s] %s: %s", url.path, type(e).__name__, e)
            return self.send(502, {"error": "Service unavailable"})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        try:
            self.submit()
        except (ValueError,TypeError,OverflowError,RecursionError,KeyError):
            self.send(400,{"error":"Invalid request."})
        except (OSError,RuntimeError):
            self.send(503,{"error":"The PC is busy. Please retry."})

    def submit(self):
        lengths=self.headers.get_all("Content-Length",[])
        if len(lengths)!=1 or not re.fullmatch("[0-9]{1,6}",lengths[0]) or "Transfer-Encoding" in self.headers:
            self.close_connection=True
            return self.send(400,{"error":"Invalid request length."})
        length=int(lengths[0])
        if not 0 <= length <= (200_000 if self.path == "/api/editor" else 4096):
            self.close_connection = True
            return self.send(413, {"error": "Request too large"})
        raw = self.rfile.read(length)
        if len(raw)!=length:
            self.close_connection=True
            return self.send(400,{"error":"Incomplete request."})

        if not self.trusted() or self.headers.get_all("X-Deck",[])!=["1"]:
            return self.denied()
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return self.send(400, {"error": "Invalid request"})
        if self.path == "/api/local" and self.local():
            record=auth.redeem(str(body.get("key","")))
            if not record:return self.denied()
            token,page=record
            cookie=f"paw_admin={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=900"
            return self.send(200,{"page":page},extra=[("Set-Cookie",cookie)])
        if self.path == "/api/pair" and not self.local():
            status,token=auth.pair(self.client_address[0],body.get("pin"))
            if status!=200:return self.send(status,{"error":token})
            cookie=f"__Host-paw={token}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={access.LIFETIME}"
            return self.send(200,{"ok":True},extra=[("Set-Cookie",cookie)])
        user=self.identity()
        if not user:
            return self.send(401,{"error":"Pairing required"})
        if self.path in ("/api/editor","/api/devices"):
            if not self.admin():return self.denied()
            if self.path=="/api/devices":
                auth.change(body.get("device"),body.get("action"))
                custom.cancel()
                return self.send(200,{"devices":auth.listed()})
        if user["role"]=="view":
            return self.send(403,{"error":"View only. Change access on the PC."})
        device=user["id"]
        if self.path=="/api/gps":
            preview=body.get("preview") is True
            if not auth.allow(device,"preview" if preview else "gps",5 if preview else .06):
                return self.send(429,{"error":"Please wait before refreshing the GPS."})
            if not preview and not self.admin() and not auth.crop_allowed(user,body.get("region")):
                return self.send(403,{"error":"Set the GPS crop with an approved preview first."})
            if preview and not self.admin() and not auth.take(device,"preview"):
                return self.send(403,{"error":"Allow one GPS preview in Devices on the PC first."})
        if self.path=="/api/crop":
            auth.set_crop(device,body.get("game"),body.get("region"))
            return self.send(200,{"ok":True})
        if self.path=="/api/litematica" and "apply" in body and not self.admin() and not auth.take(device,"setup"):
            return self.send(403,{"error":"Allow one Minecraft change in Devices on the PC first."})
        if self.path=="/api/action" and body.get("id") in ("button","cancel_button") and not user["macros"]:
            return self.send(403,{"error":"Enable macros for this tablet in Devices on the PC."})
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
            if jpeg and preview:auth.open_crop(device)
            return self.send(200,jpeg,"image/jpeg",extra=(("X-Deck-Lights", str(ets2.lights(ets2.running()))),)) if jpeg else self.send(204)
        if self.path == "/api/editor":
            if body.get("test") is True:
                try:
                    custom.test(body.get("button"))
                    return self.send(200,{"ok":True})
                except (RuntimeError,ValueError) as error:
                    return self.send(400,{"error":str(error)})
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

    def action(self, body):
        """Execute only actions supported by the backend."""
        try:
            if body.get("id") == "open_launcher":
                note = sources.catalog.open(config["mcLauncher"])
            elif body.get("id") == "open_player":
                note = sources.catalog.music(config["prefer_player"])
            elif body.get("id")=="litematica":
                note = minecraft.command(str(body.get("value", "")))
            elif body.get("id") == "button":
                note = custom.press(str(body.get("value", "")))
            elif body.get("id") == "cancel_button":
                custom.cancel()
                note = "Stop requested."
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
    tls = None

    def __init__(self,*args,**kwargs):
        self.slots=threading.BoundedSemaphore(32)
        super().__init__(*args,**kwargs)

    def process_request(self,request,address):
        if not self.slots.acquire(False):
            return self.shutdown_request(request)
        try:
            super().process_request(request,address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self,request,address):
        try:
            if self.tls:
                request.settimeout(4)
                if request.recv(1,socket.MSG_PEEK) not in (b"",b"\x16"):
                    return self.point_to_https(request)
                request=self.tls.wrap_socket(request,server_side=True)
            super().process_request_thread(request,address)
        except OSError:
            request.close()
        finally:
            self.slots.release()

    def point_to_https(self,request):
        """Browsers open a typed address as plain HTTP. Send them to the encrypted one, and nothing else."""
        try:
            request.recv(8192)
            ip,port = self.server_address
            request.sendall(f"HTTP/1.1 307 Temporary Redirect\r\nLocation: https://{ip}:{port}/\r\nContent-Length: 0\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n".encode())
        finally:
            self.shutdown_request(request)

    allow_reuse_address = os.name != "nt"


def follow_network(servers):
    """Serve the current local addresses. Keep the last ones while the PC is offline."""
    wanted = guarded(lan_addresses, [])
    for ip in wanted:
        if ip in servers:
            continue
        try:
            ctx,fp = transport.context(DATA/"tls",ip)
            server = Server((ip, PORT), Handler)
            server.tls = ctx
            fingerprints[ip] = fp
            servers[ip] = server
        except OSError as e:
            log.warning("[network] %s: %s", ip, e)
            continue
        allowed_hosts.add(f"{ip}:{PORT}")
        threading.Thread(target=servers[ip].serve_forever, daemon=True).start()
        log.info("Open this address on the tablet https://%s:%s", ip, PORT)
    for ip in [ip for ip in servers if wanted and ip not in wanted]:
        old = servers.pop(ip)
        allowed_hosts.discard(f"{ip}:{PORT}")
        old.shutdown()
        old.server_close()


def lan_loop():
    while True:
        guarded(lambda:follow_network(lan_servers))
        time.sleep(10)


def main():
    try:
        local = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        log.error("Port %s is already in use. Check if PawDeck is already running.", PORT)
        return 1
    for target in (media_loop, stats_loop, game_loop, catalog_loop, lan_loop):
        threading.Thread(target=target, daemon=True).start()
    try:
        local.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.modules["server"] = sys.modules[__name__]
    import tray
    sys.exit(tray.main())
