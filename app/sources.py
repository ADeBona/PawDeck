"""Music and game choices. Only stable provider keys travel to the tablet."""
from pathlib import Path
import os
import re
import time

import start_menu

PLAYERS = {"spotify": "Spotify", "apple": "Apple Music", "youtube": "YouTube Music"}
BROWSERS = ("chrome", "msedge", "brave", "firefox", "opera", "vivaldi", "308046b0af4a39cb")
LAUNCHERS = {
    "prism": ("Prism Launcher", "prismlauncher"),
    "official": ("Minecraft Launcher", "minecraftlauncher"),
    "modrinth": ("Modrinth App", "modrinthapp", "modrinth"),
    "curseforge": ("CurseForge", "curseforge"),
    "multimc": ("MultiMC", "multimc"),
    "atlauncher": ("ATLauncher", "atlauncher"),
    "lunar": ("Lunar Client", "lunarclient"),
    "gdlauncher": ("GDLauncher", "gdlauncher", "gdlaunchercarbon"),
    "ftb": ("FTB App", "ftbapp"),
    "badlion": ("Badlion Client", "badlionclient"),
    "poly": ("PolyMC", "polymc"),
}
OPTIONS = {
    "prefer_player": tuple(PLAYERS), "musicStyle": ("normal", "vinyl"),
    "truckGame": ("auto", "ets2", "ats"), "mcLauncher": ("auto", *LAUNCHERS),
    "webSession": ("named", "browser"), "homeMedia": ("active", "preferred"),
}
DEFAULTS = {k: choices[0] for k, choices in OPTIONS.items()}


def clean(text):
    return re.sub("[^a-z0-9]", "", text.lower())


def provider(source):
    key = clean(source)
    if "applemusic" in key or key in ("itunesexe", "itunes"):
        return "apple"
    if "youtubemusic" in key or key in ("ytmdesktop", "ytmdesktopexe"):
        return "youtube"
    if "spotify" in key:
        return "spotify"
    return ""


def browser(source):
    name = source.lower().split("!")[-1].removesuffix(".exe")
    return name if name in BROWSERS else ""


def match_sessions(sessions, player, web, named):
    """Match native sessions first. Never choose between ambiguous browser tabs."""
    direct = [s for s in sessions if provider(s.source_app_user_model_id) == player]
    if direct or player == "spotify":
        return direct
    tabs = [s for s in sessions if browser(s.source_app_user_model_id)]
    matches = [s for s in tabs if named(s, player)]
    if not matches and web == "browser" and len(tabs) == 1:
        return tabs
    return matches if len(matches) == 1 else []


def discover(apps, prism=None):
    """Use known installation folders and Windows AppsFolder IDs, including Store apps."""
    found = {"prism": str(prism)} if prism else {}
    for item in apps:
        address = item["app"]
        if "://" in address or address.lower().startswith(("file:", "shell:")):
            continue
        name, exe = clean(item["name"]), clean(item["exe"])
        for key, (label, *aliases) in LAUNCHERS.items():
            if name in aliases or exe in aliases or (key == "official" and
                    address.lower().startswith("microsoft.4297127d64ec6_")):
                found.setdefault(key, start_menu.launch_target(address))
    for root, nested in (("LOCALAPPDATA", "Programs"), ("LOCALAPPDATA", ""),
                         ("ProgramFiles", ""), ("ProgramFiles(x86)", ""), ("APPDATA", "")):
        if not os.getenv(root):
            continue
        for key, (label, *aliases) in LAUNCHERS.items():
            if key in found:
                continue
            for folder in dict.fromkeys((label, aliases[0])):
                for filename in (label, aliases[0]):
                    path = Path(os.environ[root], nested, folder, filename + ".exe")
                    if path.is_file():
                        found[key] = str(path)
                        break
    return {key: found[key] for key in LAUNCHERS if key in found}


class Catalog:
    def __init__(self):
        self.targets = {}
        self.players = {}
        self.scanned = False
        self.last = {}

    def scan(self):
        import minecraft
        apps = start_menu.apps(refresh=True)
        self.targets = discover(apps, minecraft._prism_program())
        self.players = {key: start_menu.launch_target(a["app"]) for a in apps
                        if "://" not in a["app"] and (key := provider(a["name"]))
                        and clean(a["name"]) in ("applemusic", "youtubemusic", "youtubemusicdesktopapp")}
        self.scanned = True

    def public(self):
        return [{"id": k, "name": LAUNCHERS[k][0]} for k in self.targets]

    def open(self, key):
        targets = self.targets
        if key == "auto":
            key = next(iter(targets), None)
        if key not in targets:
            raise RuntimeError("Choose an installed launcher in Settings.")
        self._start(key, targets[key])
        return LAUNCHERS[key][0]

    def music(self, player):
        fallback = {"spotify": "spotify:", "apple": "https://music.apple.com/",
                    "youtube": "https://music.youtube.com/"}
        self._start(player, self.players.get(player) or fallback[player])
        return PLAYERS[player]

    def _start(self, key, target):
        now = time.monotonic()
        if now - self.last.get(key, -10) < 3:
            raise RuntimeError("Launch already requested")
        self.last[key] = now
        try:
            if target.lower().endswith((".exe", ".lnk")) and os.path.isabs(target):
                os.startfile(target, cwd=os.path.dirname(target))
            else:
                os.startfile(target)
        except OSError:
            raise RuntimeError("Could not open this app on the PC.") from None


catalog = Catalog()
