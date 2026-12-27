#!/usr/bin/env python3
"""Pannello da tablet: il computer serve la pagina, il tablet la mostra.

Questo file e' la parte comune (rete, PIN). Tutto cio' che dipende dal
sistema operativo sta in backend_windows.py oppure backend_mac.py.
"""
import hashlib
import hmac
import importlib
import ipaddress
import json
import logging
import logging.handlers
import os
import secrets
import socket
import sys
import threading
import time
import urllib.parse
import truck
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_FILE = ROOT / "config.json"
SECRETS_FILE = ROOT / "secrets.json"
DEFAULT_CONFIG = {
    "port": 8787,
    "name": "TIMO Deck",
    "theme": "dark", "accentMode": "cover", "color": "#8eefca",
    "prefer_player": "spotify",      # se suonano piu' programmi, vince questo
    "sensors_url": "http://127.0.0.1:8085/data.json",  # LibreHardwareMonitor (solo Windows)
    "hot": {"cpu": 85, "gpu": 83},   # gradi oltre i quali il numero diventa rosso
}

log = logging.getLogger("deck")
log.setLevel(logging.INFO)
_file = logging.handlers.RotatingFileHandler(ROOT / "deck.log", maxBytes=300_000, backupCount=1, encoding="utf-8")
_file.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
log.addHandler(_file)
if sys.stdout is not None:  # con pythonw non c'e' una finestra in cui scrivere
    log.addHandler(logging.StreamHandler(sys.stdout))


# ---------- configurazione ----------

def load_json(path):
    try:
        return json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        log.error("%s non e' scritto bene: %s", path.name, e)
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
if not secret:
    secret = {"pin": f"{secrets.randbelow(10**6):06d}", "token": secrets.token_urlsafe(32)}
    save_json(SECRETS_FILE, secret, 0o600)

backend = importlib.import_module(
    os.environ.get("DECK_BACKEND") or ("backend_windows" if os.name == "nt" else "backend_mac")
).Backend(config)


# ---------- letture periodiche, solo mentre un pannello e' aperto ----------

lock = threading.Lock()
state = {"media": {"status": "closed"}, "media_at": 0.0, "volume": None, "mixer": [], "stats": []}
last_seen = spotify_seen = 0.0
wake = threading.Event()
_last_error = {}


def guarded(fn, fallback=None):
    """Un sensore che fallisce non deve fermare gli altri; ogni errore va nel log una volta sola."""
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


def snapshot(spotify_only=False):
    game = guarded(truck.status)
    import litematica
    mc = guarded(litematica.status)
    with lock:
        media = dict(state.get("spotify",{"status":"closed"}) if spotify_only else state["media"])
        if media["status"] == "playing":
            media["pos"] = media["pos"] + int((time.time() - state["media_at"]) * 1000)
            if media["dur"]:
                media["pos"] = min(media["dur"], media["pos"])
        key = media.pop("art_key", "")
        media["art"] = "/art?k=" + urllib.parse.quote(key, safe="") if key else ""
        return {"appearance":appearance(),"minecraft": mc, "ets2": game, "ctx": state.get("ctx"), "media": media, "volume": state["volume"], "mixer": state["mixer"], "name": config["name"],
                "stats": state["stats"]}


# ---------- HTTP ----------

pin_fails = []
allowed_hosts = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}


def page_version():
    """Cambia quando modifichi deck.html: il tablet se ne accorge e si ricarica da solo."""
    return hashlib.sha1((ROOT / "deck.html").read_bytes()).hexdigest()[:10]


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
        """Solo rete locale, e solo se la pagina e' stata aperta con l'indirizzo di questo computer."""
        ip = ipaddress.ip_address(self.client_address[0])
        return (ip.is_private or ip.is_loopback) and self.headers.get("Host", "") in allowed_hosts

    def paired(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except Exception:
            return False
        return "deck" in c and hmac.compare_digest(c["deck"].value.encode(), secret["token"].encode())

    def do_GET(self):
        global last_seen, spotify_seen
        if not self.trusted():
            return self.send(403, {"error": "non consentito"})
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        if url.path == "/":
            if not self.paired():
                return self.send(200, (ROOT / "pair.html").read_bytes(), "text/html; charset=utf-8")
            html = (ROOT / "deck.html").read_text("utf-8").replace("__VERSION__", page_version())
            return self.send(200, html.encode(), "text/html; charset=utf-8")
        if not self.paired():
            return self.send(401, {"error": "serve il PIN"})
        try:
            if url.path == "/api/state":
                if q.get("v") != page_version():
                    return self.send(401, {"error": "pagina da ricaricare"})
                was_active, last_seen = active(), time.time()
                spotify_only=q.get("player")=="spotify"
                start_player=spotify_only and last_seen-spotify_seen>=5
                if spotify_only: spotify_seen=last_seen
                if not was_active or start_player:
                    wake.set()
                return self.send(200, snapshot(spotify_only))
            if url.path in {"/icons/"+n+".png" for n in ("Discord","Spotify","Telegram","Brave","Steam","EpicGames","TimoDeck","File","Impostazioni")}:
                icon=ROOT / "icons" / url.path.split("/")[-1]
                return self.send(200,icon.read_bytes(),"image/png",cache="private, max-age=604800")
            if url.path.startswith("/mixicon/"):
                icon=backend.mixer_icons.get(url.path)
                if icon:
                    return self.send(200,icon,"image/png",cache="private, max-age=86400")
            if url.path == "/art":
                art = backend.art(q.get("k", ""))
                if art:
                    return self.send(200, art[0], art[1], cache="private, max-age=86400")
        except (OSError, ValueError, KeyError) as e:
            log.warning("[GET %s] %s: %s", url.path, type(e).__name__, e)
            return self.send(502, {"error": "servizio non raggiungibile"})
        self.send(404, {"error": "non trovato"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 <= length <= 4096:
            self.close_connection = True
            return self.send(413, {"error": "troppo grande"})
        raw = self.rfile.read(length)
        # L'intestazione X-Deck impedisce ad altri siti di inviare comandi al posto tuo.
        if not self.trusted() or self.headers.get("X-Deck") != "1":
            return self.send(403, {"error": "non consentito"})
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return self.send(400, {"error": "richiesta non valida"})
        if self.path == "/api/pair":
            return self.pair(body)
        if not self.paired():
            return self.send(401, {"error": "serve il PIN"})
        if self.path == "/api/appearance":
            try:
                return self.send(200,customize(body))
            except ValueError:
                return self.send(400,{"error":"Nome o preferenze non validi."})
            except OSError:
                return self.send(500,{"error":"Impossibile salvare le impostazioni."})
        if self.path == "/api/litematica":
            import litematica
            try:
                return self.send(200,litematica.setup(body))
            except (KeyError,ValueError,TypeError):
                return self.send(400,{"error":"Istanza o configurazione non valida."})
            except RuntimeError as err:
                return self.send(409,{"error":str(err)})
            except Exception:
                return self.send(500,{"error":"Controlla i file di configurazione di Prism."})
        if self.path == "/api/gps":
            try:
                jpeg = truck.gps(body)
            except ValueError:
                return self.send(400,{"error":"Riquadro non valido"})
            except RuntimeError as exc:
                return self.send(409,{"error":str(exc)})
            except Exception as exc:
                log.warning("[GPS] %s: %s",type(exc).__name__,exc)
                return self.send(503,{"error":"GPS non disponibile. Prova la modalità finestra senza bordi."})
            return self.send(200,jpeg,"image/jpeg",extra=(("X-Deck-Lights", str(truck.lights(truck.running()))),)) if jpeg else self.send(204)
        if self.path == "/api/library":
            try:
                return self.send(200,backend.library(body.get("kind"),body.get("offset",0)))
            except RuntimeError as e:
                return self.send(503,{"error":str(e)})
            except (TypeError,ValueError):
                return self.send(400,{"error":"Richiesta non valida"})
        if self.path == "/api/action":
            return self.action(body)
        self.send(404, {"error": "non trovato"})

    def pair(self, body):
        with lock:
            now = time.time()
            pin_fails[:] = [t for t in pin_fails if now - t < 60]
            blocked = len(pin_fails) >= 5
            good = not blocked and hmac.compare_digest(str(body.get("pin", "")).encode(), secret["pin"].encode())
            if not blocked and not good:
                pin_fails.append(now)
        if blocked:
            return self.send(429, {"error": "Troppi tentativi. Riprova tra un minuto."})
        if not good:
            return self.send(403, {"error": "PIN sbagliato"})
        cookie = f"deck={secret['token']}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000"
        self.send(200, {"ok": True}, extra=[("Set-Cookie", cookie)])

    def action(self, body):
        """Il backend accetta solo i comandi che conosce: da qui non si puo' eseguire altro."""
        try:
            if body.get("id")=="litematica":
                import litematica
                note = litematica.command(str(body.get("value", "")))
            else:
                note = backend.action(str(body.get("id", "")), body.get("value"))
        except KeyError:
            return self.send(404, {"error": "comando sconosciuto"})
        except (TypeError, ValueError):
            return self.send(400, {"error": "valore non valido"})
        except RuntimeError as e:  # messaggi pensati per chi usa il pannello
            return self.send(500, {"error": str(e)})
        except Exception as e:
            log.warning("[azione %s] %s: %s", body.get("id"), type(e).__name__, e)
            return self.send(500, {"error": "Comando non riuscito"})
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
    # Su Windows questa opzione permetterebbe a due copie di usare la stessa porta.
    allow_reuse_address = os.name != "nt"


def lan_ip():
    """Indirizzo sulla rete di casa. connect() su UDP non invia niente: sceglie solo la scheda di rete."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            ip = s.getsockname()[0]
        except OSError:
            return None
    addr = ipaddress.ip_address(ip)
    return ip if addr.is_private and not addr.is_loopback else None


def lan_loop():
    """All'avvio il Wi-Fi puo' non essere pronto, e l'indirizzo puo' cambiare: si adegua da solo."""
    current, server = None, None
    while True:
        ip = lan_ip()
        if ip and ip != current:
            try:
                new = Server((ip, PORT), Handler)
            except OSError as e:
                log.warning("[rete] %s: %s", ip, e)
            else:
                if server:
                    allowed_hosts.discard(f"{current}:{PORT}")
                    server.shutdown()
                    server.server_close()
                current, server = ip, new
                allowed_hosts.add(f"{ip}:{PORT}")
                threading.Thread(target=server.serve_forever, daemon=True).start()
                log.info("Sul tablet apri: http://%s:%s   ", ip, PORT)
        time.sleep(10)


def main():
    try:
        local = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        log.error("La porta %s e' gia' usata: il pannello e' forse gia' avviato.", PORT)
        return 1
    for target in (media_loop, stats_loop, lan_loop):
        threading.Thread(target=target, daemon=True).start()
    try:
        local.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
