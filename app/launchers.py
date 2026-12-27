"""Edit the launcher row here on the host computer, then restart PawDeck."""
import os

# Choose up to eight entries below. Their order is the order on the tablet.
QUICK_LAUNCH = (
    "Discord", "Spotify", "Telegram", "Brave", "Steam", "Epic Games", "Files", "Settings"
)

# Only the host can define launch targets. Use an installed app ID for APPS_FOLDER,
# or a fixed shortcut path, executable or registered URI for the other entries.
APPS_FOLDER = {"Discord", "Spotify", "Telegram", "Brave"}
APPS = {
    'Discord': 'com.squirrel.Discord.Discord',
    'Spotify': 'SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify',
    'Telegram': 'TelegramMessengerLLP.TelegramDesktop_t4vj0pshhgkwm!Telegram.TelegramDesktop.Store',
    'Brave': 'Brave.76TJ7K5IH6LX2SG2UDK2B4RXZM',
    'Steam': 'steam://open/main',
    'Epic Games': os.path.join(os.environ['APPDATA'],'Microsoft','Windows','Start Menu','Programs','Epic Games Launcher.lnk'),
    'Files': 'explorer.exe', 'Settings': 'ms-settings:'
}

# Lowercase executable names without .exe for focus, minimize and close.
APP_EXES = {
    'Brave': ('brave',), 'Telegram': ('telegram',),
    'Discord': ('discord','discordptb','discordcanary'), 'Spotify': ('spotify',),
    'Steam': ('steamwebhelper','steam'), 'Epic Games': ('epicgameslauncher','epicwebhelper'),
    'Files': ('explorer',), 'Settings': ('systemsettings','applicationframehost')
}


if (not 1 <= len(QUICK_LAUNCH) <= 8 or len(set(QUICK_LAUNCH)) != len(QUICK_LAUNCH)
        or not set(QUICK_LAUNCH) <= APPS.keys() or APPS.keys() != APP_EXES.keys()):
    raise ValueError("Check QUICK_LAUNCH, APPS and APP_EXES in app/launchers.py.")

ICON_NAMES = {key.replace(" ", "") for key in APPS} | {"PawDeck"}
