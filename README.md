<div align="center">

# PawDeck

**Turn a spare tablet into a touch control panel for your Windows PC.**

[Windows installer](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Setup.exe) · [Portable ZIP](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip) · [Explore the gallery](https://milktimo6.github.io/PawDeck/) · [Setup](guides/setup.md) · [Controls](guides/controls.md) · [Customize](guides/customize.md)

[![PawDeck home screen with the Windows mixer, Discord and music controls](docs/assets/home.png)](https://milktimo6.github.io/PawDeck/)

</div>

Leave your game on the main screen. Reach over to your tablet to turn down a browser, mute your Discord mic or change the music. PawDeck runs on your PC and serves a touch interface to paired browsers over your local network. You can use an older Android tablet in landscape with no companion app or PawDeck account.

## New in 2.1

[![Vinyl mode with a rotating album label and tonearm](docs/assets/vinyl.png)](guides/controls.md#music-and-vinyl)

Choose **Normal** or **Vinyl** in the cat menu. Vinyl puts your current cover on the sleeve and spinning record. Tap the record to pause. The arm moves with the track when Windows shares its timeline.

Choose Spotify, Apple Music or YouTube Music, pick a truck simulator and launch Minecraft with an installed launcher. [Player and game settings](guides/controls.md#music-and-vinyl) · [Finding your PIN](guides/setup.md#finding-the-pin)

**Upgrading from 1.x? Pair each tablet again.** The new address uses HTTPS. Browser sessions expire after seven days. The PC tray lets you revoke a device, choose view or control access and enable macros separately. The button editor now includes validation, undo, duplicate and a test countdown. The dashboard can recover from a stalled connection without losing a settings draft.

[Release notes](CHANGELOG.md) · [Upgrade guide](guides/setup.md#maintenance) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)

<details>
<summary>Preview device permissions in PawDeck 2.0</summary>

![PC permissions with two simulated tablets](docs/assets/devices.png)

</details>

## Get started in three steps

1. **Install on your Windows PC.** Download [PawDeck-Setup.exe](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Setup.exe) from [Releases](https://github.com/milktimo6/PawDeck/releases/latest). It contains its own runtime; Python and administrator rights are not required. Use the Start menu or the PawDeck icon near the clock.
2. **Connect on the same private network.** Choose **Pair a tablet** in the Windows tray. Scan the address QR or type the displayed HTTPS address, match the certificate fingerprint on both screens and enter the one-time PIN within two minutes.
3. **Make it yours.** PawDeck detects available apps and your Windows browser. The interface defaults to English with an [Italian option](guides/setup.md#local-files-and-privacy). Tap the cat to change the launcher and appearance. Use **Edit your buttons** on the PC and enable macros only for devices you trust.

**Prefer the ZIP?** Download [PawDeck-Windows.zip](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip), install [64-bit Python 3.13 or 3.14](https://www.python.org/downloads/windows/), extract the archive to a writable folder and run `Start-PawDeck.bat`. The first run downloads dependencies. Pair, edit and manage startup from the tray. [Both installation methods and troubleshooting](guides/setup.md).

The installer is unsigned. Compare the download with `SHA256SUMS.txt` on the same release. The Windows build compiles both integrations from the tagged source.

## Requirements and optional extras

| Needed for normal use | Not required for normal use |
| --- | --- |
| Windows 10 or 11, x64-compatible PC with the user signed in; PawDeck running during use | No Python with the installer, no administrator privileges for installation, no dedicated server or extra control hardware |
| Landscape tablet or second screen, at least 800 × 480 CSS pixels, with a modern HTTPS browser | No companion app, camera, account or cloud relay required |
| PC and controller on the same trusted LAN; local TCP port 8787 by default | No internet for the local dashboard after setup; individual apps may need internet and their own accounts |
| Windows apps installed for the functions that use them | No Spotify, Discord, Steam, ETS2, ATS, Minecraft, Prism Launcher, sensor service or game mod required for Home |

**Only if you want them:** Discord's two global keybinds; Spotify desktop for its library; Steam and the installed truck game for starting it; the SCS telemetry DLL for truck switch feedback; Minecraft Java with compatible Litematica/MaLiLib for its controls, plus Fabric Loader and Java 17+ for the optional indicators mod; LibreHardwareMonitor for additional compatible sensors. Supported NVIDIA readings can come directly from the driver. See the [control reference](guides/controls.md) for precise setup, supported inputs and limits.

The Windows release includes both optional game integrations. GitHub’s source archives require [building them separately](guides/customize.md#build-the-optional-integrations). Home works without either game.

> [!IMPORTANT]
> Use PawDeck on a trusted private network with Windows unlocked. Never forward the port. [Verify the local certificate](guides/setup.md#install-from-the-zip-and-pair) before entering your PIN. Keep your profile and private keys local.

## What you can control

| Panel | What you can do | What you need |
| --- | --- | --- |
| [Home](guides/controls.md#home) | Launch, restore or focus the apps you choose from the Start menu. Hold a tile to minimize or close. Mix Windows and per-app audio, tap icons to mute, choose speakers/headphones and view CPU, RAM, network and supported GPU/temperature readings. | Installed Windows apps. Some readings need compatible sensors. |
| [Discord](guides/controls.md#discord) | Toggle mute and deafen without bringing Discord forward. See status when Windows can read it. | Discord desktop and two global shortcuts. |
| [Music](guides/controls.md#music-and-vinyl) | Normal and Vinyl players for Spotify, Apple Music and YouTube Music. | Windows media controls vary by player. Library browsing needs Spotify desktop. |
| [ETS2 and ATS](guides/controls.md#euro-truck-simulator-2) | Display your GPS crop and use 47 driving, cabin and camera controls. Read eight indicators, including switches operated with the wheel. | An installed, focused ETS2 or ATS game. Steam for the start buttons. Optional SCS plugin supplies live indicators; GPS capture is independent. |
| [Minecraft Java](guides/controls.md#minecraft-java) | Use 25 Litematica actions, including Easy Place, Auto Pick, layers, schematics and rendering. | Minecraft Java (not Bedrock), compatible Litematica and MaLiLib. Optional Fabric mod supplies live indicators. |
| [Appearance](guides/controls.md#appearance) | Tap the cat to rename your deck, switch themes or choose album colors or one of eight fixed accents. | Settings sync across paired browsers. |
| [Buttons](guides/controls.md#buttons) | Add your own buttons to open links, folders and programs, press shortcuts, type text or run several steps with one tap. | PC-only editor and a per-device macro grant. Up to 20 buttons with 12 steps each. No coding required. |

**Prism Launcher is optional.** PawDeck looks for the standard Minecraft Java directory and supported Prism instances. You can [register game folders from other launchers](guides/controls.md#minecraft-java) on the PC. Automatic switching depends on Java running from a recognized directory. When the game closes, PawDeck returns to Home or the other running game.

<table>
<tr><td width="50%"><img alt="Spotify landscape player" src="docs/assets/music.png"><br><b>Spotify</b></td><td width="50%"><img alt="ETS2 controls and sample route" src="docs/assets/truck.png"><br><b>Euro Truck Simulator 2</b></td></tr>
<tr><td><img alt="Minecraft Java Litematica controls" src="docs/assets/minecraft.png"><br><b>Minecraft Java</b></td><td><img alt="American Truck Simulator controls" src="docs/assets/ats.png"><br><b>American Truck Simulator</b></td></tr>
<tr><td><img alt="Choose installed apps from the Start menu" src="docs/assets/apps.png"><br><b>Choose apps</b></td><td><img alt="Choose Windows audio output" src="docs/assets/output.png"><br><b>Audio output</b></td></tr>
<tr><td><img alt="Custom buttons panel" src="docs/assets/buttons.png"><br><b>Custom buttons</b></td><td><img alt="Custom button editor on the PC" src="docs/assets/editor.png"><br><b>Button editor (PC)</b></td></tr>
<tr><td><img alt="PawDeck theme and name settings" src="docs/assets/settings.png"><br><b>Appearance</b></td><td><img alt="PawDeck in light mode" src="docs/assets/light.png"><br><b>Light mode</b></td></tr>
</table>

The gallery includes 2.1 Vinyl and Settings, the 2.0 device manager and editor alongside 1.2 dashboard examples and videos with simulated data (sample music artwork, apps, readings and GPS route). They demonstrate the interface, not live Windows/game telemetry. [View the full gallery and watch the demos](https://milktimo6.github.io/PawDeck/#demos).

- [Desktop controls demo](https://milktimo6.github.io/PawDeck/assets/demo-home.mp4) · [Game panels demo](https://milktimo6.github.io/PawDeck/assets/demo-games.mp4)

## Make it yours

Tap the cat, then **Choose apps**, to select up to eight Windows apps. Use **Devices and permissions** in the PC tray for access control, one-time GPS previews and Minecraft changes. No personal paths belong in the repository.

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

Reuse and modification are welcome under the [MIT license](LICENSE). Keep the copyright and license notice. If you republish PawDeck, please also credit [milktimo6](https://github.com/milktimo6) and link to this project.
