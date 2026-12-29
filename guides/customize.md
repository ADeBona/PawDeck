# Customize and extend PawDeck

[Home](../README.md) · [Installation](setup.md) · [Control reference](controls.md) · [Interactive prompts](https://milktimo6.github.io/PawDeck/#customize)

## Pick a starting point

| What you want to change | Where to start |
| --- | --- |
| Display name, theme or accent | Tap the cat, choose your appearance and save. No code change is needed. |
| Apps in the launcher row | Tap the cat, then [Choose apps](controls.md#choose-apps). No code change is needed. |
| Default launcher row | Edit `QUICK_LAUNCH` in [app/launchers.py](../app/launchers.py). |
| Minecraft profile locations | Create the local [game folder list](controls.md#minecraft-java). Prism is optional. |
| Your own buttons | Use the [editor on the PC](controls.md#buttons). No code change is needed. Its steps are in [custom.py](../app/custom.py). |
| Card layout, colors, buttons | [dashboard.html](../app/web/dashboard.html), [dashboard.css](../app/web/dashboard.css) and [dashboard.js](../app/web/dashboard.js) |
| PC actions and audio | [windows_controls.py](../app/windows_controls.py), [start_menu.py](../app/start_menu.py), [windows_icons.py](../app/windows_icons.py) and [icons.py](../tools/icons.py) |
| Server, paired routes, settings and polling | [server.py](../app/server.py) |
| Game commands, detection and telemetry | [ets2.py](../app/ets2.py), [minecraft.py](../app/minecraft.py) and [integrations](../integrations/) |
| Public project page | [docs](../docs/) contains a static gallery. Keep all personal data and connection details out of it. |

Work in a separate copy or branch. Stop the server before editing Python or configuration files. Restart after host changes. A paired tablet checks for updates to the dashboard HTML, CSS and JavaScript while connected. The public website has its own files and never connects to your PC.

## Edit the launcher row

A row [chosen from the tablet](controls.md#choose-apps) is saved in `app/config.json` and replaces the one described here. Edit `app/launchers.py` to change the default row, or to add a program that is not in the Start menu or needs special arguments.

Choose one to eight distinct entries from `APPS`. Their order is the order on the tablet. For a smaller row, replace `QUICK_LAUNCH` with this tuple in `app/launchers.py`.

```python
QUICK_LAUNCH = ("Steam", "Discord", "Spotify", "Brave")
```

Restart PawDeck. Hiding a tile changes the layout only. The underlying action remains registered until you remove it from the host definitions. Keep shared integrations such as Spotify and Discord in mind when removing targets.

### Add a Windows app

For example, to replace Telegram with OBS Studio installed in its standard 64-bit folder, add the following lines **above the validation check** in `app/launchers.py`.

```python
APPS["OBS"] = os.path.join(os.environ["ProgramFiles"], "obs-studio", "bin", "64bit", "obs64.exe")
APP_EXES["OBS"] = ("obs64",)
```

1. Confirm the path on your PC. Replace `"Telegram"` with `"OBS"` in `QUICK_LAUNCH`. Use simple names with letters, digits and spaces. Executable identifiers are lowercase without `.exe`.
2. For an app that uses a Start menu ID, find it with `Get-StartApps` in PowerShell and write `START + "the exact AppID"`. IDs that end with a long code can be different on every PC. If an app can be installed in more than one way, list its targets in a tuple, best first. PawDeck uses the first one that exists.
3. Add `'OBS': [program/'obs-studio/bin/64bit/obs64.exe'],` inside the `apps` dictionary in [tools/icons.py](../tools/icons.py). Run `.venv\Scripts\python.exe tools\icons.py` from the project root. Alternatively provide your own local `app/icons/OBS.png`. Icon filenames omit spaces. PawDeck falls back to the cat when no icon is available.
4. Restart and try opening OBS, restoring a minimized window, focusing it again and using the hold menu. Windows can prevent an app from taking focus, especially across different privilege levels.

The PC owns the action list. Keep executable paths and arguments fixed on the host. A tablet should only select an approved action by name. **Choose apps** follows the same rule. The tablet sends the ID of an app that the PC listed, never a path.

## Extend the controls

**Change a game binding.** Compare `KEYS` in the relevant module with your in-game controls. ETS2 uses keyboard scan codes. Minecraft uses recognized Litematica hotkey names, supported key combinations and the selected profile’s config. Match the action ID in `dashboard.js`. Check both the enabled and disabled states after editing.

**Add a new panel.** Start with a new section in `dashboard.html`, styles in `dashboard.css` and a navigation entry in `dashboard.js`. Add a host module for detection, a fixed command map and a focus check. Return the new state from `snapshot()` in `server.py` and dispatch only known action IDs. Handle manual navigation, switching on launch, exit and loss of focus. Report an unknown state if telemetry is missing. Avoid polling an idle panel.

**Remove a feature.** Find its markup, event handlers, state polling, server route and any dependencies. Remove only parts dedicated to the feature. For example, Spotify and Home share artwork and media controls. If you remove a screen, check navigation and the return button as well.

## Example prompts

These are change requests you can give to a coding assistant with access to a local project copy. Replace app names, dimensions and bindings to suit your setup. Review the diff before running any code. Keep secrets, PINs, logs and personal configuration out of the conversation.

### Add or replace an app

> Replace Telegram with OBS Studio on my PawDeck Home row. Use a fixed Windows install path and the local executable icon. Focus the open window instead of starting another instance. Keep the long-press menu and test launch, minimize, restore and close.

### Remove a feature completely

> Remove the performance graphs from Home. Use that space for larger audio sliders and stop polling unused sensors. Keep the clock, mixer, media controls, Discord and game switching. Check both themes at 1024 × 600.

### Hide a panel without removing it

> Add a Show Minecraft toggle to the cat settings menu. Save it on the PC and sync it to paired browsers. When hidden, skip automatic switching to Minecraft. Keep ETS2 working and restore Minecraft controls when I re-enable it.

### Add a game

> Add a racing panel with headlights, camera and pit limiter. Ask me for the game executable and three bindings before coding. Restrict commands to those actions while the game is in focus. Switch panels on launch, return Home on exit and test the background case.

### Fit an old tablet

> Optimize Home for an 800 × 480 Android tablet in landscape. Keep four large launcher tiles and put the master volume near my right thumb. Avoid horizontal scrolling. Preserve larger tablet layouts and show screenshots in light and dark mode.

### Create reusable layouts

> Add Work and Gaming layouts. Give each layout its own launcher row and let me switch from the settings menu. Store both layouts on the PC, migrate existing settings without losing my theme and test with two paired browsers.

### Add a color preset

> Add a fixed deep blue accent to the existing palette. Update the server validation and color picker together. Keep the album-cover option and check text contrast in both themes. Add a test that saves, reloads and validates the new preset.

### Change the mixer

> Add a favorite button for each audio session. Keep favorites at the top after a restart. Show inactive favorites as disabled, preserve tap-to-mute and keep the sliders usable with six sessions on screen.

### Support another launcher

> Inspect the Minecraft detection code for my launcher. First show me how to register the real game directory through minecraft-folders.json. If Java starts elsewhere, propose a host-side detection change that matches only the intended game and profile. Add tests for an unrelated Java process and a game running in the background.

### Change the truck panel

> Move the beacon and parking brake into the always-visible ETS2 controls. Preserve the existing telemetry indicators, GPS crop and keyboard mapping. Confirm that a switch changed on the wheel updates the same control and that an unknown state stays visibly distinct from off.

## Test changes

From a Windows checkout with Python dependencies installed, run the tests using your project environment. The test server uses a temporary folder and loopback port. Node.js is optional for checking JavaScript syntax.

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
node --check app/web/dashboard.js
node --check docs/site.js
```

Try a fresh browser session, a saved preference after restart, failed pairing, an unavailable app and a game that loses focus. Test the smallest tablet size you support. If your change sends input, confirm no unrelated window receives it.

## Build the optional integrations

The [Windows ZIP](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip) already includes both integrations. For a source build, run the scripts from the repository root. Replace the sample SDK paths with your own.

- **ETS2** uses Zig 0.14.1 on PATH and headers from the [SCS Telemetry SDK](https://modding.scssoft.com/wiki/Documentation/Engine/SDK/Telemetry). See the [SCS license](../integrations/ets2/SCS-license.txt).
- **Minecraft** uses a JDK with Java 17 compilation support and a Fabric Loader JAR. The build script accepts an optional `-JdkBin` pointing to the JDK bin directory.

```powershell
.\integrations\ets2\build.ps1 -SdkInclude 'C:\SDK\scs\include'
.\integrations\minecraft\build.ps1 -Loader 'C:\SDK\fabric-loader.jar'
```

The outputs are `integrations/ets2/PawDeckTelemetry.dll` and `integrations/minecraft/pawdeck.jar`. Follow the [control guide](controls.md) to install them.

## Package a release

From a clean source tree, build the two integrations and run `.venv\Scripts\python.exe tools\package.py`. The tool checks an explicit file list and prints the SHA-256 hash of `outputs/PawDeck-Windows.zip`. Add new distribution files to that list deliberately. Review public source files and images for personal paths and identifiers before sharing. Extract the archive in a separate directory and repeat the tests.

Attach `PawDeck-Windows.zip` when you publish a release on GitHub. The [Windows app workflow](../.github/workflows/app.yml) then takes the two integrations from it, builds `PawDeck-Setup.exe` and adds it to the same release after a few minutes. The setup file installs PawDeck [without Python](setup.md#install-without-python). To build it on your PC, install [Inno Setup 6](https://jrsoftware.org/isdl.php) and run these commands with the two integrations in place.

```powershell
.venv\Scripts\python.exe -m pip install pyinstaller pillow
.venv\Scripts\python.exe tools\build_app.py 1.2.0
```
