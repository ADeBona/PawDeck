"""Define the default launcher row here on the host computer, then restart PawDeck."""
import ctypes
import os
import re
import shutil
import winreg

# Choose up to eight entries below. Their order is the order on the tablet.
# A row chosen from the tablet replaces this one. It is saved in config.json.
ROW_LIMIT = 8
QUICK_LAUNCH = (
    "Discord", "Spotify", "Telegram", "Browser", "Steam", "Epic Games", "Files", "Settings"
)

# Only the host can define launch targets. List the places where an app may be installed,
# best first. PawDeck uses the first one that exists on this PC. A target can be
#   START + an app ID from Get-StartApps     brave.exe, found where its installer registered it
#   a full path, with %VARIABLES% if needed  a URI such as steam://open/main
START = "shell:AppsFolder\\"
APPS = {
    'Discord': (START+'com.squirrel.Discord.Discord',
                r'%APPDATA%\Microsoft\Windows\Start Menu\Programs\Discord Inc\Discord.lnk'),
    'Spotify': (START+'SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify',
                r'%APPDATA%\Spotify\Spotify.exe', 'spotify:'),
    'Telegram': (START+'TelegramMessengerLLP.TelegramDesktop_t4vj0pshhgkwm!Telegram.TelegramDesktop.Store',
                 r'%APPDATA%\Telegram Desktop\Telegram.exe', 'tg:'),
    'Browser': (),
    'Brave': ('brave.exe',),
    'Steam': ('steam://open/main',),
    'Epic Games': (r'%APPDATA%\Microsoft\Windows\Start Menu\Programs\Epic Games Launcher.lnk',
                   r'%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\Epic Games Launcher.lnk',
                   'com.epicgames.launcher://'),
    'Files': ('explorer.exe',), 'Settings': ('ms-settings:',)
}

# Lowercase executable names without .exe for focus, minimize and close.
APP_EXES = {
    'Browser': (),
    'Brave': ('brave',), 'Telegram': ('telegram',),
    'Discord': ('discord','discordptb','discordcanary'), 'Spotify': ('spotify',),
    'Steam': ('steamwebhelper','steam'), 'Epic Games': ('epicgameslauncher','epicwebhelper'),
    'Files': ('explorer',), 'Settings': ('systemsettings','applicationframehost')
}


if (not 1 <= len(QUICK_LAUNCH) <= ROW_LIMIT or len(set(QUICK_LAUNCH)) != len(QUICK_LAUNCH)
        or not set(QUICK_LAUNCH) <= APPS.keys() or APPS.keys() != APP_EXES.keys()):
    raise ValueError("Check QUICK_LAUNCH, APPS and APP_EXES in app/launchers.py.")

ICON_NAMES = {key.replace(" ", "") for key in APPS} | {"PawDeck"}


def start_app(target):
    """Report whether the Start menu knows this app ID."""
    shell, ole = ctypes.windll.shell32, ctypes.windll.ole32
    shell.SHParseDisplayName.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p,
                                         ctypes.c_ulong, ctypes.c_void_p]
    ole.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    joined = ole.CoInitializeEx(None, 2) >= 0
    item = ctypes.c_void_p()
    try:
        return shell.SHParseDisplayName(target, None, ctypes.byref(item), 0, None) == 0
    finally:
        if item:
            ole.CoTaskMemFree(item)
        if joined:
            ole.CoUninitialize()


def registered_exe(name):
    """Find an executable in the App Paths that installers write, then in PATH."""
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            path = winreg.QueryValue(root, r"Software\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + name)
        except OSError:
            continue
        path = os.path.expandvars(path.strip('" '))
        if os.path.isfile(path):
            return path
    return shutil.which(name)


def registered_uri(scheme):
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, scheme))
        return True
    except OSError:
        return False


def browser():
    """Ask Windows which application handles web links for this user."""
    query = ctypes.windll.shlwapi.AssocQueryStringW
    choices = [(0x1000,"https"),(0,".html")]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as key:
            choices.insert(0,(0,winreg.QueryValueEx(key,"ProgId")[0]))
    except OSError:
        pass
    for flags,kind in choices:
        buf = ctypes.create_unicode_buffer(32768)
        length = ctypes.c_uint(len(buf))
        if query(flags, 2, kind, None, buf, ctypes.byref(length)) == 0:
            if os.path.isfile(buf.value) and not buf.value.startswith(chr(92)):
                return buf.value
    return None


def locate(name):
    """Return the first launch target of an app that exists on this PC."""
    if name=="Browser":return browser()
    targets = APPS[name]
    for target in (targets,) if isinstance(targets, str) else targets:
        if target.startswith(START):
            if start_app(target):
                return target
        elif re.match(r"[A-Za-z][A-Za-z0-9+.-]+:", target):
            if registered_uri(target.partition(":")[0]):
                return target
        else:
            path = os.path.expandvars(target)
            path = path if os.path.isabs(path) else registered_exe(path)
            if path and os.path.exists(path):
                return path
    return None


def defaults():
    path=browser()
    if path:
        APP_EXES["Browser"]=(os.path.splitext(os.path.basename(path))[0].lower(),)
    return tuple(name for name in QUICK_LAUNCH if locate(name)) or ("Files",)
