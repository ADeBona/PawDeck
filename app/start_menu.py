"""Read the apps in the Windows Start menu, their icons and the windows that belong to them."""
import base64
import ctypes
import functools
import hashlib
import logging
import ntpath
import os
import re
import threading
import time
import sys
import winreg
from jobs import Worker
from ctypes import wintypes as W
from pathlib import Path

import psutil
import windows_icons
from launchers import START

# These programs run other files. Their name does not tell which app a window belongs to.
HOSTS = {"cmd", "powershell", "pwsh", "explorer", "control", "rundll32", "mmc", "conhost", "wsl",
         "python", "pythonw", "java", "javaw", "wscript", "cscript"}

shell = ctypes.WinDLL("shell32")
kernel = ctypes.WinDLL("kernel32")
_worker = Worker("start",backlog=12,coalesce_only=False)
_lock = threading.Lock()
_apps, _read_at = [], float("-inf")


def key(app_id):
    """Give the tablet a short ID instead of the path or address behind an app."""
    return hashlib.sha256(app_id.encode()).hexdigest()[:20]


def launch_target(app_id):
    return app_id if "://" in app_id else START + app_id


def steam_folder(game):
    """Find where Steam installed a game. Its shortcut contains only a number."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as steam:
            home = winreg.QueryValueEx(steam, "SteamPath")[0]
        with open(os.path.join(home, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            libraries = re.findall(r'"path"\s+"([^"]+)"', f.read())
    except OSError:
        return ""
    for library in libraries:
        apps_folder = os.path.join(library.replace("\\\\", "\\"), "steamapps")
        try:
            with open(os.path.join(apps_folder, f"appmanifest_{game}.acf"), encoding="utf-8", errors="replace") as f:
                name = re.search(r'"installdir"\s+"([^"]+)"', f.read())
        except OSError:
            continue
        if name:
            return ntpath.normpath(os.path.join(apps_folder, "common", name[1])).lower()
    return ""


def describe(name, app_id, target="", arguments="", package=""):
    """Keep programs and games. Leave out documents, web links, folders and uninstallers."""
    name = name.strip()
    if not name:
        return None
    address = re.match(r"[a-z][a-z0-9.+-]+://", app_id, re.I)
    folder, exe = ntpath.split(target.lower())
    if address:
        if re.match(r"(https?|file)://", app_id, re.I):
            return None
        game = re.match(r"steam://rungameid/(\d+)$", app_id, re.I)
        exe, folder = "", steam_folder(game[1]) if game else ""
    elif not package and not exe.endswith(".exe"):
        return None
    if re.match(r"unins|msiexec", exe) or re.match(r"(uninstall|disinstalla|deinstall)", name, re.I):
        return None
    # Some shortcuts start an updater, which then starts the program.
    started = re.search(r"--processStart[= ]+\"?([^\"\s]+\.exe)", arguments, re.I)
    exe = (started[1].lower() if started else exe).removesuffix(".exe")
    if exe in HOSTS or "--app-id=" in arguments:
        exe = folder = ""  # A web app opens in a browser window, which has its own app ID.
    elif folder.startswith(os.environ["WINDIR"].lower()):
        folder = ""  # Windows keeps many programs in one folder.
    return {"id": key(app_id), "name": name, "app": app_id, "exe": exe, "folder": folder}


def _with_com(job, *args):
    # comtypes initializes the importing thread on its first import.
    sys.coinit_flags = 0
    import comtypes
    comtypes.CoInitializeEx(0)
    try:
        return job(*args)
    finally:
        comtypes.CoUninitialize()


def _read():
    import comtypes.client
    folder = comtypes.client.CreateObject("Shell.Application", dynamic=True).NameSpace(START.rstrip("\\"))
    items = folder.Items()
    found = {}
    for i in range(items.Count):
        item = items.Item(i)
        app = describe(item.Name, item.Path, *(item.ExtendedProperty(name) or "" for name in (
            "System.Link.TargetParsingPath", "System.Link.Arguments", "System.AppUserModel.PackageFamilyName")))
        if app:
            found[app["id"]] = app
    return sorted(found.values(), key=lambda app: app["name"].casefold())


def apps(refresh=False):
    """List the installed apps. Keep the list, because Windows needs about half a second to make it."""
    global _apps, _read_at
    with _lock:
        if (refresh or not _apps) and time.monotonic() - _read_at > 10:
            try:
                _apps = _worker.call(lambda:_with_com(_read),key="catalog",timeout=6)
            except Exception as e:
                logging.getLogger("deck").warning("[start menu] %s: %s", type(e).__name__, e)
            _read_at = time.monotonic()
        return _apps


def game_icon(address, size):
    """Read the icon named in a game shortcut, because the Start menu list has none for it."""
    for folder in (os.environ["APPDATA"], os.environ["PROGRAMDATA"]):
        for path in Path(folder, "Microsoft", "Windows", "Start Menu", "Programs").rglob("*.url"):
            try:
                values = dict(re.findall(r"^(URL|IconFile|IconIndex)=(.+?)\s*$", path.read_text("utf-8", "replace"), re.M))
                if values.get("URL") == address and "IconFile" in values:
                    data = windows_icons.file_icon(values["IconFile"], int(values.get("IconIndex", 0)), size)
                    return data and base64.b64decode(data.partition(",")[2])
            except (OSError, ValueError):
                continue
    return None


def _image(app_id, size):
    if "://" in app_id:
        return game_icon(app_id, size)
    from comtypes import COMMETHOD, GUID, IUnknown

    class ImageFactory(IUnknown):
        _iid_ = GUID("{bcc18b79-ba16-442f-80c4-8a59c30c463b}")
        _methods_ = [COMMETHOD([], ctypes.HRESULT, "GetImage", (["in"], W.SIZE), (["in"], ctypes.c_int),
                               (["out"], ctypes.POINTER(W.HBITMAP)))]

    create = shell.SHCreateItemFromParsingName
    create.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    create.restype = ctypes.HRESULT
    factory = ctypes.POINTER(ImageFactory)()
    create(START + app_id, None, ctypes.byref(ImageFactory._iid_), ctypes.byref(factory))
    bitmap = factory.GetImage(W.SIZE(size, size), 4)  # The icon, never a preview of the content.
    try:
        return windows_icons.bitmap_png(bitmap, size)
    finally:
        windows_icons.delete_obj(bitmap)


@functools.lru_cache(maxsize=300)
def icon(app_id, size=96):
    """Return the PNG icon of an app."""
    return _worker.call(lambda:_with_com(_image,app_id,size),key=(app_id,size),timeout=4)


def _window_app_id(hwnd):
    from comtypes import GUID
    from pycaw.api.mmdeviceapi.depend import IPropertyStore
    from pycaw.api.mmdeviceapi.depend.structures import PROPERTYKEY
    read = shell.SHGetPropertyStoreForWindow
    read.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    read.restype = ctypes.HRESULT
    store = ctypes.POINTER(IPropertyStore)()
    read(hwnd, ctypes.byref(IPropertyStore._iid_), ctypes.byref(store))
    value = store.GetValue(ctypes.byref(PROPERTYKEY(GUID("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"), 5)))
    try:
        return value.GetValue() if value.vt == 31 else ""
    finally:
        value.clear()


def window_app_id(hwnd):
    """Return the app ID written on a window, as web apps and most browsers do."""
    try:
        return _with_com(_window_app_id, hwnd) or ""
    except Exception:
        return ""


def process_app_id(process):
    """Return the app ID of a Microsoft Store process."""
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.GetApplicationUserModelId.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x1000, False, process)
    if not handle:
        return ""
    try:
        size, text = ctypes.c_uint32(256), ctypes.create_unicode_buffer(256)
        return text.value if kernel.GetApplicationUserModelId(handle, ctypes.byref(size), text) == 0 else ""
    finally:
        kernel.CloseHandle(handle)


def owners(hwnd):
    """Return the IDs of the apps that a window belongs to. An app ID counts more than a file name."""
    known = apps()
    process = W.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(process))
    for read, source in ((window_app_id, hwnd), (process_app_id, process.value)):
        own = read(source)
        found = {app["id"] for app in known if own and app["app"] == own}
        if found:
            return found
    try:
        folder, exe = ntpath.split(psutil.Process(process.value).exe().lower())
    except (psutil.Error, OSError):
        return set()
    exe = exe.removesuffix(".exe")
    return ({app["id"] for app in known if app["exe"] == exe}
            or {app["id"] for app in known if app["folder"] and (folder + "\\").startswith(app["folder"] + "\\")})
