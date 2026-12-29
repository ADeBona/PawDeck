# PawDeck control reference

[Home](../README.md) · [Setup](setup.md) · [Customization](customize.md) · [Preview gallery](https://milktimo6.github.io/PawDeck/)

## Home

- **Quick launch** detects installed apps and the default Windows browser. Tap to open or focus, or hold to minimize or request a normal close. Choose a different browser from the Start menu if needed.
- **Mixer** controls master volume and active Windows audio sessions. Tap the speaker or an app icon to mute or unmute. Apps with multiple sessions under the same executable share a row. Play audio first if a row is missing.
- **Audio output** is the button at the top right of the mixer. Tap it to choose between the connected speakers, headphones and screens. If Windows uses a separate device for calls, that one does not change.
- **Now playing** follows Windows media sessions, favoring a playing session and the preferred player. Use the Spotify panel to target Spotify specifically.
- **Performance** shows CPU and RAM usage and network throughput. The optional [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) web server can supply CPU temperatures and compatible GPU readings. PawDeck checks `http://127.0.0.1:8085/data.json` by default. Keep the sensor service local. On NVIDIA systems, PawDeck reads GPU load and temperature from the driver. There is no FPS counter.
- **Clock and date** follow the tablet. The connection indicator reflects communication with the PC. Media and sensor polling pause when paired browsers stop requesting state.

## Appearance

Tap the cat at the top left. Choose a panel name of 1–24 characters, **Dark** or **Light**, then **Album cover** or **Fixed color**. The eight fixed accents are Mint, Sky, Lavender, Pink, Coral, Orange, Yellow and Lime. **Save changes** stores these settings on the PC and updates other paired browsers. **Cancel** discards your preview. The full-screen button toggles the current browser when supported.

### Choose apps

The list shows the apps in the PC’s Start menu, including Microsoft Store apps, web apps installed from Chrome or Edge, and games with a Steam or Epic Games shortcut there. Tap an app to add it, up to eight. Tap one in the row above the list to move or remove it. **Save row** stores the row on the PC and updates other paired browsers. **Default row** brings back the original one.

An app that opens in a Command Prompt, PowerShell or Java window starts from its tile, but PawDeck cannot tell which of those windows belongs to it. The same is true for games started by a launcher other than Steam.

## Discord

In the Windows Discord desktop client, open **User Settings → Keybinds** and add two global shortcuts. Record the indicated left and right modifier keys.

| Discord action | Shortcut |
| --- | --- |
| Toggle Mute | Left Ctrl + Right Shift + F11 |
| Toggle Deafen | Left Ctrl + Right Shift + F10 |

If the voice state is unknown, no hotkey is sent. Leave the keybind editor and test the shortcuts on the keyboard. In a voice call, tap the microphone or headphones on Home. PawDeck sends the global shortcut while your current app stays in front. Deafen also affects the mic, so undeafen first if needed. These controls affect Discord. The mixer’s Discord slider controls local playback volume separately.

Status depends on what the desktop client exposes through Windows accessibility. Client updates, language and minimized windows can limit detection. Verify the buttons in Discord if a change is unconfirmed.

## Music and Vinyl

Tap the cat, choose **Music service** and **Full-screen player**, then save. Tap the service name at the top to enter full screen. Normal shows large cover art. Vinyl puts it on a sleeve and a rotating label. Tap the record to pause or play. The arm follows position and duration, including after a seek. Without a timeline it stays at the outer groove. The tablet animates the record at 33⅓ RPM and respects reduced motion.

- Spotify, Apple Music and YouTube Music use Windows media sessions. Open the selected service and start playback on the PC. Each app determines which artwork, timing and transport controls it shares. Only Spotify desktop offers library browsing. For other services the sleeve opens the app or its web player.
- On Home, choose **Follow active media** for general Windows playback or **Selected service only** to keep a video from taking over. Changing services selects the latter. The full-screen player always requests the selected service.
- For web playback, leave the music tab visible in its own window so the window title can be matched to the track and service. Some browsers hide these details. **Use single browser session** explicitly lets PawDeck use an unidentified browser session when there is only one. That can control unrelated audio. Disable it if you share the browser with other media.

## Game preferences

Choose **Automatic**, **Euro Truck Simulator 2** or **American Truck Simulator** in Settings. The choice controls the shortcut when no game is running. The running game takes priority and uses its own GPS crop.

Choose the Minecraft launcher found on this PC. PawDeck checks the Windows Start menu, common installation folders and known Prism locations while a tablet is connected. Recheck after a minute if you just installed one. Automatic picks the first match, preferring Prism. The play button opens the launcher. Instance discovery and Litematica setup remain separate. Use the game folder guide below for other instance layouts.

## Spotify

1. Open Spotify desktop on the PC and play a track. The Home card follows the active media session. Tap **Spotify** for the landscape player.
2. Use previous, play/pause, next, shuffle and repeat. Availability and repeat modes depend on the session Windows exposes.
3. Tap the album artwork to open **Your library**. Open an available playlist or album, refresh the list or load more entries. The library uses Spotify’s desktop accessibility controls and visible thumbnails. The list may be partial.
4. For missing items, restore Spotify, expand **Your Library**, remove filters and refresh. Missing artwork or changed controls can depend on the window layout, UI language or Spotify version.

## Buttons

Choose **Edit your buttons** in the Windows tray. Only the PC can open the editor. Create up to 20 buttons. Use **Undo** to reverse an edit, **Duplicate** to copy a button, or **Test** to run it after a three-second delay. A test performs real actions. Switch to the target window during the countdown.

Give each button a name, a symbol and a color, then choose what it does. A button can have up to 12 steps, which run in order.

| Step | What it does |
| --- | --- |
| Open | Opens a link, a file, a folder or a program. Paste its path from **Copy as path** in File Explorer. Links such as `steam://rungameid/227300` work too. |
| Press keys | Sends a shortcut to the window in front of you. The editor reads the key you press. Print Screen, F13–F24 and media keys are in the **Other keys** list. |
| Type text | Types up to 500 characters in the window in front of you. |
| Wait | Pauses for 0.1 to 10 seconds, for example while a program opens. |

**Save** syncs button labels and opaque IDs to paired devices. Enable macros separately in **Devices and permissions**. Only HTTP(S), numeric Steam game IDs and existing local paths are accepted. If a file, folder or disk is missing, the button stays and the editor marks its target. Tapping it does nothing until the target is back. Keep waits and typing within 20 seconds. A change of foreground window stops subsequent keyboard input. Stop a running macro from the tray or the tablet. Never save passwords.

Windows does not accept Win + L or Ctrl + Alt + Delete from a program. Keys do not reach a window that runs as administrator unless PawDeck does too.

## Game switching

Select **Games** to open either game panel manually. When a supported game starts, paired browsers switch to its panel automatically. Switching to another window pauses in-game input. A manual panel choice stays in place until the next game start or exit. Closing the game returns to Home or the other running game.

## Euro Truck Simulator 2

**Start ETS2** uses Steam. PawDeck recognizes the Windows x64 game in `Euro Truck Simulator 2\bin\win_x64\eurotrucks2.exe`. Keep the game in focus. Compare your key assignments with [the command map](../app/ets2.py) if you have changed them.

The same panel works with **American Truck Simulator**, in `American Truck Simulator\bin\win_x64\amtrucks.exe`. Both games have the same default keys. The start buttons show the games that Steam has installed. The browser remembers one GPS crop for each game.

### Navigator

In **Devices and permissions**, allow one GPS preview before setting a crop. This grant expires in 60 seconds. Leave the in-game GPS visible in the driving view. Choose **Set crop** and tap the upper-left and lower-right corners of the GPS in the captured game window. The PC remembers a crop for each device and game. Choose it within two minutes of an approved preview. Use the expand button for a larger view. Recalibrate after changes to resolution or HUD scale. For a black image, try borderless windowed mode. Windows may outline the captured window. The tablet mirrors the visible map, so hiding the in-game map hides the source too.

### Controls

The 47 fixed commands use keyboard scan codes. The labels below describe typical US keyboard positions. Your keyboard layout and custom game bindings can change their meaning.

| Group | Functions and keys |
| --- | --- |
| Quick controls | Engine E, lights L, high beams K, wipers P, hazards F |
| Map | Map M, zoom F5, HUD F3 |
| Driving | Parking brake Space, differential lock V, lift axle U, cruise C, cruise down/up/resume on numpad − / + / divide, trailer T, interact Enter |
| Truck | Horn H, flash J, air horn N, retarder down/up on apostrophe and semicolon, engine brake B |
| Cab | Dashboard I, mirrors F2, beacon O, previous/next station Page Up/Page Down, radio R, adjustments F4, trip F6, service F7 |
| Views | Cab, chase, top down, roof, window, bumper, wheel and drive-by on 1–8. Cycle views on 9. |
| Extra | Menu Escape, pause Pause, cursor F1, garage G, photo equals, screenshot F10 |

### Live indicators

With the game closed, copy `integrations/ets2/PawDeckTelemetry.dll` from the Windows ZIP or the installed PawDeck integrations folder into `bin/win_x64/plugins` inside the game directory. Create the plugins folder if needed. The same file works in both games. Start the game and accept the SDK notice if you want to load this plugin.

The telemetry plugin reports parking lights, low beams, high beams, engine, wipers, parking brake, beacon and hazards. Three dots represent off, parking and low beams. High beams have a separate blue indicator. Changes from a wheel or keyboard also appear on the tablet. Without telemetry the commands still work, but switch positions are unknown. The GPS uses Windows capture independently.

## Minecraft Java

**Prism Launcher is optional.** PawDeck recognizes Java processes by their working directory. Foreground commands also require a focused GLFW game window. This integration is for Minecraft Java with compatible [Litematica](https://modrinth.com/mod/litematica) and [MaLiLib](https://modrinth.com/mod/malilib) versions. Bedrock is unsupported.

| Installation | Folder detection |
| --- | --- |
| Standard Minecraft Java | `%APPDATA%\.minecraft` is checked automatically after the game creates its files. |
| Prism | PawDeck checks the installed launcher’s data in `%APPDATA%\PrismLauncher`, a portable copy in `Documents\PrismLauncher` and the instance folder chosen in Prism’s settings. Each profile needs `instance.cfg` next to its `minecraft` or `.minecraft` folder. The **Open Prism** button appears only if the launcher is found. |
| Custom profiles and other launchers | Register the actual game folder on the PC. Java must use that directory as its working directory. Launchers that set a different working directory may not be detected. |

### Add a game folder

1. Start the profile once, then close Minecraft. Locate the directory containing `mods`, `config` or `options.txt`. Use a real local folder. Point to the game data, one level below the instance folder when applicable.
2. Copy [app/minecraft-folders.example.json](../app/minecraft-folders.example.json) to `app/minecraft-folders.json` and replace the example paths. Use forward slashes or escaped backslashes. Environment variables such as `%APPDATA%` work.

```json
{
  "folders": [
    "%USERPROFILE%/Games/Minecraft/Builder",
    "%APPDATA%/ExampleLauncher/instances/Survival/.minecraft"
  ]
}
```

3. Reopen **Games → Minecraft → Set up keys**. Check spelling and JSON syntax if a directory is missing. Paths are configured on the PC. The browser can only select registered profiles. The file is ignored by Git.

### Configure Litematica

1. Prepare the profile with compatible mods. Launch it once, close the game and back up your profile before editing keybindings.
2. Grant one Minecraft change in the PC tray under **Devices and permissions** for each write or mod install. Use the grant within 60 seconds. In **Set up keys**, locate the profile. Expand the proposed changes, then use **Add shortcuts** if needed. PawDeck keeps existing bindings and backs up an existing `config/litematica.json` before writing. Review conflicts with other mods yourself.
3. For live status on Fabric, select **Install Easy Place and Auto Pick indicators**. Alternatively copy `integrations/minecraft/pawdeck.jar` from the Windows ZIP or installed PawDeck integrations folder into that profile’s `mods` folder once. Restart Minecraft. The mod needs Java 17 or newer and a compatible Fabric Loader, Litematica and MaLiLib combination.
4. Focus the game on the PC. Try a layer control with a schematic loaded. Avoid pressing shortcuts while using chat or other in-game text fields. Check your server’s mod rules before using placement aids.

| Group | Actions |
| --- | --- |
| Placement | Easy Place and Auto Pick |
| Layers | Previous and next layer, previous and next layer mode, set layer here |
| Schematics | Main menu, loaded files, placements, position, materials, verifier, selections, area and settings |
| Rendering | Toggle all rendering, schematic, overlay, translucency, placement boxes, selection boxes, tool, restrictions and block info |

Easy Place reads the placement mode. Auto Pick reads **Pick Block**. To pick automatically when placing, match `pickBlockLast` to Use. The setup assistant recognizes the default right mouse button. With a custom Use key, check this pairing manually. The client mod reports changes from the keyboard or tablet via a small local file. Green means Easy Place is on, blue means Auto Pick is on and a gray dot means off. **Indicators offline** means the state is unknown. A mod update may change the configuration fields or hotkey names.

If key setup fails, close all running copies of that profile, check its `mods` folder and review [the supported bindings](../app/minecraft.py). To uninstall the indicators, close the game and remove only `pawdeck.jar` from its mods folder.
