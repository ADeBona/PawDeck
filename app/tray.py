"""Start PawDeck without a console, with an icon near the clock. The installed app starts from here."""
import ctypes
import os
import sys
import threading
import webbrowser
import winreg
from pathlib import Path

if not getattr(sys,"frozen",False):
    sys.path.append(str(Path(__file__).resolve().parents[1]/"tools"))
from ctypes import wintypes as W

NAME = "PawDeck"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
CLICK, CLOSE, CREATED = 0x8001, 0x10, 0x1
LEFT_UP, RIGHT_UP = 0x202, 0x205

user = ctypes.WinDLL("user32", use_last_error=True)
shell = ctypes.WinDLL("shell32")
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
Procedure = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


class WindowClass(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("procedure", Procedure), ("extra", ctypes.c_int * 2), ("instance", W.HANDLE),
                ("icon", W.HANDLE), ("cursor", W.HANDLE), ("background", W.HANDLE), ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]


class IconData(ctypes.Structure):
    _fields_ = [("size", W.DWORD), ("window", W.HWND), ("id", W.UINT), ("flags", W.UINT), ("message", W.UINT),
                ("icon", W.HANDLE), ("tip", W.WCHAR * 128), ("state", W.DWORD), ("mask", W.DWORD), ("info", W.WCHAR * 256),
                ("version", W.UINT), ("title", W.WCHAR * 64), ("info_flags", W.DWORD), ("guid", ctypes.c_byte * 16),
                ("balloon", W.HANDLE)]


def prototype(function, result, *arguments):
    function.restype, function.argtypes = result, arguments
    return function


create_window = prototype(user.CreateWindowExW, W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, *[ctypes.c_int] * 4,
                          W.HWND, W.HANDLE, W.HANDLE, W.LPVOID)
default_procedure = prototype(user.DefWindowProcW, ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
add_item = prototype(user.AppendMenuW, W.BOOL, W.HANDLE, W.UINT, ctypes.c_size_t, W.LPCWSTR)
create_menu = prototype(user.CreatePopupMenu, W.HANDLE)
destroy_menu = prototype(user.DestroyMenu, W.BOOL, W.HANDLE)
show_menu = prototype(user.TrackPopupMenu, W.UINT, W.HANDLE, W.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, W.LPVOID)
to_front = prototype(user.SetForegroundWindow, W.BOOL, W.HWND)
post = prototype(user.PostMessageW, W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
notify = prototype(shell.Shell_NotifyIconW, W.BOOL, W.DWORD, ctypes.POINTER(IconData))
extract = prototype(shell.ExtractIconExW, W.UINT, W.LPCWSTR, ctypes.c_int, W.LPVOID, ctypes.POINTER(W.HANDLE), W.UINT)
create_mutex = prototype(kernel.CreateMutexW, W.HANDLE, W.LPVOID, W.BOOL, W.LPCWSTR)


PAIR_REQUEST = user.RegisterWindowMessageW("PawDeck.RequestPairing")
find_window = prototype(user.FindWindowW, W.HWND, W.LPCWSTR, W.LPCWSTR)


def alert(text):
    user.MessageBoxW(None, text, NAME, 0x30)


def command():
    """Return what Windows has to run at sign-in."""
    return f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{Path(sys.executable).with_name("pythonw.exe")}" "{os.path.abspath(__file__)}"'


def starts_at_sign_in():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            return winreg.QueryValueEx(key, NAME)[0] == command()
    except OSError:
        return False


def toggle_sign_in():
    on = starts_at_sign_in()
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if on:
            winreg.DeleteValue(key, NAME)
        else:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())


class Tray:
    def __init__(self, server):
        self.server = server
        self.procedure = Procedure(self.handle)  # Windows calls it as long as the window exists.
        window = WindowClass(procedure=self.procedure, name=NAME)
        user.RegisterClassW(ctypes.byref(window))
        self.window = create_window(0, NAME, NAME, 0, 0, 0, 0, 0, None, None, None, None)
        self.restarted = user.RegisterWindowMessageW("TaskbarCreated")
        small = W.HANDLE()
        extract(sys.executable, 0, None, ctypes.byref(small), 1)
        self.icon = IconData(size=ctypes.sizeof(IconData), window=self.window, id=1, flags=7, message=CLICK, icon=small, tip=NAME)
        notify(0, ctypes.byref(self.icon))

    def open(self, page):
        webbrowser.open(f"http://127.0.0.1:{self.server.PORT}{self.server.auth.ticket(page)}")

    def items(self):
        """List the menu. A line is a name, what it does and whether it has a check mark."""
        yield "Pair a tablet", lambda: self.open("/connect"), False
        yield "Devices and permissions", lambda: self.open("/devices"), False
        yield "Stop running macro", self.server.custom.cancel, False
        if (self.server.WEB / "buttons.html").is_file():
            yield "Edit your buttons", lambda: self.open("/buttons"), False
        yield "Open the settings folder", lambda: os.startfile(self.server.DATA), False
        yield "Start when I sign in", toggle_sign_in, starts_at_sign_in()
        yield "Quit PawDeck", lambda: post(self.window, CLOSE, 0, 0), False

    def menu(self):
        items, menu, point = list(self.items()), create_menu(), W.POINT()
        for number, (name, _, checked) in enumerate(items, 1):
            add_item(menu, 8 if checked else 0, number, self.server.translate(name))
        user.GetCursorPos(ctypes.byref(point))
        to_front(self.window)  # Without this the menu stays open when you click elsewhere.
        chosen = show_menu(menu, 0x180, point.x, point.y, 0, self.window, None)
        destroy_menu(menu)
        if chosen:
            try:
                items[chosen - 1][1]()
            except OSError as e:
                alert(str(e))

    def handle(self, window, message, first, second):
        if PAIR_REQUEST and message == PAIR_REQUEST:
            # A local message may request a prompt, never issue a pairing ticket itself.
            if not getattr(self, "confirming", False):
                self.confirming = True
                try:
                    question = self.server.translate("Show a new pairing PIN in your browser?")
                    if user.MessageBoxW(None, question, NAME, 0x24 | 0x100 | 0x10000) == 6:
                        self.open("/connect")
                finally:
                    self.confirming = False
            return 0
        if message == CLICK and second in (LEFT_UP, RIGHT_UP):
            self.menu()
            return 0
        if message == CLOSE:
            notify(2, ctypes.byref(self.icon))
            user.PostQuitMessage(0)
            return 0
        if message == self.__dict__.get("restarted"):
            notify(0, ctypes.byref(self.icon))
        return default_procedure(window, message, first, second)

    def run(self):
        message = W.MSG()
        while user.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            user.TranslateMessage(ctypes.byref(message))
            user.DispatchMessageW(ctypes.byref(message))


def main():
    mutex = create_mutex(None, False, NAME)  # The installer looks for it too.
    already = ctypes.get_last_error() == 183
    pairing = "--pair" in sys.argv and PAIR_REQUEST
    if already:
        if pairing:
            window = find_window(NAME, NAME)
            if window and post(window, PAIR_REQUEST, 0, 0):
                return 0
        alert("PawDeck is already running. Use the icon next to the clock.")
        return 0
    try:
        import server
    except SystemExit:
        alert(r"Check config.json and secrets.json in %APPDATA%\PawDeck. One of them is not valid JSON.")
        return 1
    tray = Tray(server)

    def app_icons():
        import icons
        icons.main(server.DATA / "icons")

    def serve():
        threading.Thread(target=lambda: server.guarded(app_icons),daemon=True).start()
        if server.main():
            alert(f"Port {server.PORT} is in use. Close the other program, or change the port in config.json.")
            post(tray.window, CLOSE, 0, 0)

    threading.Thread(target=serve, daemon=True).start()
    if pairing:
        post(tray.window, PAIR_REQUEST, 0, 0)
    elif server.first_start:
        def welcome():
            import time
            for _ in range(30):
                time.sleep(.25)
                if server.lan_servers:
                    break
            alert("PawDeck is running. Click the icon next to the Windows clock and choose Pair a tablet.")
        threading.Thread(target=welcome,daemon=True).start()
    tray.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
