# Install and manage PawDeck

[Home](../README.md) · [Controls](controls.md) · [Customization](customize.md) · [Security](../SECURITY.md)

## Finding the PIN

On Windows, click the cat by the clock and choose **Pair a tablet**. In the installed edition you can also search Start for **PawDeck - Pair a tablet** and confirm the prompt on your PC. Find the six-digit PIN above the QR code. A saved HTML file cannot generate one. Opening a new pairing window replaces any previous PIN.

Bookmark the complete **https://** address shown by the PC. Some tablet browsers try plain HTTP when you enter just the IP and port, which can look like a connection failure. Compare the certificate fingerprint on the two devices before entering a PIN.

## Before you start

Use Windows 10 or 11 x64, signed in as a regular user. Choose a trusted private network shared with a tablet. Allow inbound TCP on the configured port (default 8787) only on your private network. Do not forward the port. Use a current browser with JavaScript, cookies, TLS and CSS Grid. The supported layout is a landscape tablet at least 800 × 480 CSS pixels. Small phones may scroll and are not a supported layout.

Download one package from [Releases](https://github.com/milktimo6/PawDeck/releases/latest). Compare `Get-FileHash .\PawDeck-Setup.exe -Algorithm SHA256` or the corresponding ZIP hash with `SHA256SUMS.txt`. The installer is unsigned.

## Install without Python

Run `PawDeck-Setup.exe` and start PawDeck from the Start menu. It includes a Python runtime and installs for the current Windows user. Look for the tray icon near the clock, including under the hidden icons arrow.

## Install from the ZIP and pair

For the portable version, install 64-bit Python 3.13 or 3.14. Extract `PawDeck-Windows.zip` into a private, writable folder. Run `Start-PawDeck.bat`. The first run downloads dependencies. A changed requirements file triggers a fresh dependency check. The application runs from the Windows tray.

Both editions use the same pairing flow.

1. Click the tray icon and choose **Pair a tablet**. This opens a PC-only page with the current address, certificate fingerprint, countdown and PIN. If the pairing window closes, use the tray again.
2. Scan the QR code for the address or type the complete `https://` address shown on the PC. The code contains the address only. With several networks, choose the one shared by the tablet.
3. Before entering the PIN, compare the certificate’s SHA-256 fingerprint in the tablet browser’s certificate details with the PC display. Local certificates are self-signed. Stop if the values differ or cannot be verified. No system-wide trust installation is required.
4. Type the six-digit PIN within two minutes. It works once. Repeat for another device. A paired browser can use controls for seven days unless revoked. Use the same browser profile and keep its cookies.
5. Tap the cat for the device ID, name, appearance and launcher. On the PC, **Devices and permissions** lists each ID and expiry. Choose **View only**, **Control**, **Enable macros** or **Revoke**. The browser never receives PC administration privileges through pairing.

## Automatic startup

Choose **Start when I sign in** from the tray. Click it again to disable it. The portable copy must stay in the same folder. The legacy ZIP helper scripts now point to the matching tray commands. Direct links to the old PIN and editor pages no longer authorize access.

## Maintenance

- **From 1.x** — Quit the old host and remove its old PawDeck shortcut from `shell:startup` if present. Run only one edition. The installer keeps user settings. For the ZIP, extract into a new folder and copy only reviewed `config.json`, `buttons.json` and `minecraft-folders.json` into `app`. Never import a 1.x token. Pair again and replace old HTTP bookmarks. Review unavailable button targets and enable macros separately for each trusted device.
- **Newer ZIP updates** — Quit first and back up your private profile. Use the same host and Windows account. Retain the protected `tls` directory and `secrets.json` only for the same installation. Keep your backups outside the repository.
- **Stop or remove** — Use **Quit PawDeck**. Disable startup first if removing. Uninstall the installer edition in Windows Settings or remove the extracted portable directory after saving any wanted settings. Remove private app data separately when no longer needed.

## Local files and privacy

The installer stores the profile under `%APPDATA%\PawDeck`. The ZIP uses its own `app` directory. Restrict access to your Windows account.

| File | Purpose |
| --- | --- |
| `config.json` | Port, appearance, launcher and optional local hardware sensors |
| `secrets.json` | Expiring device records and token digests |
| `tls/` | Private key and self-signed certificate for each address |
| `buttons.json` | Local actions, paths and text in plain text |
| `minecraft-folders.json` | Optional Minecraft Java directories |
| `deck.log` and backups | Local diagnostics and recovery |

The default interface is English. To use Italian, quit PawDeck and set the "language" field to "it" in your local file `config.json`. Restart the PC app.

Keep these files private. The public website uses simulated previews. [Read the security model](../SECURITY.md).

## Troubleshooting

| Symptom | Check |
| --- | --- |
| The tablet cannot connect | Unlock Windows. Open **Pair a tablet** again and compare the HTTPS address. Check the private firewall profile, Wi-Fi isolation and network. Do not use loopback from the tablet. |
| Certificate warning | Check the complete SHA-256 fingerprint on the PC. A new address or certificate changes it. Stop if uncertain. |
| Expired or incorrect PIN | Open a fresh window from the tray. Wait for address-specific backoff after unsuccessful attempts. |
| PC page refuses access | Open it again from the tray. Each link works once for 45 seconds. The browser’s local admin session expires after 15 minutes. |
| Buttons are disabled | Check **Devices and permissions**, enable macros intentionally, and verify the PC’s target files and active window. |
| Blank GPS or setup denied | Keep the game focused for GPS. Grant one preview or Minecraft change in **Devices and permissions**, then perform it within 60 seconds. Close Minecraft before changing files. |
| Missing browser or app | Set the default browser in Windows or select the desired app in **Choose apps**. Refresh the Start menu after installation. |
| Missing temperature | LibreHardwareMonitor is optional. Only `http://127.0.0.1:8085/data.json` or another local nonprivileged port at the same path is supported. Redirects are rejected. |

For a normal bug, include release, browser and steps in a [GitHub issue](https://github.com/milktimo6/PawDeck/issues). Remove identifying details. Use [private reporting](../SECURITY.md) for security issues.
