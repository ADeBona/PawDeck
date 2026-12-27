"""Stato ETS2, telemetria luci e comandi limitati alla finestra di gioco."""
import ctypes
import os
import queue
import threading
import time
from concurrent.futures import Future

import psutil

user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p
_ID = r'\euro truck simulator 2\bin\win_x64\eurotrucks2.exe'
_launch = -10

# Il processo resta attivo anche con Alt+Tab. Solo la finestra in primo piano
# è autorizzata a ricevere input e a fornire il riquadro del GPS.
_game = None
_next_search = 0.0
_game_lock = threading.Lock()
_kernel = ctypes.WinDLL("kernel32", use_last_error=True)
_ptr = ctypes.c_void_p
_kernel.OpenFileMappingW.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_wchar_p]
_kernel.OpenFileMappingW.restype = _ptr
_kernel.MapViewOfFile.argtypes = [_ptr, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_size_t]
_kernel.MapViewOfFile.restype = _ptr
_kernel.UnmapViewOfFile.argtypes = [_ptr]
_kernel.CloseHandle.argtypes = [_ptr]

def running():
    global _game, _next_search
    with _game_lock:
        if _game is not None:
            if _game.is_running():
                return _game.pid
            _game = None
            _next_search = 0.0
        now = time.monotonic()
        if now < _next_search:
            return 0
        _next_search = now + .8
        for proc in psutil.process_iter(['name']):
            if (proc.info['name'] or '').lower() != 'eurotrucks2.exe':
                continue
            try:
                if proc.exe().lower().endswith(_ID):
                    _game = proc
                    return proc.pid
            except psutil.Error:
                continue
        return 0

def lights(pid):
    """Sola lettura. Non creare la memoria se il plugin non è disponibile."""
    if not pid:
        return 0
    read = 4 # FILE_MAP_READ
    handle = _kernel.OpenFileMappingW(read, False, f'Local\\TimoDeck.Lights.v1.{pid:08x}')
    if not handle:
        return 0
    try:
        addr = _kernel.MapViewOfFile(handle, read, 0, 0, 4)
        if not addr:
            return 0
        try:
            return ctypes.c_uint32.from_address(addr).value & 0xffff
        finally:
            _kernel.UnmapViewOfFile(addr)
    finally:
        _kernel.CloseHandle(handle)

def status():
    pid = running()
    return dict(running=bool(pid), focus=bool(pid and foreground()), lights=lights(pid))



def foreground():
    hwnd = user.GetForegroundWindow()
    if not hwnd or user.IsIconic(ctypes.c_void_p(hwnd)):
        return None
    pid = ctypes.c_ulong()
    user.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    try:
        if psutil.Process(pid.value).exe().lower().endswith(_ID):
            return hwnd
    except psutil.Error:
        pass
    return None

# Scancode DirectInput del profilo ETS2. Il client può scegliere solo questi comandi.
KEYS = dict(engine=0x12, light=0x26, wipers=0x19, flasher4way=0x21,
            parkingbrake=0x39,
            cruiectrl=0x2e, cruiectrlinc=0x4e, cruiectrldec=0x4a, cruiectrlres=0x35 | 0x100,
            attach=0x14, activate=0x1c, diflock=0x2f, liftaxle=0x16, motorbrake=0x30,
            hblight=0x25, lighthorn=0x24, beacon=0x18, horn=0x23, airhorn=0x31,
            retarderup=0x27, retarderdown=0x28, display=0x17, radio=0x13,
            radioprev=0x149, radionext=0x151, navmap=0x32, showhud=0x3d,
            showmirrors=0x3c, advzoomout=0x3f, advoptions=0x40, services=0x41,
            adjuster=0x3e, camcycle=0x0a, menu=0x01, pause=0x45, advmouse=0x3b,
            gar_man=0x22, photo_mode=0x0d,
            screenshot=0x44, **{'cam'+str(i):i+1 for i in range(1,9)})
_keylock = threading.Lock()

def command(name):
    global _launch
    from backend_windows import Input, KeyboardEvent
    if name == 'start':
        if time.monotonic() - _launch < 10:
            return 'Avvio già richiesto'
        if any(p.info['name'] and p.info['name'].lower()=='eurotrucks2.exe' for p in psutil.process_iter(['name'])):
            return 'Porta ETS2 in primo piano sul PC'
        os.startfile('steam://rungameid/227300')
        _launch = time.monotonic()
        return 'Avvio di ETS2 su Steam'
    key = KEYS[name]
    if not _keylock.acquire(timeout=.18):
        raise RuntimeError('Riprova tra un istante')
    try:
        scan = key & 255
        flags = 8 | (key >> 8)
        vk = user.MapVirtualKeyW(scan | (0xe000 if key>255 else 0), 3)
        if name=='pause':
            vk=0x13 # VK_PAUSE ha un codice di scansione composto
        if any(user.GetAsyncKeyState(v)&0x8000 for v in (0x10,0x11,0x12,0x5b,0x5c,vk)):
            raise RuntimeError('Rilascia il tasto o il modificatore e riprova')
        def press(up):
            inp = Input()
            inp.kind = 1
            if name=='pause':
                inp.data.key = KeyboardEvent(vk, 0, 2 if up else 0, 0, 0)
            else:
                inp.data.key = KeyboardEvent(0, scan, flags | (2 if up else 0), 0, 0)
            if user.SendInput(1,ctypes.byref(inp),ctypes.sizeof(inp))!=1:
                raise RuntimeError('Windows non ha accettato il tasto')
        if not foreground():
            raise RuntimeError('Porta ETS2 in primo piano sul PC')
        press(False)
        try:
            time.sleep(.48 if name in ('horn','airhorn','lighthorn') else .12)
        finally:
            press(True)
    finally:
        _keylock.release()

class Capture:
    def __init__(self,hwnd):
        from winrt.windows.graphics.capture.interop import create_for_window
        from winrt.windows.graphics.directx.direct3d11.interop import create_direct3d11_device
        from winrt.windows.graphics.capture import Direct3D11CaptureFramePool
        from winrt.windows.graphics.directx import DirectXPixelFormat
        self.bitmap=None
        self.hwnd=hwnd
        self.item=create_for_window(hwnd)
        self.device=create_direct3d11_device()
        self.size=self.item.size
        self.pool=Direct3D11CaptureFramePool.create_free_threaded(
            self.device,DirectXPixelFormat.B8_G8_R8_A8_UINT_NORMALIZED,1,self.size)
        self.session=self.pool.create_capture_session(self.item)
        self.session.is_cursor_capture_enabled=False
        self.session.start_capture()

    def close(self):
        if self.bitmap: self.bitmap.close()
        self.bitmap=None
        self.session.close()
        self.pool.close()
        self.device.close()

    def jpeg(self,region):
        from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapBounds, BitmapEncoder
        from winrt.windows.storage.streams import InMemoryRandomAccessStream, Buffer, InputStreamOptions
        until=time.monotonic()+(.045 if self.bitmap else 1.25)
        frame=self.pool.try_get_next_frame()
        while not frame and time.monotonic()<until:
            time.sleep(.012)
            frame=self.pool.try_get_next_frame()
        w,h=self.size.width,self.size.height
        if frame:
            try:
                if (w,h)!=(frame.content_size.width,frame.content_size.height) or min(w,h)<100:
                    raise RuntimeError('Aggiornamento risoluzione…')
                if self.bitmap: self.bitmap.close()
                self.bitmap=SoftwareBitmap.create_copy_from_surface_async(frame.surface).get()
            finally:
                frame.close()
        if not self.bitmap:
            raise RuntimeError('GPS non disponibile. Prova la modalità finestra senza bordi.')
        stream=InMemoryRandomAccessStream()
        try:
            encoder=BitmapEncoder.create_async(BitmapEncoder.jpeg_encoder_id,stream).get()
            encoder.set_software_bitmap(self.bitmap)
            if region:
                x,y,rw,rh=region
                encoder.bitmap_transform.bounds=BitmapBounds(int(x*w),int(y*h),int(rw*w),int(rh*h))
            elif w>960:
                encoder.bitmap_transform.scaled_width=960
                encoder.bitmap_transform.scaled_height=round(h*960/w)
            encoder.flush_async().get()
            stream.seek(0)
            return bytes(stream.read_async(Buffer(stream.size),stream.size,InputStreamOptions.READ_AHEAD).get())
        finally:
            stream.close()

_jobs=queue.Queue(1)
_lock=threading.Lock()
_worker=None

def _serve():
    ctypes.windll.ole32.CoInitializeEx(None,0)
    cap=None
    while True:
        try:
            hwnd,region,future=_jobs.get(timeout=1.2)
        except queue.Empty:
            if cap:
                cap.close()
                cap=None
            continue
        try:
            if foreground()!=hwnd:
                raise RuntimeError('ETS2 non in primo piano')
            if cap and cap.hwnd!=hwnd:
                cap.close()
                cap=None
            if cap is None:
                cap=Capture(hwnd)
            data=cap.jpeg(region)
            if foreground()!=hwnd:
                raise RuntimeError('ETS2 non in primo piano')
            future.set_result(data)
        except Exception as exc:
            future.set_exception(exc)
            if cap:
                cap.close()
                cap=None
        finally:
            data=future=None

def gps(args):
    global _worker
    region=args.get('region')
    if args.get('preview') is True:
        region=None
    else:
        if not isinstance(region,list) or len(region)!=4 or not all(type(v) in (float,int) and 0<=v<=1 for v in region):
            raise ValueError()
        x,y,w,h=region
        if w<.04 or h<.04 or x+w>1 or y+h>1 or w*h>.5:
            raise ValueError()
    hwnd=foreground()
    if not hwnd:
        raise RuntimeError('Porta ETS2 in primo piano')
    with _lock:
        if not _worker or not _worker.is_alive():
            _worker=threading.Thread(target=_serve,name='GPS',daemon=True)
            _worker.start()
        future=Future()
        _jobs.put_nowait((hwnd,region,future))
    return future.result(timeout=3)
