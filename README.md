<div align="center">

# PawDeck

**Turn a spare tablet into a touch control panel for your Windows PC.**

[Windows installer](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Setup.exe) · [Portable ZIP](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip) · [Explore the gallery](https://milktimo6.github.io/PawDeck/) · [Setup](guides/setup.md) · [Controls](guides/controls.md) · [Customize](guides/customize.md)

[![PawDeck home screen with the Windows mixer, Discord and music controls](docs/assets/home.png)](https://milktimo6.github.io/PawDeck/)

</div>

Leave your game on the main screen. Reach over to your tablet to turn down a browser, mute your Discord mic or change the music. PawDeck runs on your PC and serves a touch interface to paired browsers over your local network. You can use an older Android tablet in landscape with no companion app or PawDeck account.

## Get started in three steps

1. **Install on your Windows PC.** Download [PawDeck-Setup.exe](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Setup.exe) from [Releases](https://github.com/milktimo6/PawDeck/releases/latest). It contains its own runtime; Python and administrator rights are not required. Use the Start menu or the PawDeck icon near the clock.
2. **Connect on the same private network.** Open **Pair a tablet** in the tray menu, scan the QR code with the tablet camera, or type the displayed local address and six-digit PIN. Allow access only on your trusted private network. Never share the QR code or PIN.
3. **Make it yours.** Tap the cat → **Choose apps**; choose your theme and accent. Add custom buttons through the PC editor. Optional game integrations can be enabled whenever you need them.

**Prefer the ZIP?** Download [PawDeck-Windows.zip](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip), install [64-bit Python 3.13 or 3.14](https://www.python.org/downloads/windows/), extract the archive to a writable folder and run `Start-PawDeck.bat`. The first run downloads dependencies. `Show-PIN.bat`, `Enable-Startup.bat` and `Edit-Buttons.bat` open the matching tools. [Both installation methods and troubleshooting](guides/setup.md).

The installer is unsigned; verify the source before deciding whether to run it. If the installer is still being built for a new release, the ZIP is available independently.

## Requirements and optional extras

| Needed for normal use | Not required for normal use |
| --- | --- |
| Windows 10 or 11, x64-compatible PC with the user signed in; PawDeck running during use | No Python with the installer, no administrator privileges for installation, no dedicated server or extra control hardware |
| Tablet, phone or another computer with a modern browser (JavaScript, cookies, Fetch, CSS Grid); landscape recommended | No Android/iOS companion app, camera (manual PIN works), PawDeck account, subscription or cloud relay |
| PC and controller on the same trusted LAN; local TCP port 8787 by default | No internet for the local dashboard after setup; individual apps may need internet and their own accounts |
| Windows apps installed for the functions that use them | No Spotify, Discord, Steam, ETS2, ATS, Minecraft, Prism Launcher, sensor service or game mod required for Home |

**Only if you want them:** Discord's two global keybinds; Spotify desktop for its library; Steam and the installed truck game for starting it; the SCS telemetry DLL for truck switch feedback; Minecraft Java with compatible Litematica/MaLiLib for its controls, plus Fabric Loader and Java 17+ for the optional indicators mod; LibreHardwareMonitor for additional compatible sensors. Supported NVIDIA readings can come directly from the driver. See the [control reference](guides/controls.md) for precise setup, supported inputs and limits.

The Windows release includes both optional game integrations. GitHub’s source archives require [building them separately](guides/customize.md#build-the-optional-integrations). Home works without either game.

> [!IMPORTANT]
> Use PawDeck only on a trusted LAN. Traffic uses unencrypted HTTP. Keep the PIN and local files private. Never forward the port to the internet. The [public website](https://milktimo6.github.io/PawDeck/) shows sample data. Your controls are served by your own PC.

## What you can control

| Panel | What you can do | What you need |
| --- | --- | --- |
| [Home](guides/controls.md#home) | Launch, restore or focus the apps you choose from the Start menu. Hold a tile to minimize or close. Mix Windows and per-app audio, tap icons to mute, choose speakers/headphones and view CPU, RAM, network and supported GPU/temperature readings. | Installed Windows apps. Some readings need compatible sensors. |
| [Discord](guides/controls.md#discord) | Toggle mute and deafen without bringing Discord forward. See status when Windows can read it. | Discord desktop and two global shortcuts. |
| [Spotify](guides/controls.md#spotify) | Play, pause, skip, shuffle, repeat and browse available playlists and albums. Open the full-width landscape player. | Spotify desktop. Exposed media controls vary by player. |
| [ETS2 and ATS](guides/controls.md#euro-truck-simulator-2) | Display your GPS crop and use 47 driving, cabin and camera controls. Read eight indicators, including switches operated with the wheel. | An installed, focused ETS2 or ATS game. Steam for the start buttons. Optional SCS plugin supplies live indicators; GPS capture is independent. |
| [Minecraft Java](guides/controls.md#minecraft-java) | Use 25 Litematica actions, including Easy Place, Auto Pick, layers, schematics and rendering. | Minecraft Java (not Bedrock), compatible Litematica and MaLiLib. Optional Fabric mod supplies live indicators. |
| [Appearance](guides/controls.md#appearance) | Tap the cat to rename your deck, switch themes or choose album colors or one of eight fixed accents. | Settings sync across paired browsers. |
| [Buttons](guides/controls.md#buttons) | Add your own buttons to open links, folders and programs, press shortcuts, type text or run several steps with one tap. | PC-only editor; up to 20 buttons with 12 steps each. No coding required. |

**Prism Launcher is optional.** PawDeck looks for the standard Minecraft Java directory and supported Prism instances. You can [register game folders from other launchers](guides/controls.md#minecraft-java) on the PC. Automatic switching depends on Java running from a recognized directory. When the game closes, PawDeck returns to Home or the other running game.

<table>
<tr><td width="50%"><img alt="Spotify landscape player" src="docs/assets/music.png"><br><b>Spotify</b></td><td width="50%"><img alt="ETS2 controls and sample route" src="docs/assets/truck.png"><br><b>Euro Truck Simulator 2</b></td></tr>
<tr><td><img alt="Minecraft Java Litematica controls" src="docs/assets/minecraft.png"><br><b>Minecraft Java</b></td><td><img alt="American Truck Simulator controls" src="docs/assets/ats.png"><br><b>American Truck Simulator</b></td></tr>
<tr><td><img alt="Choose installed apps from the Start menu" src="docs/assets/apps.png"><br><b>Choose apps</b></td><td><img alt="Choose Windows audio output" src="docs/assets/output.png"><br><b>Audio output</b></td></tr>
<tr><td><img alt="Custom buttons panel" src="docs/assets/buttons.png"><br><b>Custom buttons</b></td><td><img alt="Custom button editor on the PC" src="docs/assets/editor.png"><br><b>Button editor (PC)</b></td></tr>
<tr><td><img alt="PawDeck theme and name settings" src="docs/assets/settings.png"><br><b>Appearance</b></td><td><img alt="PawDeck in light mode" src="docs/assets/light.png"><br><b>Light mode</b></td></tr>
</table>

Screenshots and demo videos use the current dashboard with simulated data (sample music artwork, apps, readings and GPS route). They demonstrate the interface, not live Windows/game telemetry. [View the full gallery and watch the demos](https://milktimo6.github.io/PawDeck/#demos).

- [Desktop controls demo](https://milktimo6.github.io/PawDeck/assets/demo-home.mp4) · [Game panels demo](https://milktimo6.github.io/PawDeck/assets/demo-games.mp4)

## Make it yours

Tap the cat, then **Choose apps**, to fill the launcher row with up to eight apps, games and web apps from the PC’s Start menu (including supported Microsoft Store apps). Use **Buttons → Open the editor on the PC** (or **Edit your buttons** from the tray) to create shortcuts and multi-step macros without editing code. The [customization guide](guides/customize.md) shows how to change the default row, edit the layout, extend a game panel and test your work. You can also give a coding assistant a prompt like this in your local copy.

> Remove the performance graphs from Home and give the extra space to the mixer. Stop polling unused sensors. Keep both game panels and Discord working. Check the layout at 800 × 480 and 1024 × 600 in both themes.

[Try the prompt picker](https://milktimo6.github.io/PawDeck/#customize) · [More examples for adding and removing features](guides/customize.md#example-prompts)

## Find your way around

| Directory | Contents |
| --- | --- |
| [app](app/) | Windows host, launcher definitions, native icons and game controls |
| [app/web](app/web/) | Pairing screen, dashboard markup, styles and behavior |
| [integrations](integrations/) | Source and build scripts for the ETS2/ATS plugin and Fabric client mod |
| [guides](guides/) | [Installation & maintenance](guides/setup.md), [controls](guides/controls.md) and [customization](guides/customize.md) |
| [tools](tools/) and [tests](tests/) | Local icon extraction, packaging and Windows tests |
| [docs](docs/) | Public GitHub Pages gallery, previews and simulated video demos |

For help, start with [troubleshooting](guides/setup.md#troubleshooting). When [reporting an issue](https://github.com/milktimo6/PawDeck/issues), include your Windows version, browser, release and steps to reproduce it. Remove personal information from screenshots and logs.

PawDeck is an independent project by [milktimo6](https://github.com/milktimo6), with contributions from [ADeBona](https://github.com/ADeBona) and the [project contributors](https://github.com/milktimo6/PawDeck/graphs/contributors). Third-party apps and games belong to their respective owners. The SCS integration includes its [SDK license notice](integrations/ets2/SCS-license.txt).
