"""Short-lived local capabilities, scoped devices and atomic settings."""
from collections import OrderedDict
from hashlib import sha256
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import tempfile
import sources
from language import LANGUAGES
import threading
import time
from urllib.parse import urlsplit

LIFETIME = 7 * 86400
WINDOW = 120
ROLES = ("view", "control")
log = logging.getLogger("deck")


def atomic(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as f:
        tmp = Path(f.name)
    try:
        with tmp.open("wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def save(path, data):
    atomic(path, (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


def read(path):
    if not path.exists():
        return {}
    try:
        if path.stat().st_size <= 256000:
            obj = json.loads(path.read_bytes())
            if isinstance(obj, dict):
                return obj
    except (ValueError, RecursionError):
        pass
    backup = path.with_suffix("." + secrets.token_hex(5) + ".bak")
    path.replace(backup)
    log.warning("Invalid %s. Saved a local backup.", path.name)
    return {}


def sensor_url(value):
    # The sensor reader never follows redirects or uses the system proxy.
    if not isinstance(value, str) or not re.fullmatch(r"http://(?:localhost|127\.0\.0\.1):[0-9]{1,5}/data\.json", value):
        raise ValueError("Use the local sensor endpoint.")
    port = urlsplit(value).port
    if not port or port < 1024:
        raise ValueError("Invalid sensor port.")
    return f"http://127.0.0.1:{port}/data.json"


def settings(path, defaults):
    source = read(path)
    out = defaults.copy()
    for key, choices in (("accentMode", ("cover","fixed")), ("theme", ("dark","light"))):
        if source.get(key) in choices:
            out[key] = source[key]
    for key, choices in sources.OPTIONS.items():
        if source.get(key) in choices:
            out[key] = source[key]
    value = source.get("name")
    if isinstance(value, str) and value.strip() and len(value)<=24 and value.isprintable():
        out["name"] = value.strip()
    if source.get("language") in LANGUAGES:
        out["language"]=source["language"]
    legacy=source.get("legacy_bridge")
    if isinstance(legacy,str) and re.fullmatch(r"[a-zA-Z0-9_]{2,32}",legacy):
        out["legacy_bridge"]=legacy
    color = source.get("color")
    if isinstance(color,str) and re.fullmatch(r"#[a-fA-F0-9]{6}", color):
        out["color"] = color
    port = source.get("port")
    if type(port) is int and 1024 <= port <= 65535:
        out["port"] = port
    hot = source.get("hot")
    if isinstance(hot,dict) and all(type(hot.get(k)) is int and 1 <= hot[k] <= 150 for k in ("cpu","gpu")):
        out["hot"] = {k:hot[k] for k in ("cpu","gpu")}
    try:
        out["sensors_url"] = sensor_url(source.get("sensors_url"))
    except ValueError:
        pass
    apps = source.get("apps")
    if isinstance(apps,list) and 1 <= len(apps) <= 8:
        out["apps"] = [a for a in apps if (isinstance(a,str) and len(a)<=64) or
                       (isinstance(a,dict) and all(isinstance(a.get(k),str) and a[k].isprintable()
                       and 1<=len(a[k])<=512 for k in ("name","app")))]
    if source and source != out:
        atomic(path.with_suffix(".before-update.bak"),path.read_bytes())
    if source != out:
        save(path,out)
    return out


def digest(token):
    return sha256(token.encode()).hexdigest()


DEFAULT_REGION = [.708,.626,.287,.367]


def valid_region(region):
    if not isinstance(region,list) or len(region)!=4 or not all(type(v) in (float,int) and 0<=v<=1 for v in region):
        return False
    x,y,w,h=region
    return w>=.04 and h>=.04 and x+w<=1 and y+h<=1 and w*h<=.5


class Access:
    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()
        self.pin = ""
        self.until = 0
        self.failures = OrderedDict()
        self.tickets, self.admins, self.grants, self.limits = {}, {}, {}, {}
        data = read(path)
        # An old global token or malformed session file grants nothing.
        self.devices = {}
        entries = data.get("devices")
        if isinstance(entries,dict):
            for key, row in list(entries.items())[:32]:
                if (re.fullmatch("[a-f0-9]{64}",key) and isinstance(row,dict)
                    and isinstance(row.get("id"),str) and re.fullmatch("[a-f0-9]{12}",row["id"])
                    and row.get("role") in ROLES and type(row.get("macros")) is bool
                    and type(row.get("expires")) is int and time.time()<row["expires"]<=time.time()+LIFETIME):
                    self.devices[key] = {k:row[k] for k in ("role","macros","expires","id")}
                    if isinstance(row.get("regions"),dict):
                        self.devices[key]["regions"]={k:v for k,v in row["regions"].items()
                            if k in ("ets2","ats") and valid_region(v)}
        if data != {"devices":self.devices}:
            self._store(self.devices)

    def _store(self, devices):
        save(self.path, {"devices":devices})
        self.devices = devices

    def ticket(self, page):
        """Called only by the Windows tray, never by an HTTP request."""
        if page not in ("/connect","/devices","/buttons"):
            raise ValueError()
        with self.lock:
            now = time.monotonic()
            self.tickets = {k:v for k,v in self.tickets.items() if v[0]>now}
            key = secrets.token_urlsafe(32)
            self.tickets[digest(key)] = now+45, page
            return "/local#"+key

    def redeem(self, key):
        with self.lock:
            now = time.monotonic()
            record = self.tickets.pop(digest(key),None)
            if not record or record[0]<=now:
                return None
            self.admins = {k:v for k,v in self.admins.items() if v>now}
            token = secrets.token_urlsafe(32)
            self.admins[digest(token)] = now+900
            if record[1]=="/connect":
                self.pin = f"{secrets.randbelow(10**6):06d}"
                self.until = now+WINDOW
                self.failures.clear()
            return token,record[1]

    def current_pin(self):
        with self.lock:
            return self.pin if time.monotonic()<self.until else ""

    def pair(self, ip, pin):
        with self.lock:
            now = time.monotonic()
            if not self.current_pin():
                return 403, "Pairing is closed. Choose Pair a tablet on the PC."
            tries,until = self.failures.get(ip,(0,0))
            if until>now:
                return 429, "Wait a moment before trying again."
            if not isinstance(pin,str) or not re.fullmatch("[0-9]{6}",pin) or not hmac.compare_digest(self.pin,pin):
                self.failures[ip] = tries+1, now+min(60,2**min(tries,6))
                if len(self.failures)>512:
                    self.failures.popitem(last=False)
                return 403,"Incorrect PIN."
            devices = {k:v for k,v in self.devices.items() if v["expires"]>time.time()}
            if len(devices)>=32:
                return 409,"Remove an old device on the PC."
            token = secrets.token_urlsafe(32)
            devices[digest(token)] = dict(id=secrets.token_hex(6), role="control", macros=False,
                                          expires=int(time.time())+LIFETIME)
            self._store(devices)
            self.pin = ""
            return 200,token

    def session(self,token,local=False):
        with self.lock:
            key = digest(token)
            if local and self.admins.get(key,0)>time.monotonic():
                return {"id":"PC","role":"admin","macros":True}
            item = self.devices.get(key)
            if item and item["expires"]>time.time():
                return item.copy()

    def listed(self):
        with self.lock:
            return [d.copy() for d in self.devices.values() if d["expires"]>time.time()]

    def change(self,device,action):
        with self.lock:
            if action=="stop_pairing":
                self.pin=""
                return
            rows = {k:v.copy() for k,v in self.devices.items()}
            key = next((k for k,v in rows.items() if v["id"]==device and v["expires"]>time.time()),None)
            if not key:
                raise ValueError()
            row = rows[key]
            if action in ("preview","setup") and row["role"]=="control":
                self.grants[device,action] = time.monotonic()+60
                return
            if action=="revoke":
                del rows[key]
            elif action in ROLES:
                row.update(role=action,macros=False)
            elif action in ("enable","disable") and row["role"]=="control":
                row["macros"] = action=="enable"
            else:
                raise ValueError()
            self._store(rows)
            for verb in ("setup","preview","crop"):
                self.grants.pop((device,verb),None)

    def take(self,device,action):
        with self.lock:
            return self.grants.pop((device,action),0)>time.monotonic()

    def allow(self,device,action,interval):
        with self.lock:
            now = time.monotonic()
            if self.limits.get((device,action),0)>now:
                return False
            self.limits = {k:v for k,v in self.limits.items() if v>now}
            self.limits[device,action]=now+interval
            return True


    def open_crop(self,device):
        with self.lock:
            self.grants[device,"crop"]=time.monotonic()+120

    def set_crop(self,device,game,region):
        with self.lock:
            if game not in ("ets2","ats") or not valid_region(region):
                raise ValueError()
            rows={k:v.copy() for k,v in self.devices.items()}
            row=next((v for v in rows.values() if v["id"]==device and v["role"]=="control"),None)
            if not row or not self.take(device,"crop"):
                raise ValueError()
            row["regions"]={**row.get("regions",{}),game:region}
            self._store(rows)

    def crop_allowed(self,user,region):
        return valid_region(region) and (region==DEFAULT_REGION or region in user.get("regions",{}).values())
