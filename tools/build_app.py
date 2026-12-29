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
            raise SystemExit(f"Missing {name}. Run tools/build_integrations.ps1 first.")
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
    shutil.copy(ROOT / "LICENSE", APP / "licenses/PawDeck.txt")


def check(program):
    """Check the windowless executable with a temporary local profile."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        data = Path(folder) / "PawDeck"
        data.mkdir()
        (data / "config.json").write_text('{"port": 8799}')
        process = subprocess.Popen([program], env={**os.environ, "APPDATA": folder})
        try:
            for attempt in range(60):
                time.sleep(.5)
                try:
                    page = urllib.request.urlopen("http://127.0.0.1:8799/local", timeout=5).read().decode()
                    break
                except OSError:
                    if process.poll() is not None or attempt == 59:
                        raise SystemExit("The app did not start.")
            assert "PawDeck" in page
            for endpoint in ("/connect", "/buttons", "/api/devices", "/api/state"):
                try:
                    urllib.request.urlopen("http://127.0.0.1:8799"+endpoint, timeout=4)
                except urllib.error.HTTPError as error:
                    assert error.code in (401,403),error.code
                else:
                    raise AssertionError("Unexpected access to "+endpoint)
            assert json.loads((data / "secrets.json").read_bytes()) == {"devices":{}}
            assert process.poll() is None
        finally:
            process.kill()
            process.wait()


if __name__ == "__main__":
    build()
    check(APP / "PawDeck.exe")
    version = (sys.argv[1:] or ["0.0"])[0].removeprefix("v")
    subprocess.run([COMPILER, "/Q", f"/DVersion={version}", str(ROOT / "tools/installer.iss")], check=True)
    print(OUTPUT / "PawDeck-Setup.exe")
