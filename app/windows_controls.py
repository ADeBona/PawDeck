"""Windows media, sound, sensors, application launch and accessibility controls."""
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import psutil
import start_menu
import sources
from jobs import Worker
from access import sensor_url
from launchers import defaults
import windows_icons
from launchers import APPS, APP_EXES, QUICK_LAUNCH, ROW_LIMIT, START, locate, start_app
import base64


# Set before importing comtypes. WinRT calls run on a single COM worker.
sys.coinit_flags = 0  # COINIT_MULTITHREADED

APP_NAMES = {"spotify": "Spotify", "chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox",
             "308046b0af4a39cb": "Firefox", "discord": "Discord", "vlc": "VLC", "steam": "Steam",
             "steamwebhelper": "Steam", "brave": "Brave", "opera": "Opera"}


def pretty(app):
    """Map Windows media session IDs to display names."""
    player = sources.provider(app)
    if player:
        return sources.PLAYERS[player]
    key = re.sub(r"\.exe$", "", app.split("!")[-1], flags=re.I)
    low = key.lower()
    for k, name in APP_NAMES.items():
        if low == k or (k == "spotify" and k in app.lower()):
            return name
    return key[:1].upper() + key[1:]


def number(text):
    """Parse sensor values using either decimal separator."""
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(text))
    return float(m[0].replace(",", ".")) if m else None


class Artwork:
    def __init__(self, streams):
        self._streams=streams
        self._track, self._art_tries, self._art_key, self._art = None, 0, "", None

    def _update_art(self, props):
        track = (props.title, props.artist, props.album_title)
        if track != self._track:
            self._track, self._art_tries, self._art_key = track, 4, ""
        if self._art_tries <= 0:
            if self._art_key or time.monotonic() < getattr(self, "_retry", 0):
                return
            self._art_tries = 1
        self._retry = time.monotonic() + 10

        self._art_tries -= 1
        if props.thumbnail is None:
            return
        try:
            stream = props.thumbnail.open_read_async().get()
            size = int(stream.size)
            if not 0 < size < 5_000_000:
                return
            buf = stream.read_async(self._streams.Buffer(size), size, self._streams.InputStreamOptions.READ_AHEAD).get()
            data = bytes(buf)
        except OSError:
            return
        if data:
            kind = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
            key = hashlib.sha1(data).hexdigest()[:16]
            self._art, self._art_key = (key, (data, kind)), key

class Nvidia:
    """Read the first GPU from the driver library, without starting nvidia-smi during a game."""
    def __init__(self):
        for folder in (os.path.join(os.environ["WINDIR"], "System32"),
                       os.path.join(os.environ.get("ProgramW6432", ""), "NVIDIA Corporation", "NVSMI")):
            path = os.path.join(folder, "nvml.dll")
            if os.path.isfile(path):
                break
        else:
            raise FileNotFoundError("nvml.dll")
        lib = self._lib = ctypes.WinDLL(path)
        lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        lib.nvmlDeviceGetUtilizationRates.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        lib.nvmlDeviceGetTemperature.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        self._device = ctypes.c_void_p()
        self._check(lib.nvmlInit_v2())
        self._check(lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self._device)))

    @staticmethod
    def _check(code):
        if code:
            raise OSError(f"NVML error {code}")

    def read(self):
        rates, temp = (ctypes.c_uint * 2)(), ctypes.c_uint()  # GPU and memory load, then degrees
        self._check(self._lib.nvmlDeviceGetUtilizationRates(self._device, rates))
        self._check(self._lib.nvmlDeviceGetTemperature(self._device, 0, ctypes.byref(temp)))
        return float(rates[0]), float(temp.value)


class LocalSensors(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Backend:
    def __init__(self, config):
        self.config = config
        self.mixer_icons={}

        self._com = Worker("com")
        self._ready = False
        self._audio = self._media_api = self._streams = None
        self._manager = None
        self._speakers, self._speakers_at = None, 0.0
        self._net, self._gpu, self._gpu_retry, self._lhm_retry = None, None, 0.0, 0.0
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalSensors())
        self._stats_lock = threading.Lock()
        psutil.cpu_percent(None)
        self.default_row = defaults()
        self.show_row(config.get("apps"))

    def _run(self, fn, *args, key=None):
        def job():
            if not self._ready:
                self._ready = True
                self._load()
            return fn(*args)
        return self._com.call(job,key=key,timeout=2 if key else 8)

    def _load(self):
        errors = []
        try:
            import comtypes  # noqa: F401
            from pycaw.pycaw import AudioUtilities
            self._audio = AudioUtilities
        except Exception as e:
            errors.append(f"audio: {e}")
        try:
            import winrt.windows.foundation  # noqa: F401
            import winrt.windows.foundation.collections  # noqa: F401
            import winrt.windows.media.control as control
            import winrt.windows.storage.streams as streams
            self._media_api, self._streams = control, streams
        except Exception as e:
            errors.append(f"musica: {e}")
        if errors:
            import logging
            logging.getLogger("deck").warning("[startup] unavailable components: %s", "; ".join(errors))


    def _session(self, preferred=False):
        if self._media_api is None:
            return None
        if self._manager is None:
            self._manager = self._media_api.GlobalSystemMediaTransportControlsSessionManager.request_async().get()
        player = self.config.get("prefer_player", "spotify")
        playing = self._media_api.GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING
        sessions = list(self._manager.get_sessions())
        matches = sources.match_sessions(sessions, player, self.config.get("webSession"), named_web_player)
        def rank(s):
            info = s.get_playback_info()
            return (info is not None and info.playback_status == playing, s in matches)
        strict = preferred or self.config.get("homeMedia") == "preferred"
        return max(matches if strict else sessions, key=rank, default=None)

    def media(self, preferred=False):
        return self._run(self._read_media, preferred, key=("media", preferred))

    def preferred(self):
        return self.media(True)

    @staticmethod
    def _modes(info):
        if not info or not info.controls:
            return {}
        modes={}
        try:
            if info.controls.is_shuffle_enabled and info.is_shuffle_active is not None:
                modes["shuffle"]=bool(info.is_shuffle_active)
            if info.controls.is_repeat_enabled and info.auto_repeat_mode is not None:
                modes["repeat"]={0:"off",1:"one",2:"all"}.get(int(info.auto_repeat_mode))
        except (ImportError, OSError, AttributeError, ValueError):
            pass
        return modes

    def _set_mode(self, name, request, preferred=False):
        from winrt.windows.media import MediaPlaybackAutoRepeatMode as Repeat
        s=self._session(preferred)
        if not s or not isinstance(request,dict) or pretty(s.source_app_user_model_id)!=request.get("app"):
            raise RuntimeError("The player changed. Try again.")
        current=self._modes(s.get_playback_info()).get(name)
        if current is None:
            raise RuntimeError("This player does not support this action.")
        dest=request.get("mode")
        if name=="shuffle":
            if type(dest) is not bool: raise ValueError()
            change=lambda: s.try_change_shuffle_active_async(dest)
        else:
            if dest not in ("off","all","one"): raise ValueError()
            value={"off":Repeat.NONE,"all":Repeat.LIST,"one":Repeat.TRACK}[dest]
            change=lambda: s.try_change_auto_repeat_mode_async(value)
        if current==dest: return
        if not change().get():
            raise RuntimeError("The player rejected the action.")
        for _ in range(10):
            time.sleep(.095)
            if self._modes(s.get_playback_info()).get(name)==dest: return
        return "The player did not confirm the change."

    def _read_media(self, preferred=False):
        s = self._session(preferred)
        if s is None:
            return {"status": "closed"}
        props = s.try_get_media_properties_async().get()
        if props is None or not props.title:
            return {"status": "idle"}
        info, tl = s.get_playback_info(), s.get_timeline_properties()
        status = self._media_api.GlobalSystemMediaTransportControlsSessionPlaybackStatus
        playing = info is not None and info.playback_status == status.PLAYING
        pos = dur = 0
        if tl is not None:
            dur = max(0, int((tl.end_time - tl.start_time).total_seconds() * 1000))
            pos = max(0, int((tl.position - tl.start_time).total_seconds() * 1000))

            if playing and dur and tl.last_updated_time.year > 2000:
                pos += max(0, int((datetime.now(timezone.utc) - tl.last_updated_time).total_seconds() * 1000))
                pos = min(pos, dur)
        app = pretty(s.source_app_user_model_id)
        if preferred:
            if not hasattr(self, "_player_art"):
                self._player_art = Artwork(self._streams)
            album = self._player_art
        else:
            if not hasattr(self, "_other_art"):
                self._other_art = Artwork(self._streams)
            album = self._other_art
        album._update_art(props)
        controls = getattr(info, "controls", None)
        return {"next": getattr(controls, "is_next_enabled", True),
                "previous": getattr(controls, "is_previous_enabled", True),
                "status": "playing" if playing else "paused", "app": app, "preferred": preferred or
                sources.provider(s.source_app_user_model_id) == self.config.get("prefer_player", "spotify"),
                "title": props.title, "artist": props.artist, "album": props.album_title,
                "art_key": album._art_key, "pos": pos, "dur": dur, **self._modes(info)}

    def art(self,key):
        for attr in ("_player_art", "_other_art"):
            current=getattr(getattr(self,attr,None),"_art",None)
            if current and current[0]==key: return current[1]

    def _output(self):
        if self._audio is None:
            raise RuntimeError("Audio unavailable")
        if self._speakers is None or time.time() - self._speakers_at > 5:
            self._speakers, self._speakers_at = self._audio.GetSpeakers(), time.time()
        if self._speakers is None:
            raise RuntimeError("No audio output")
        return self._speakers.EndpointVolume

    def _sessions(self):
        """Group active audio sessions by executable."""
        found = {}
        for s in self._audio.GetAllSessions() if self._audio else []:
            try:
                if s.State != 2 and s.Process is not None:
                    found.setdefault(re.sub(r"\.exe$", "", s.Process.name(), flags=re.I).lower(), []).append(s)
            except (psutil.Error, OSError):
                continue
        for group in found.values():
            group.sort(key=lambda s:s.State!=1)
        return found

    def volume(self):
        def read():
            v = self._output()
            return {"level": round(v.GetMasterVolumeLevelScalar() * 100), "muted": bool(v.GetMute()),
                    "output": self._speakers.FriendlyName or ""}
        return self._run(read,key="volume")

    def outputs(self):
        """List the connected audio outputs and mark the one in use."""
        def read():
            current = self._audio.GetSpeakers().id
            return [{"id": device.id, "name": device.FriendlyName or "Audio output", "on": device.id == current}
                    for device in self._audio.GetAllDevices(0, 1)]  # Playback devices that are ready to use
        return self._run(read,key="outputs")

    def _set_output(self, device):
        """Change the default output. Keep a separate output for calls if Windows has one."""
        from pycaw.constants import ERole
        if device not in [output.id for output in self._audio.GetAllDevices(0, 1)]:
            raise RuntimeError("This output is not connected.")
        default = self._audio.GetDeviceEnumerator().GetDefaultAudioEndpoint
        same = default(0, ERole.eMultimedia.value).GetId() == default(0, ERole.eCommunications.value).GetId()
        self._audio.SetDefaultDevice(device, [ERole.eConsole, ERole.eMultimedia] + [ERole.eCommunications] * same)
        self._speakers = None
        if self._audio.GetSpeakers().id != device:
            raise RuntimeError("Windows did not change the output.")

    def mixer_icon(self,app,session):
        icons={'discord':'Discord','discordptb':'Discord','discordcanary':'Discord','spotify':'Spotify',
               'brave':'Brave','telegram':'Telegram','steam':'Steam','steamwebhelper':'Steam',
               'epicgameslauncher':'EpicGames','epicwebhelper':'EpicGames','explorer':'Files','systemsettings':'Settings'}
        if app in icons:
            return '/icons/'+icons[app]+'.png'
        try:
            path=session.Process.exe()
            url='/mixicon/'+hashlib.sha256(path.encode()).hexdigest()[:20]
            if url not in self.mixer_icons:
                icon=windows_icons.program_icon(path)
                if not icon: return ''
                if len(self.mixer_icons)>=32:
                    self.mixer_icons.pop(next(iter(self.mixer_icons)))
                self.mixer_icons[url]=base64.b64decode(icon.split(',')[1])
            return url
        except (psutil.Error,OSError,ValueError,AttributeError):
            return ''

    def mixer(self):
        def read():
            return [{"id": app, "name": pretty(app), "icon": self.mixer_icon(app,ss[0]), "level": round(ss[0].SimpleAudioVolume.GetMasterVolume() * 100),
                     "muted":all(s.SimpleAudioVolume.GetMute() for s in ss)}
                    for app, ss in sorted(self._sessions().items())]
        return self._run(read,key="mixer")


    def _lhm(self):
        """Return available LibreHardwareMonitor sensors."""
        if time.time() < self._lhm_retry:
            return []
        try:
            with self._opener.open(sensor_url(self.config["sensors_url"]), timeout=1.5) as r:
                root = json.loads(r.read(2_000_000))
        except (OSError, ValueError):
            self._lhm_retry = time.time() + 15
            return []
        found, todo = [], [root]
        while todo:
            node = todo.pop()
            todo.extend(node.get("Children") or [])
            if node.get("SensorId"):
                value = number(node.get("Value"))
                if value is not None:
                    found.append((node["SensorId"].lower(), node.get("Type"), node.get("Text", ""), value))
        return found

    @staticmethod
    def _pick(sensors, prefix, kind, names):
        """Choose the preferred sensor or the highest reading."""
        group = [(text, v) for sid, t, text, v in sensors
                 if sid.startswith(prefix) and t == kind and "distance" not in text.lower() and (v > 0 or kind != "Temperature")]
        for name in names:
            for text, v in group:
                if name in text.lower():
                    return v
        return max((v for _, v in group), default=None)

    def _nvidia(self):
        if time.monotonic() < self._gpu_retry:
            return None
        try:
            self._gpu = self._gpu or Nvidia()
            return self._gpu.read()
        except (OSError, AttributeError):
            self._gpu, self._gpu_retry = None, time.monotonic() + 60
        return None

    def stats(self):
        with self._stats_lock:
            sensors, hot = self._lhm(), self.config.get("hot", {})
            cpu = round(psutil.cpu_percent(None))
            cpu_temp = next((t for t in (self._pick(sensors, p, "Temperature", ("package", "tctl", "tdie", "core average"))
                                         for p in ("/intelcpu", "/amdcpu")) if t), None)
            items = [{"id": "cpu", "label": "CPU", "value": f"{cpu}%", "pct": cpu, "temp": cpu_temp and round(cpu_temp),
                      "hot": bool(cpu_temp and cpu_temp >= hot.get("cpu", 85))}]

            gpu = next(((self._pick(sensors, p, "Load", ("gpu core", "d3d 3d")) or 0, t)
                        for p in ("/gpu-nvidia", "/gpu-amd", "/gpu-intel")
                        for t in [self._pick(sensors, p, "Temperature", ("gpu core",))] if t), None) or self._nvidia()
            if gpu:
                items.append({"id": "gpu", "label": "GPU", "value": f"{gpu[0]:.0f}%", "pct": round(gpu[0]),
                              "temp": round(gpu[1]), "hot": gpu[1] >= hot.get("gpu", 83)})

            ram = psutil.virtual_memory()
            items += [
                {"id": "ram", "label": "RAM", "value": f"{(ram.total - ram.available) / 2**30:.1f}",
                 "note": f"of {ram.total / 2**30:.0f} GB", "pct": round(ram.percent)},
                self._network(),
            ]
            return items

    def _network(self):
        c, now, old = psutil.net_io_counters(), time.time(), self._net
        self._net = (now, c.bytes_recv, c.bytes_sent)
        down, up = ((c.bytes_recv - old[1]) / (now - old[0]), (c.bytes_sent - old[2]) / (now - old[0])) if old else (0, 0)
        return {"id": "net", "label": "Network", "value": f"{max(0, down) * 8 / 1e6:.1f}",
                "note": "Mbit/s ↓", "up": round(max(0, up) * 8 / 1e6, 1)}


    def rest(self):
        # Drop artwork and return inactive physical pages once per idle period.
        for attr in ("_player_art", "_other_art"):
            if hasattr(self,attr): delattr(self,attr)
        self._net = None
        import gc
        gc.collect()
        ctypes.windll.psapi.EmptyWorkingSet(ctypes.c_void_p(-1))

    def show_row(self, saved):
        """Show the launcher row saved from the tablet, or the one in launchers.py."""
        global chosen
        row, found = [], {}
        for entry in saved if isinstance(saved, list) else []:
            if isinstance(entry, str) and entry in APPS:
                row.append(tile(entry))
            elif isinstance(entry, dict) and all(isinstance(entry.get(k), str) and entry[k] for k in ("name", "app")):
                key = start_menu.key(entry["app"])
                found[key] = entry
                row.append(tile(key, entry["name"]))
        chosen = found
        self.row = row[:ROW_LIMIT] or [tile(name) for name in self.default_row]

    def app_choices(self):
        """List every app that the row can show, without the Start menu entries of the apps in launchers.py."""
        own = [name for name in APPS if locate(name)]
        exes = {exe for name in own for exe in APP_EXES[name]}
        targets = {target for name in own for target in ((APPS[name],) if isinstance(APPS[name], str) else APPS[name])}
        rest = [app for app in start_menu.apps(refresh=True) if app["exe"] not in exes and START+app["app"] not in targets
                and not ("Settings" in own and app["app"].startswith("windows.immersivecontrolpanel_"))]
        return sorted([tile(name) for name in own] + [tile(app["id"], app["name"]) for app in rest],
                      key=lambda app: app["name"].casefold())

    def pick(self, ids):
        """Turn the IDs sent by a tablet into a row to save. Only apps that this PC listed are accepted."""
        if not isinstance(ids, list) or not 1 <= len(ids) <= ROW_LIMIT or len(set(ids)) != len(ids):
            raise ValueError()
        known = {app["id"]: {"name": app["name"], "app": app["app"]} for app in start_menu.apps()}
        known.update(chosen)
        known.update({name: name for name in APPS})
        return [known[key] for key in ids]

    def app_icon(self, key):
        """Return the icon of an app in the row or in the Start menu."""
        app = chosen.get(key) or next((app for app in start_menu.apps() if app["id"] == key), None)
        if app:
            try:
                return start_menu.icon(app["app"])
            except Exception:
                return None

    def context(self):
        return context(self.row)

    def library(self,kind,offset):
        return library_job(kind,offset)

    def action(self, name, value=None):
        if name=="truck":
            import ets2
            return ets2.command(str(value))
        preferred = name.startswith("player_") and name[7:] in ("shuffle","repeat","playpause","next","previous")
        if preferred:
            name = name[7:]
        if name in ("shuffle","repeat"):
            return self._run(self._set_mode,name,value,preferred)
        if name in ("minimize_app","close_app"):
            return window_action(name,str(value))
        if name=='launch':
            return launch(str(value))
        if name=='spotify_item':
            if not isinstance(value,str):
                raise ValueError()
            return library_job(None,selection=value)
        if name=='app_mute':
            def toggle_app():
                sessions=self._sessions().get(str(value),[])
                if not sessions: raise RuntimeError("App not active in the mixer")
                muted=not all(s.SimpleAudioVolume.GetMute() for s in sessions)
                for s in sessions:
                    s.SimpleAudioVolume.SetMute(int(muted),None)
            self._run(toggle_app)
            return
        if name in ('dc_mute','dc_deaf'):
            return change_voice(name[3:])
        if name in ("playpause", "next", "previous"):
            return self._run(self._transport, name, preferred, value)
        if name == "volume":
            level = max(0, min(100, int(value))) / 100
            self._run(lambda: self._output().SetMasterVolumeLevelScalar(level, None))
        elif name == "output":
            self._run(self._set_output, str(value))
        elif name == "mute":
            self._run(lambda: self._output().SetMute(0 if self._output().GetMute() else 1, None))
        elif name == "app_volume":
            app, level = str(value["app"]), max(0, min(100, int(value["level"]))) / 100
            self._run(lambda: [s.SimpleAudioVolume.SetMasterVolume(level, None) for s in self._sessions().get(app, [])])
        else:
            raise KeyError(name)

    def _transport(self, name, preferred=False, expected=None):
        s = self._session(preferred)
        if s is None:
            if name != "playpause":
                raise RuntimeError("Nothing playing")
            if expected:
                raise RuntimeError("The player changed. Try again.")
            return sources.catalog.music(self.config.get("prefer_player", "spotify"))
        if expected and expected != pretty(s.source_app_user_model_id):
            raise RuntimeError("The player changed. Try again.")
        call = {"playpause": s.try_toggle_play_pause_async, "next": s.try_skip_next_async,
                "previous": s.try_skip_previous_async}[name]
        if not call().get():
            raise RuntimeError("The application rejected the command")

U = ctypes.windll.user32
U.GetForegroundWindow.restype = ctypes.c_void_p
from ctypes import wintypes as W
from windows_icons import bind
P = ctypes.c_void_p
owner_of = bind(U, 'GetWindow', P, P, W.UINT)
popup_of = bind(U, 'GetLastActivePopup', P, P)
set_fg = bind(U, 'SetForegroundWindow', W.BOOL, P)
show_async = bind(U, 'ShowWindowAsync', W.BOOL, P, ctypes.c_int)
launch_lock = threading.Lock()
recent_launch = {}
chosen = {}  # Apps from the Start menu in the launcher row, by ID

def tile(key, name=None):
    """Describe an app for the tablet. An app in launchers.py is known by its name."""
    icon = f"/appicon/{key}.png" if name else "/icons/"+key.replace(" ","")+".png"
    return {"id": key, "name": name or key, "icon": icon}

def app_name(key):
    return chosen[key]["name"] if key in chosen else key

def named_web_player(session, player):
    """Match the track and service in a browser window without sending titles to the tablet."""
    props = session.try_get_media_properties_async().get()
    if not props or not props.title:
        return False
    source = pretty(session.source_app_user_model_id).casefold()
    service = sources.PLAYERS[player].casefold()
    track = props.title.casefold()
    found = []

    @ctypes.WINFUNCTYPE(W.BOOL, P, P)
    def visit(hwnd, _):
        if U.IsWindowVisible(P(hwnd)):
            title = ctypes.create_unicode_buffer(512)
            U.GetWindowTextW(P(hwnd), title, 512)
            text = title.value.casefold()
            if service in text and track in text and pretty(app_at(hwnd) or "").casefold() == source:
                found.append(True)
                return False
        return True

    U.EnumWindows(visit, 0)
    return bool(found)


def app_target(key):
    if key not in chosen: return locate(key)
    app = chosen[key]["app"]
    return start_menu.launch_target(app) if start_app(START+app) else None

def cloaked(h):
    """Report whether Windows hides a window, such as a suspended Store app."""
    value = W.DWORD()
    return ctypes.windll.dwmapi.DwmGetWindowAttribute(P(h),14,ctypes.byref(value),4)==0 and value.value!=0

def window_class(h):
    name=ctypes.create_unicode_buffer(128)
    U.GetClassNameW(P(h),name,128)
    return name.value

def settings_frame(h):
    matched=[]
    @ctypes.WINFUNCTYPE(W.BOOL,P,P)
    def visit(child,_):
        if app_at(child)=='systemsettings':
            matched.append(child)
            return False
        return True
    U.EnumChildWindows(P(h),visit,0)
    return bool(matched)

def main_window(key):
    """Find the top-level application window in Z order."""
    wanted=APP_EXES.get(key,())
    hits=[]
    @ctypes.WINFUNCTYPE(W.BOOL,P,P)
    def visit(h,_):
        handle=P(h)
        if not U.IsWindowVisible(handle) or not U.GetWindowTextLengthW(handle):
            return True
        ex=U.GetWindowLongW(handle,-20)
        if ex & 0x08000080 or (owner_of(h,4) and not ex & 0x40000):
            return True
        cls=window_class(h)
        if key=='Files' and cls not in ('CabinetWClass','ExploreWClass'):
            return True
        if key in ('Discord','Spotify','Brave') and cls!='Chrome_WidgetWin_1':
            return True
        if key in chosen:
            if cloaked(h) or key not in start_menu.owners(h): return True
        else:
            proc=app_at(h)
            if proc not in wanted: return True
            if proc=='applicationframehost' and not settings_frame(h): return True
        rect=W.RECT()
        U.GetWindowRect(handle,ctypes.byref(rect))
        if not U.IsIconic(handle) and (rect.right-rect.left<170 or rect.bottom-rect.top<90):
            return True
        score=0
        if key=='Steam':
            title=ctypes.create_unicode_buffer(256)
            U.GetWindowTextW(handle,title,256)
            score=int(title.value.strip().casefold()=='steam')
        hits.append((score,h))
        return True
    U.EnumWindows(visit,0)
    return max(hits,key=lambda entry:entry[0])[1] if hits else None

def activate(h):
    if not U.IsWindow(P(h)): return False
    if U.IsIconic(P(h)):
        show_async(h,9)
        for _ in range(25):
            time.sleep(.025)
            if not U.IsIconic(P(h)): break
    if not U.IsWindowEnabled(P(h)):
        popup=popup_of(h)
        if popup and U.IsWindowVisible(P(popup)): h=popup
    def ready():
        return U.GetForegroundWindow()==h and not U.IsIconic(P(h))
    if ready(): return True
    set_fg(h)
    time.sleep(.055)
    if ready(): return True


    if not any(U.GetAsyncKeyState(vk)&0x8000 for vk in (0x10,0x11,0x12,0x5b,0x5c)):
        U.keybd_event(0x12,0x38,0,0)
        U.keybd_event(0x12,0x38,2,0)
        set_fg(h)
    for _ in range(9):
        time.sleep(.035)
        if ready(): return True
    return False

def window_action(action,key):
    if key not in APPS and key not in chosen or action not in ("minimize_app","close_app"): raise KeyError(key)
    name=app_name(key)
    with launch_lock:
        h=main_window(key)
        if not h or key not in chosen and app_at(h) not in APP_EXES[key]:
            raise RuntimeError("No open window for "+name)
        if not U.IsWindowEnabled(P(h)):
            raise RuntimeError("Check the dialog for "+name+" on the PC.")
        if action=="minimize_app":
            if U.IsIconic(P(h)): return name+" is already minimized"
            ok=show_async(h,6)
        else:

            ok=U.PostMessageW(P(h),0x0010,0,0)
        if not ok: raise RuntimeError("Windows rejected the command.")
        if action=="close_app":
            recent_launch.pop(key,None)
            return "Requested close for "+name
        return "Minimize · "+name

def launch(key):
    if key not in APPS and key not in chosen: raise KeyError(key)
    name=app_name(key)
    with launch_lock:
        h=main_window(key)
        if h:
            if not activate(h):
                raise RuntimeError('Windows could not focus '+name+'. Try again.')
            return
        now=time.monotonic()
        if now-recent_launch.get(key,-100)>12:
            target=app_target(key)
            if not target: raise RuntimeError(name+' is not installed on this PC.')
            recent_launch[key]=now
            try:
                if target.startswith(START):
                    subprocess.Popen([os.path.join(os.environ['WINDIR'],'explorer.exe'), target])
                else:
                    os.startfile(target)
            except OSError:
                recent_launch.pop(key,None)
                raise RuntimeError('Could not start '+name)

    # A new window can be replaced while its app starts, as Settings does, so look for it again.
    until=time.monotonic()+10
    h=None
    while time.monotonic()<until:
        time.sleep(.15)
        h=main_window(key)
        if h and activate(h):
            recent_launch.pop(key,None)
            return
    if h: raise RuntimeError('Windows could not activate '+name)
    return 'Launch requested. The window for '+name+' is not available yet.'

class KeyboardEvent(ctypes.Structure):
    _fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('info',ctypes.c_size_t)]

class InputData(ctypes.Union):
    _fields_=[('key',KeyboardEvent),('space',ctypes.c_byte*(32 if ctypes.sizeof(P)==8 else 24))]

class Input(ctypes.Structure):
    _fields_=[('kind',W.DWORD),('data',InputData)]

voice_action_lock=threading.Lock()
def discord_hotkey(control):

    function_key={'mute':0x7a,'deaf':0x79}[control]
    for _ in range(10):
        if not any(U.GetAsyncKeyState(vk)&0x8000 for vk in (0x12,0x5b,0x5c,function_key)):
            break
        time.sleep(.03)
    else:
        raise RuntimeError('Release Alt, Win or the function key and try again.')
    seq=[k for k in (0xa2,0xa1) if not U.GetAsyncKeyState(k)&0x8000]+[function_key]
    events=(Input*(2*len(seq)))()
    for i,k in enumerate(seq+seq[::-1]):
        events[i].kind=1
        events[i].data.key=KeyboardEvent(k,U.MapVirtualKeyW(k,0),0 if i<len(seq) else 2,0,0)
    if U.SendInput(len(events),events,ctypes.sizeof(Input))!=len(events):
        raise RuntimeError('Windows did not receive the Discord shortcut.')

def change_voice(control):
    with voice_action_lock:
        h=app_window(APP_EXES['Discord'])
        if not h: raise RuntimeError('Discord is not running')
        try:
            before=voice_pool.submit(probe,h,key=h,timeout=1).result(timeout=1)
        except Exception:
            before={}
        if not isinstance(before,dict) or any(type(before.get(k)) is not bool for k in ("mute","deaf")) or app_window(APP_EXES["Discord"])!=h:
            raise RuntimeError("Discord voice controls unavailable. No keys sent.")
        if control=='mute' and before.get('deaf') and before.get('mute'):
            raise RuntimeError('Undeafen Discord first.')
        discord_hotkey(control)
        for wait in (.12,.22,.35):
            time.sleep(wait)
            context.h=h
            context.at=time.monotonic()
            sample=context.future=voice_pool.submit(probe,h,key=h,timeout=1)
            try:
                value=sample.result(timeout=.8).get(control)
            except Exception:
                break
            if value is not None and value!=before.get(control):
                return
        return 'Check the Discord global shortcuts. The state change was not confirmed.'


def app_at(hwnd):
    pid = ctypes.c_ulong()
    U.GetWindowThreadProcessId(ctypes.c_void_p(hwnd),ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower().removesuffix('.exe')
    except psutil.Error:
        return ''

def focus():
    h = U.GetForegroundWindow()
    cls = ctypes.create_unicode_buffer(128)
    U.GetClassNameW(ctypes.c_void_p(h),cls,128)
    if cls.value in ('WorkerW','Progman','Shell_TrayWnd'):
        return 'desktop'
    app=app_at(h)
    if app=='applicationframehost' and settings_frame(h): return 'systemsettings'
    return app

def app_window(processes):
    hits=[]
    @ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p)
    def visit(h,_):
        buf=ctypes.create_unicode_buffer(80)
        U.GetClassNameW(ctypes.c_void_p(h),buf,80)
        if buf.value=='Chrome_WidgetWin_1' and U.GetWindowTextLengthW(ctypes.c_void_p(h)) and app_at(h) in processes:
            hits.append((U.IsWindowVisible(ctypes.c_void_p(h)),h))
        return 1
    U.EnumWindows(visit,0)
    return max(hits,default=(0,None))[1]

def voice_key(label):
    import unicodedata
    text=unicodedata.normalize("NFKC",label or "").casefold().replace("’","'").strip()
    if any(w in text for w in ('audio','deafen','cuffie','assorda','headphone','sordina')):
        return 'deaf'
    if any(w in text for w in ('microfono','microphone','silenzia','mute','riattiva','mic ')):
        return 'mute'
    return None

def voice_off(el,toggle):

    aria=(el.CurrentAriaProperties or '').casefold().split(';')
    style=(el.CurrentClassName or '').casefold()
    if 'checked=true' in aria or 'pressed=true' in aria or 'redglow_' in style:
        return True
    if toggle and toggle.CurrentToggleState==1:
        return True
    if 'checked=false' in aria or 'pressed=false' in aria or (toggle and toggle.CurrentToggleState==0):
        return False
    label=(el.CurrentName or '').lower()
    if any(s in label for s in ('riattiv','riabilit','unmute','undeafen','ripristina','togli silenziamento')):
        return True
    if any(s in label for s in ('mute','deafen','disattiva','silenzia','assorda')):
        return False
    return None

def voice(h):
    import comtypes.client as cc
    lib=cc.GetModule('UIAutomationCore.dll')
    ui=cc.CreateObject(lib.CUIAutomation,interface=lib.IUIAutomation)
    root=ui.ElementFromHandle(h)
    out={'mute':None,'deaf':None}
    switches=ui.CreatePropertyCondition(30101,'switch')
    nodes=root.FindAll(4,switches)
    candidates=[]
    for i in range(nodes.Length):
        el=nodes.GetElement(i)
        if 'audioButtonWithMenu' in (el.CurrentClassName or ''):
            candidates.append(el)
    if len(candidates)!=2:

        for el in candidates:
            panel=ui.ControlViewWalker.GetParentElement(el)
            if panel and 'panels_' in (panel.CurrentClassName or ''):
                buttons=panel.FindAll(4,ui.CreatePropertyCondition(30003,50000))
                pair=[buttons.GetElement(i) for i in range(buttons.Length)]
                pair=[e for e in pair if 'audioButtonWithMenu' in (e.CurrentClassName or '')]
                if len(pair)==2:
                    candidates=pair
                    break
        if not candidates:
            candidates=[nodes.GetElement(i) for i in range(nodes.Length)]
            if len(candidates)!=2 or set(voice_key(e.CurrentName) for e in candidates)!={'mute','deaf'}:
                candidates=[]
    if len(candidates)==2:
        first,second=[voice_key(e.CurrentName) for e in candidates]
        if first=='deaf' or second=='mute' and first is None:
            candidates.reverse()
        for key,el in zip(('mute','deaf'),candidates):
            pat=el.GetCurrentPattern(10015)
            toggle=pat.QueryInterface(lib.IUIAutomationTogglePattern) if pat else None
            out[key]=voice_off(el,toggle)
    return out


voice_pool=Worker("voice")
def probe(h):
    import comtypes
    comtypes.CoInitializeEx(0)
    try:
        return voice(h)
    finally:
        comtypes.CoUninitialize()

def context(row):
    app=focus()
    h=app_window(('discord','discordptb','discordcanary'))
    now=time.monotonic()
    future=getattr(context,'future',None)
    if h and (not future or (future.done() and (now-context.at>.75 or context.h!=h))):
        context.at=now
        context.h=h
        context.future=voice_pool.submit(probe,h,key=h,timeout=1)
    if not h or getattr(context,'last_h',None)!=h:
        context.last_h=h
        context.last=None
    if h and future and future.done() and context.h==h and not future.exception():
        sample=future.result()
        if sample and sample.get("deaf") is not None:
            context.last=sample
            context.last_at=now
    info=context.last if now-getattr(context,'last_at',0)<4 else None
    front = start_menu.owners(U.GetForegroundWindow()) if chosen and app!='desktop' else ()
    current = next((key for key in chosen if key in front), '') or next(
        (tile["id"] for tile in row if app in APP_EXES.get(tile["id"], ())), '')
    return dict(truck=app=="eurotrucks2",app=current,apps=row,discord=bool(h),voice=info)


music_pool = ThreadPoolExecutor(1, thread_name_prefix='library')
catalog = {}
library_lock = threading.Lock()

def library_job(kind, offset=0, selection=None):
    if not library_lock.acquire(False):
        raise RuntimeError('Spotify is busy. Try again shortly.')
    try:
        job = music_pool.submit(spotify_call, kind, offset, selection)
        job.add_done_callback(lambda future: library_lock.release())
    except Exception:
        library_lock.release()
        raise
    try:
        return job.result(timeout=23)
    except TimeoutError:
        job.cancel()
        raise RuntimeError('Spotify is not responding. Open Your Library on the PC and try again.')

def spotify_call(kind, offset=0, selection=None, check_only=False):
    import comtypes
    comtypes.CoInitializeEx(0)
    try:
        if selection is not None:
            if not isinstance(selection,str) or selection not in catalog:
                raise RuntimeError('Refresh the library and choose again.')
            kind, offset, title, detail = catalog[selection]
        if kind != "all" or type(offset) not in (int,float) or not 0 <= offset <= 100:
            raise ValueError('Invalid request')
        sp = SpotifyLibrary()
        if U.IsIconic(sp.hwnd):
            U.ShowWindowAsync(sp.hwnd,9)
            time.sleep(.45)
        sp.choose(kind)
        if selection is not None:
            return sp.play(offset,title,detail,check_only)
        return sp.browse(kind,offset)
    except (RuntimeError, ValueError):
        raise
    except Exception:
        import logging
        logging.getLogger('deck').exception('Spotify library controls')
        raise RuntimeError('Open Your Library in Spotify for desktop and try again.')
    finally:
        comtypes.CoUninitialize()

class SpotifyLibrary:
    def __init__(self):
        import comtypes.client as cc
        self.lib = cc.GetModule('UIAutomationCore.dll')
        self.ui = cc.CreateObject(self.lib.CUIAutomation,interface=self.lib.IUIAutomation)
        self.cond = self.ui.CreatePropertyCondition
        self.cache = self.ui.CreateCacheRequest()
        for prop in (30005,30101,30001):
            self.cache.AddProperty(prop)
        self.rows_cond = self.ui.CreateOrCondition(self.cond(30101,'row'),self.cond(30101,'button'))
        opened = False
        for attempt in range(32):
            h = app_window(('spotify',))
            if h:
                root = self.ui.ElementFromHandle(h)
                for el in self.find(root,30101,'navigation'):
                    if el.FindFirst(4,self.cond(30101,'grid')) or el.FindFirst(4,self.cond(30101,'listbox')):
                        self.hwnd = h
                        self.nav = el
                        return
                if attempt==5:
                    for name in ('La tua libreria','Your Library','Apri La tua libreria','Open Your Library'):
                        btn=root.FindFirst(4,self.ui.CreateAndCondition(self.cond(30003,50000),self.cond(30005,name)))
                        if btn:
                            self.invoke(btn)
                            break
            if (not h or attempt==7) and not opened:
                launch('Spotify')
                opened=True
            time.sleep(.28)
        raise RuntimeError('Expand Your Library in Spotify on the PC and try again.')

    def find(self,el,prop,val):
        items=el.FindAll(4,self.cond(prop,val))
        return [items.GetElement(i) for i in range(items.Length)]

    def invoke(self,el):
        pat = el.GetCurrentPattern(10000)
        if not pat or not el.CurrentIsEnabled:
            raise RuntimeError('Spotify control unavailable.')
        pat.QueryInterface(self.lib.IUIAutomationInvokePattern).Invoke()

    def choose(self,kind):
        for attempt in range(4):
            options={e.CurrentName:e for e in self.find(self.nav,30101,'option')}
            clear = next((options[n] for n in ('Cancella filtri','Clear filters','Rimuovi filtri') if n in options),None)
            if not clear: return
            self.invoke(clear)
            time.sleep(.38)
        raise RuntimeError('Clear the filters in your Spotify library.')

    def grid(self):
        grid=self.nav.FindFirst(4,self.cond(30101,'grid'))
        if not grid:
            raise RuntimeError('Nothing visible. Check the filters in Spotify.')
        return grid

    def scroll(self):
        el=self.grid()
        for _ in range(4):
            el=self.ui.ControlViewWalker.GetParentElement(el)
            if not el: break
            p=el.GetCurrentPattern(10004)
            if p:
                sp=p.QueryInterface(self.lib.IUIAutomationScrollPattern)
                if sp.CurrentVerticallyScrollable: return sp

    def move(self,pct):
        sp=self.scroll()
        if sp and abs(sp.CurrentVerticalScrollPercent-pct)>.15:
            sp.SetScrollPercent(-1,float(pct))
            time.sleep(.31)

    def rows(self):
        import comtypes
        for attempt in range(4):
            try:
                return self.snapshot()
            except comtypes.COMError:
                if attempt==3: raise
                time.sleep(.16)

    def snapshot(self):
        g=self.grid()
        result=g.FindAllBuildCache(4,self.rows_cond,self.cache)
        data=[]
        for i in range(result.Length):
            el=result.GetElement(i)
            try:
                name=(el.CachedName or '').strip()
            except Exception:
                name=(el.CurrentName or '').strip()
            if el.CachedAriaRole=='row':
                data.append([name,'',None])
            elif data and data[-1][0]:
                if not data[-1][1]:
                    data[-1][1]=name
                elif name.lower().startswith(('riproduci ','play ','riprendi ','resume ','pausa','metti in pausa','pause')):
                    data[-1][2]=el
        return [(t,d,btn) for t,d,btn in data if t and btn]

    def browse(self, kind, start):
        pct=start
        found={}
        cursor=None
        for _ in range(3):
            self.move(pct)
            rows=self.rows()
            if not rows:
                time.sleep(.3)
                rows=self.rows()

            viewport=self.ui.ControlViewWalker.GetParentElement(self.grid()).CurrentBoundingRectangle
            boxes=[el.CachedBoundingRectangle for _,_,el in rows]
            visible=[i for i,r in enumerate(boxes) if viewport.top<=r.top<r.bottom<=viewport.bottom]
            thumbs={}
            if visible and app_at(self.hwnd)=='spotify':
                try:
                    thumbs=windows_icons.library_icons(self.hwnd,viewport,boxes)
                except OSError:
                    pass
            for i in visible or range(len(rows)):
                title,detail,_=rows[i]
                key=hashlib.sha256(json.dumps([kind,title,detail]).encode()).hexdigest()[:24]
                if key in found: continue
                artist=detail.removeprefix(title).strip(' •')
                found[key]={'id':key,'title':title,'by':artist if artist!=detail else '', 'art':thumbs.get(i)}
                catalog[key]=(kind,pct,title,detail)
            sp=self.scroll()
            if not sp or pct>=99.98:
                cursor=None
                break
            size=sp.CurrentVerticalViewSize
            step=max(.01,100*size/max(.1,100-size)*.81)
            cursor=pct=min(100,pct+step)
        if len(catalog)>3000:
            for k in list(catalog):
                if k not in found:
                    del catalog[k]
                if len(catalog)<=2000: break
        if not found and not start:
            raise RuntimeError('Nothing playable. Expand Your Library in Spotify on the PC.')
        return {'items':list(found.values()),'next':cursor}

    def play(self,pct,title,detail,check):
        sp=self.scroll()
        size=sp.CurrentVerticalViewSize if sp else 100
        for target in (None,pct,min(100,pct+size*.7),max(0,pct-size*.7)):
            if target is not None:
                self.move(target)
            for t,d,btn in self.rows():
                if (t,d)!=(title,detail): continue
                if btn.CurrentName.strip()!=btn.CachedName.strip(): continue
                if btn.CurrentIsOffscreen:
                    scroll_item=btn.GetCurrentPattern(10017)
                    if scroll_item:
                        scroll_item.QueryInterface(self.lib.IUIAutomationScrollItemPattern).ScrollIntoView()
                        time.sleep(.14)
                        if btn.CurrentName.strip()!=btn.CachedName.strip(): continue
                if not btn.GetCurrentPattern(10000) or not btn.CurrentIsEnabled:
                    raise RuntimeError('Playback unavailable in Spotify.')
                if check: return True
                if btn.CurrentName.lower().startswith(('pausa','metti in pausa','pause')):
                    return 'Already playing'
                self.invoke(btn)
                return 'Playing on Spotify'
        raise RuntimeError('The library changed. Refresh and try again.')
