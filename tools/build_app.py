"""Build PawDeck-Setup.exe, which needs no Python. Run on Windows with PyInstaller, Pillow and Inno Setup 6."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs"
APP = OUTPUT / "app" / "PawDeck"
INTEGRATIONS = ("integrations/ets2/PawDeckTelemetry.dll", "integrations/ets2/SCS-license.txt", "integrations/minecraft/pawdeck.jar")
COMPILER = shutil.which("iscc") or os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Inno Setup 6", "ISCC.exe")


def licenses(folder):
    """Copy the licenses of Python and of the packages inside the app."""
    folder.mkdir()
    shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", folder / "Python.txt")
    waiting = [re.match(r"[\w.-]+", line)[0] for line in (ROOT / "requirements.txt").read_text("utf-8").split()]
    done = {"pyinstaller"}
    while waiting:
        name = re.sub(r"[-_.]+", "-", waiting.pop()).lower()
        if name in done:
            continue
        done.add(name)
        try:
            package = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue  # An optional dependency that is not installed
        waiting += [re.match(r"[\w.-]+", text)[0] for text in package.requires or () if "extra ==" not in text]
        for file in package.files or ():
            if ".dist-info/" in file.as_posix() and re.match(r"(LICEN[CS]E|COPYING|NOTICE)", file.name, re.I):
                shutil.copy(file.locate(), folder / f"{name}-{Path(file.name).stem}.txt")


def build():
    for name in INTEGRATIONS:
        if not (ROOT / name).is_file():
            raise SystemExit(f"Missing {name}. Build it, or take it from the last release.")
    import PyInstaller.__main__
    shutil.rmtree(APP.parent, ignore_errors=True)
    PyInstaller.__main__.run([
        str(ROOT / "app/tray.py"), "--name=PawDeck", "--windowed", "--noconfirm", "--clean", "--log-level=WARN",
        f"--icon={ROOT / 'app/icons/PawDeck.png'}", f"--paths={ROOT / 'app'}", f"--paths={ROOT / 'tools'}",
        f"--add-data={ROOT / 'app/web'}:web", f"--add-data={ROOT / 'app/icons/PawDeck.png'}:icons",
        "--exclude-module=tkinter", f"--distpath={APP.parent}", f"--workpath={OUTPUT / 'work'}", f"--specpath={OUTPUT / 'work'}",
    ])
    for name in INTEGRATIONS:
        (APP / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, APP / name)
    licenses(APP / "licenses")


def check(program):
    """Start the app with empty settings, pair with it and read its state."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        data = Path(folder) / "PawDeck"
        data.mkdir()
        (data / "config.json").write_text('{"port": 8799}')
        (data / "secrets.json").write_text('{"pin": "123456", "token": "test"}')
        process = subprocess.Popen([program], env={**os.environ, "APPDATA": folder})
        try:
            for attempt in range(60):
                time.sleep(.5)
                try:
                    page = urllib.request.urlopen("http://127.0.0.1:8799/connect", timeout=5).read().decode()
                    break
                except OSError:
                    if process.poll() is not None or attempt == 59:
                        raise SystemExit("The app did not start.")
            def ask(path, **options):
                request = urllib.request.Request("http://127.0.0.1:8799" + path, headers={"X-Deck": "1", "Cookie": "deck=test"}, **options)
                return urllib.request.urlopen(request, timeout=10).read()
            assert "123456" in page and "<svg" in page
            ask("/api/pair", data=b'{"pin": "123456"}')
            version = re.search(r'name="revision" content="(\w+)"', ask("/").decode())[1]
            ask("/api/state?v=" + version)
            time.sleep(6)
            state = json.loads(ask("/api/state?v=" + version))
            log = (data / "deck.log").read_text("utf-8")
            print("Readings:", ", ".join(f"{item['label']} {item['value']}" for item in state["stats"]))
            print(log)
            assert state["stats"] and state["ctx"] and "unavailable components" not in log and "Error" not in log.replace("COMError", "")
            assert ask("/icons/Files.png").startswith(b"\x89PNG") and (data / "icons" / "Files.png").is_file()
        finally:
            process.kill()
            process.wait()


if __name__ == "__main__":
    build()
    check(APP / "PawDeck.exe")
    version = (sys.argv[1:] or ["0.0"])[0].removeprefix("v")
    subprocess.run([COMPILER, "/Q", f"/DVersion={version}", str(ROOT / "tools/installer.iss")], check=True)
    print(OUTPUT / "PawDeck-Setup.exe")
