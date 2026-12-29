# Install and manage PawDeck

[Home](../README.md) · [Control reference](controls.md) · [Customization](customize.md) · [Windows installer](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Setup.exe) · [Windows ZIP](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip)

## Before you start

- Use a Windows 10 or 11 x64-compatible PC, with a signed-in desktop session. The installer includes the runtime and does not require Python or administrator privileges. If you choose the ZIP instead, install [Python 3.13 or 3.14 x64](https://www.python.org/downloads/windows/). The batch launcher tries `py -3.14`, then `py -3.13`, then `python`. Include the Python launcher or add Python to PATH.
- Use a tablet or another device with a modern browser that supports cookies, Fetch, CSS Grid and JavaScript. Landscape works best. The full-screen button depends on browser support.
- Connect the PC and tablet to the same trusted private network. Ethernet on the PC and Wi-Fi on the tablet work together if the router allows devices to reach each other. Guest networks often isolate clients.
- The ZIP first run needs internet access to install dependencies in [requirements.txt](../requirements.txt). The installer bundles them. The dashboard is local; individual services such as Spotify may need their own connections. No PawDeck account, mobile app, dedicated hardware, games or mods are required for the basic dashboard. A camera is optional because pairing also supports a typed PIN.

## Install from the ZIP and pair

1. Download **PawDeck-Windows.zip** from [Releases](https://github.com/milktimo6/PawDeck/releases/latest). Extract everything into a permanent folder that your Windows account can write to. Keep the folder structure intact.
2. Run `Start-PawDeck.bat` as your regular Windows user. It creates a private `.venv` folder, installs packages and gathers launcher icons. Leave the console open while testing.
3. If Windows asks, allow Python on the private network only. Restrict any inbound firewall rule to the local subnet and PawDeck’s TCP port, which defaults to `8787`. Never publish the port or use port forwarding.
4. On the first start, a page with a **QR code** opens on the PC. Scan it with the tablet’s camera. PawDeck opens on the tablet, already paired. Without a camera, type the address shown under the code, including `http://` and the port, then enter the six-digit PIN. You can also try `http://127.0.0.1:8787/` on the PC itself.
5. Run `Show-PIN.bat` on the PC to open the page again and pair other trusted browsers. Bookmark the local address on the tablet. Private browsing or cleared cookies can require pairing again. The QR code contains the PIN. Do not share pictures of it.
6. Tap the cat to rename the panel or change colors. Each browser chooses its own full-screen state and GPS crop. The PC stores shared appearance preferences.

## Install without Python

`PawDeck-Setup.exe` contains everything it needs and installs without administrator rights. The file is not signed, so Windows can show **Windows protected your PC**. Check that you downloaded it from [Releases](https://github.com/milktimo6/PawDeck/releases/latest), then choose **More info → Run anyway**. If Windows asks about the network, allow PawDeck on private networks only.

PawDeck starts with an icon near the clock. Windows can hide it behind the arrow. Its menu includes **Pair a tablet**, **Edit your buttons**, **Open the settings folder**, **Start when I sign in** and **Quit PawDeck**. Pair using the local QR or manual address and PIN. The batch files and the Python steps in this guide are not needed.

| Task | Steps |
| --- | --- |
| Update | Run the new `PawDeck-Setup.exe`. It closes PawDeck and keeps your settings and paired tablets. |
| Find your files | The settings listed under [local files](#local-files-and-privacy) are in `%APPDATA%\PawDeck` instead of `app`. |
| Add the game integrations | Use the files in `%LOCALAPPDATA%\Programs\PawDeck\integrations`. |
| Remove | Quit PawDeck and uninstall it in Windows **Settings → Apps**. Your settings stay in `%APPDATA%\PawDeck` until you delete that folder. |

Use one version at a time. Both use port `8787` by default. Migrating from the ZIP to the installer uses a different settings folder; pair the tablet again and copy only compatible personal settings locally if desired. Disable the old batch startup shortcut to avoid starting both copies.

## Automatic startup

For the installed app, enable **Start when I sign in** from the tray menu. For the ZIP, after the first successful run, use `Enable-Startup.bat`. It adds a **PawDeck** shortcut to your account’s Startup folder. The server starts in the background when that user signs in. It needs the signed-in desktop to control applications. Start only one copy.

For the installer, toggle the tray option off. For the ZIP, to disable startup, press **Win + R**, open `shell:startup` and remove the PawDeck shortcut. This leaves an already running session active until you stop it or sign out.

## Maintenance

| Task | Steps |
| --- | --- |
| Stop a foreground run | Press Ctrl + C in the PawDeck console, then dismiss the batch prompt. |
| Stop a background run | In Task Manager, use Details and the Command line column to identify the `pythonw.exe` from PawDeck’s own `.venv` running `app\server.py`. End only that process. Alternatively disable startup and sign out. |
| Update | Stop PawDeck and close the games. Extract the new release into a new folder. Back up the old folder privately. Copy your own `app/config.json`, which also holds the apps chosen from the tablet, and optional `app/minecraft-folders.json` if compatible. Reapply any changes you made in `app/launchers.py` and run the new starter. Pair again and recreate the startup shortcut. |
| Update game integrations | Remove the previously installed PawDeck plugin or client mod from the game first. Replace it with the matching file from the new ZIP. Avoid loading two versions together. |
| Move the installation | Stop it, extract a fresh copy at the new location and follow the update steps. Python virtual environments contain paths to their original location. |
| Revoke every browser | Stop PawDeck, move `app/secrets.json` to a private backup outside the project and restart. A new PIN and session token will be generated. |
| Remove PawDeck | Disable startup and stop the process. Close both games. Remove only the plugin and mod you installed. Restore your pre-change Litematica backup if desired. Remove the extracted folder and any dedicated firewall rule you created. |

If upgrading from the first release, remove the old startup shortcut and old game add-ons before installing the replacements. A copied configuration retains the previous display name. Use the cat menu to change it.

## Local files and privacy

PawDeck uses unencrypted HTTP. A paired browser can use the enabled controls and read information exposed by the dashboard. Pair only devices you control. The local server can show app names, audio levels, playback details, library thumbnails and game data. GPS setup sends a game-window image to the selected tablet. Normal GPS playback sends the cropped region. Review what is visible before sharing a screen.

| Local file | Purpose |
| --- | --- |
| `app/config.json` | Name, theme, color, launcher row, port, preferred media player, sensor URL and temperature thresholds |
| `app/secrets.json` | Pairing PIN and browser session token |
| `app/minecraft-folders.json` | Optional private game directories |
| `app/buttons.json` | Your own buttons. Copy this file too when you update |
| `app/deck.log` | Local diagnostic log, including address information |
| `app/icons/` | Generated launcher icons and the supplied cat logo |
| `config/pawdeck-<pid>.json` in a game folder | Temporary Easy Place and Pick Block state written by the optional Fabric client mod |

Keep configuration, secrets, backups, logs and personal paths out of shared copies. Use the release ZIP or the [packaging tool](customize.md#package-a-release) instead of uploading your installed folder.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Batch file exits or package installation fails | Confirm the 64-bit Python version and internet access. Run from a writable, fully extracted folder. Check the first error in the console. |
| The tablet cannot connect | Try the PC loopback address on the PC first. On the tablet, use the PC’s printed LAN address. PawDeck prints one for each local network with a router and skips VPN adapters. Check the private firewall profile, guest isolation and whether the PC’s address changed. Some VPN apps block local devices until you allow LAN access in their settings. If the tablet’s camera opens a browser that you do not use, type the address and the PIN in the right one. |
| The port is busy | Check for another PawDeck instance. If needed, stop the server, change `port` in `app/config.json` to an unused port, then restart and update the bookmark and firewall rule. For the installer, use the config in its settings folder. |
| Pairing fails | Open **Pair a tablet** from the tray or run `Show-PIN.bat` in the running ZIP installation. After five failed attempts, wait a minute. Allow cookies and use the exact host and port shown. |
| A tile shows a cat or fails to open | Choose the app again from the tablet. For an app defined in `app/launchers.py`, check its app ID and icon location with the [launcher example](customize.md#edit-the-launcher-row). |
| No temperature or GPU reading | See [performance sensors](controls.md#home). Missing data does not prevent other controls from working. |
| Game buttons stay disabled | Put the game in focus. Verify the executable or game folder, bindings, mods and setup in the [control guide](controls.md). |
| A device shows old controls | Reload the local URL and confirm only one server is running. Clear site data if needed and pair again. |

For a reproducible issue, include the release, OS, browser and steps in a [GitHub issue](https://github.com/milktimo6/PawDeck/issues). Redact personal paths and addresses. Never post PINs, tokens or local configuration files.
