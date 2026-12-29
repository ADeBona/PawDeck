"""Build the Windows ZIP from an explicit list of distribution files."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "VERSION","LICENSE","SECURITY.md","CHANGELOG.md","CONTRIBUTING.md",
    "app/web/room.png","app/sources.py","app/language.py","app/web/it.json","app/access.py","app/transport.py","app/jobs.py","app/web/devices.html","app/web/local.html","app/web/request.js",
    "tools/build_integrations.ps1", "README.md", "requirements.txt",
    "Start-PawDeck.bat", "Enable-Startup.bat", "Show-PIN.bat", "Edit-Buttons.bat",
    "app/server.py", "app/windows_controls.py", "app/windows_icons.py",
    "app/launchers.py", "app/start_menu.py", "app/network.py", "app/ets2.py", "app/minecraft.py",
    "app/minecraft-folders.example.json", "app/icons/PawDeck.png",
    "app/custom.py", "app/web/buttons.html", "app/web/symbols.js",
    "app/web/dashboard.html", "app/web/dashboard.css", "app/web/dashboard.js",
    "app/web/pair.html", "app/web/connect.html",
    "integrations/ets2/build.ps1", "integrations/ets2/PawDeckTelemetry.cpp",
    "app/tray.py", "tools/build_app.py", "tools/installer.iss",
    "integrations/ets2/SCS-license.txt", "integrations/ets2/PawDeckTelemetry.dll",
    "integrations/minecraft/build.ps1", "integrations/minecraft/fabric.mod.json",
    "integrations/minecraft/src/PawDeckClient.java", "integrations/minecraft/pawdeck.jar",
    "guides/setup.md", "guides/controls.md", "guides/customize.md",
    "tools/icons.py", "tools/package.py",
    *sorted(f"tests/{path.name}" for path in (ROOT / "tests").glob("test_*.py")),
    "docs/index.html", "docs/site.css", "docs/site.js",
    "docs/assets/home.png", "docs/assets/truck.png", "docs/assets/music.png", "docs/assets/vinyl.png",
    "docs/assets/light.png", "docs/assets/minecraft.png", "docs/assets/settings.png",
    "docs/assets/mark.png", "docs/assets/apps.png", "docs/assets/output.png",
    "docs/assets/buttons.png", "docs/assets/ats.png", "docs/assets/editor.png", "docs/assets/devices.png",
    "docs/assets/demo-home.mp4", "docs/assets/demo-games.mp4",
)


def build():
    for name in FILES:
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise SystemExit(f"Missing file or unexpected link: {name}")
    folder = ROOT / "outputs"
    folder.mkdir(exist_ok=True)
    target = folder / "PawDeck-Windows.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, "PawDeck/" + name)
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise SystemExit("Package integrity check failed")
    print(f"{target.name}  SHA-256  {sha256(target.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    build()
