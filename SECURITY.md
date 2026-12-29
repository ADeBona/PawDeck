# Security policy

## Reporting a vulnerability

Please use **Report a vulnerability** in [GitHub Security](https://github.com/milktimo6/PawDeck/security/advisories/new) when available. If unavailable, open a public issue asking for a private contact channel without including details. Include the release and general environment in the private report. Never send a PIN, cookie, QR code, TLS private key, complete log, device record, button file or personal path.

Only the latest stable 2.x is maintained. Upgrade both the PC and the bookmarked tablet address. Version 1.x used a shared credential over HTTP. Quit any old copy and remove its automatic startup entry.

## Trust boundaries

- Run PawDeck as a regular Windows user on an unlocked PC and a trusted private network. Do not forward the port or expose it via a public tunnel. Restrict Windows Firewall to the private profile and local subnet.
- LAN connections use TLS 1.2 or newer. Compare the certificate SHA-256 fingerprint on the PC and tablet **before** entering the PIN. A self-signed certificate does not establish identity on its own. If the fingerprints differ or your browser cannot verify the certificate, stop. A changed address or renewed certificate requires a fresh check.
- Pairing opens from the tray for two minutes. A PIN works once. Failed attempts back off separately by IP. Device cookies are Secure, HttpOnly and SameSite=Strict with a seven-day absolute expiry. Only digests persist on the PC. Revoke a lost device immediately. A stolen live cookie still grants that device's rights until revocation or expiry.
- The tray opens a loopback-only browser session via a single-use ticket valid for 45 seconds. PC administration expires after 15 minutes. Closing the page does not immediately invalidate this browser session. Keep the Windows account and default browser trusted. Local administrators, malicious processes running as your Windows user and browser extensions are outside this boundary. Lock Windows when you leave.
- View access includes potentially sensitive media titles, app names and system readings. Control also allows starting and closing apps and sending game or media commands. Device macros start disabled. Enabling them delegates actions defined on the PC, including opening programs and typing in the foreground window. Do not save passwords in buttons. A focus check cannot determine whether a window is safe to type into.
- GPS streaming captures a region of the focused truck game. A full calibration preview and each Minecraft configuration or mod change require separate, single-use approvals from the PC. Avoid showing sensitive information in a game window.
- Protect your local profile, especially `tls/`, `buttons.json` and backups. Never share a running installation. Use the clean release archive.

## Distribution

Release builds compile the integrations at the same commit, check SDK hashes and produce both downloads plus `SHA256SUMS.txt`. Compare the SHA-256 digest with the release asset before installing. The Windows executable is unsigned. A checksum obtained from the same source cannot protect against compromise of that source.
