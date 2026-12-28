<div align="center">

# PawDeck

**Turn a spare tablet into a touch control panel for your Windows PC.**

[Download for Windows](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip) · [Explore the gallery](https://milktimo6.github.io/PawDeck/) · [Setup](guides/setup.md) · [Controls](guides/controls.md) · [Customize](guides/customize.md)

[![PawDeck home screen with the Windows mixer, Discord and music controls](docs/assets/home.png)](https://milktimo6.github.io/PawDeck/)

</div>

Leave your game on the main screen. Reach over to your tablet to turn down a browser, mute your Discord mic or change the music. PawDeck runs on your PC and serves a touch interface to paired browsers over your local network. You can use an older Android tablet in landscape with no companion app or PawDeck account.

## Start in three steps

1. **On your PC**, install [64-bit Python 3.13 or 3.14](https://www.python.org/downloads/windows/) on Windows 10 or 11. Extract the [Windows release ZIP](https://github.com/milktimo6/PawDeck/releases/latest/download/PawDeck-Windows.zip) to a writable folder.
2. **Run `Start-PawDeck.bat`.** The first start downloads Python dependencies and collects local app icons. Keep the window open. Allow connections only on your trusted private network.
3. **On the tablet**, scan the QR code that opens on the PC. Without a camera, type the address and the six-digit PIN shown with it. Run `Show-PIN.bat` on the PC to see them again. Use `Enable-Startup.bat` if you want PawDeck to run at sign-in.

**Without Python**, use `PawDeck-Setup.exe` if the [latest release](https://github.com/milktimo6/PawDeck/releases/latest) includes it. It installs PawDeck for your Windows account and adds an icon near the clock. See [Install without Python](guides/setup.md#install-without-python).

The Windows release includes both optional game integrations. GitHub’s source archives require [building them separately](guides/customize.md#build-the-optional-integrations). Home works without either game.

> [!IMPORTANT]
> Use PawDeck only on a trusted LAN. Traffic uses unencrypted HTTP. Keep the PIN and local files private. Never forward the port to the internet. The [public website](https://milktimo6.github.io/PawDeck/) shows sample data. Your controls are served by your own PC.

## What you can control

| Panel | What you can do | What you need |
| --- | --- | --- |
| [Home](guides/controls.md#home) | Launch, restore or focus the apps you choose from the Start menu. Hold a tile to minimize or close. Mix Windows and per-app audio, tap icons to mute and view performance graphs. | Installed Windows apps. Some readings need compatible sensors. |
| [Discord](guides/controls.md#discord) | Toggle mute and deafen without bringing Discord forward. See status when Windows can read it. | Discord desktop and two global shortcuts. |
| [Spotify](guides/controls.md#spotify) | Play, pause, skip, shuffle, repeat and browse available playlists and albums. Open the full-width landscape player. | Spotify desktop. Exposed media controls vary by player. |
| [ETS2 and ATS](guides/controls.md#euro-truck-simulator-2) | Display your GPS crop and use 47 driving, cabin and camera controls. Read eight indicators, including switches operated with the wheel. | The focused game. The optional SCS plugin supplies live indicators. |
| [Minecraft Java](guides/controls.md#minecraft-java) | Use 25 Litematica actions, including Easy Place, Auto Pick, layers, schematics and rendering. | Compatible Litematica and MaLiLib. The optional Fabric mod supplies live indicators. |
| [Appearance](guides/controls.md#appearance) | Tap the cat to rename your deck, switch themes or choose album colors or one of eight fixed accents. | Settings sync across paired browsers. |
| [Buttons](guides/controls.md#buttons) | Add your own buttons to open links, folders and programs, press shortcuts, type text or run several steps with one tap. | You define them on the PC. |

**Prism Launcher is optional.** PawDeck looks for the standard Minecraft Java directory and supported Prism instances. You can [register game folders from other launchers](guides/controls.md#minecraft-java) on the PC. Automatic switching depends on Java running from a recognized directory. When the game closes, PawDeck returns to Home or the other running game.

<table>
<tr><td width="50%"><img alt="Spotify landscape player" src="docs/assets/music.png"><br><b>Spotify</b></td><td width="50%"><img alt="ETS2 controls and sample route" src="docs/assets/truck.png"><br><b>Euro Truck Simulator 2</b></td></tr>
<tr><td><img alt="Minecraft Java Litematica controls" src="docs/assets/minecraft.png"><br><b>Minecraft Java</b></td><td><img alt="PawDeck theme and name settings" src="docs/assets/settings.png"><br><b>Appearance</b></td></tr>
</table>

Screenshots use a simulated session, including the music artwork, readings and GPS route. [View all six previews at full size](https://milktimo6.github.io/PawDeck/).

## Make it yours

Tap the cat, then **Choose apps**, to fill the launcher row with apps, games and web apps from the PC’s Start menu. The [customization guide](guides/customize.md) shows how to change the default row, edit the layout, extend a game panel and test your work. You can also give a coding assistant a prompt like this in your local copy.

> Remove the performance graphs from Home and give the extra space to the mixer. Stop polling unused sensors. Keep both game panels and Discord working. Check the layout at 800 × 480 and 1024 × 600 in both themes.

[Try the prompt picker](https://milktimo6.github.io/PawDeck/#customize) · [More examples for adding and removing features](guides/customize.md#example-prompts)

## Find your way around

| Directory | Contents |
| --- | --- |
| [app](app/) | Windows host, launcher definitions, native icons and game controls |
| [app/web](app/web/) | Pairing screen, dashboard markup, styles and behavior |
| [integrations](integrations/) | Source and build scripts for the ETS2 plugin and Fabric client mod |
| [guides](guides/) | [Installation & maintenance](guides/setup.md), [controls](guides/controls.md) and [customization](guides/customize.md) |
| [tools](tools/) and [tests](tests/) | Local icon extraction, packaging and Windows tests |
| [docs](docs/) | Public GitHub Pages gallery and static previews |

For help, start with [troubleshooting](guides/setup.md#troubleshooting). When [reporting an issue](https://github.com/milktimo6/PawDeck/issues), include your Windows version, browser, release and steps to reproduce it. Remove personal information from screenshots and logs.

PawDeck is an independent project. Third-party apps and games belong to their respective owners. The SCS integration includes its [SDK license notice](integrations/ets2/SCS-license.txt).
