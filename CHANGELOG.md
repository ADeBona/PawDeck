# Changelog

## Unreleased

- The selected truck game is readable again in the Games menu of the dark theme.
- Buttons whose file, folder or disk is missing stay on the tablet and in the editor. Before, the next save deleted them. Buttons from 1.x that need a review also appear in the editor.
- The panel name is no longer cut when the date is long. On narrow screens the dashboard no longer runs past the right edge with Apple Music or YouTube Music.
- An address typed without `https://` now opens the encrypted page. Before, the browser showed a connection error.
- Choose the language from the tablet. A new installation follows the language of Windows. More Italian texts, including the readings and the button errors.
- The Vinyl background is 355 KB instead of 2.3 MB, so it appears sooner on old tablets.

## 2.1.0 · 2026-12-29

- Added Normal and Vinyl full-screen styles. The sleeve and label use the current artwork. The tonearm follows playback and seeking when timing is available.
- Added Spotify, Apple Music and YouTube Music preferences with separate Home session routing. Browser fallback requires an explicit choice.
- Added a truck simulator preference and installed Minecraft launcher discovery. A running truck game takes priority over the saved shortcut.
- Revised tablet settings, control feedback, keyboard focus and Italian labels. The PC displays its PIN above the QR code. The Windows installer adds a pairing shortcut with local confirmation.
- Upgrading from 2.0 preserves the profile and unexpired paired sessions.

## 2.0.0 · 2026-12-29

### Upgrade

Quit 1.x and disable its old Startup shortcut. Reopen PawDeck, choose **Pair a tablet** in the Windows tray, verify the HTTPS fingerprint and enter the new PIN. Replace old HTTP bookmarks. Previous global cookies and PINs no longer work. Review each device in **Devices and permissions**. Macros start disabled. [Full upgrade steps](guides/setup.md).

### Changes

- Individual seven-day sessions, revocation, view and control roles, PC-only administration, expiring one-use PINs, per-address backoff and local HTTPS.
- PC approval for full truck game previews and Minecraft changes. Rate-limited capture, strict request validation, local-only sensor URLs and atomic settings and button saves.
- PC button editor with validation, undo, duplicate and a countdown before testing. Macros recheck local targets and foreground focus, support cancellation and limit waits and typing.
- English and Italian are served from one codebase. Set the language in the local profile.
- Automatic default browser and app detection. Preferences stay in local files.
- Bounded COM work, coalesced reads, cached game state and safer Discord and Java detection.
- Request deadlines, offline controls with retry, dialog keyboard navigation and preserved drafts. Designed for tablets from 800 × 480 CSS pixels in landscape.
- Windows CI builds the two optional game integrations from source and verifies SDK downloads. Installer and ZIP ship with checksums.

## 1.2.0

Added a Windows installer, QR pairing, configurable launcher, custom buttons, output switching and American Truck Simulator support.

## 1.1.0

Introduced the English dashboard, flexible Minecraft folders and customization guides.
