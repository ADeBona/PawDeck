"""Icone fornite da Windows e miniature visibili nella barra della libreria di Spotify."""
import base64
import ctypes as c
from ctypes import wintypes as w
import struct
import zlib
import os
from functools import lru_cache

U=c.windll.user32
G=c.windll.gdi32
PTR=c.c_void_p
INT=c.c_int
UINT=c.c_uint

def bind(lib,name,result,*args):
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=result
    return f

create_dc=bind(G,'CreateCompatibleDC',PTR,PTR)
create_dib=bind(G,'CreateDIBSection',PTR,PTR,PTR,UINT,PTR,PTR,UINT)
select=bind(G,'SelectObject',PTR,PTR,PTR)
delete_obj=bind(G,'DeleteObject',INT,PTR)
delete_dc=bind(G,'DeleteDC',INT,PTR)
clip=bind(G,'IntersectClipRect',INT,PTR,INT,INT,INT,INT)
print_win=bind(U,'PrintWindow',INT,PTR,PTR,UINT)
get_rect=bind(U,'GetWindowRect',INT,PTR,PTR)
dpi=bind(U,'SetThreadDpiAwarenessContext',PTR,PTR)
extract=bind(U,'PrivateExtractIconsW',UINT,c.c_wchar_p,INT,INT,INT,PTR,PTR,UINT,UINT)
draw=bind(U,'DrawIconEx',INT,PTR,INT,INT,PTR,INT,INT,UINT,PTR,UINT)
destroy_icon=bind(U,'DestroyIcon',INT,PTR)

class Surface:
    def __init__(self,width,height):
        self.width=width
        self.height=height
    def __enter__(self):
        header=struct.pack('<IiiHHIIiiII',40,self.width,-self.height,1,32,0,0,0,0,0,0)
        self.dc=create_dc(None)
        self.pixels=PTR()
        self.bitmap=create_dib(self.dc,header,0,c.byref(self.pixels),None,0)
        if not self.bitmap:
            delete_dc(self.dc)
            raise OSError('DIB')
        self.original=select(self.dc,self.bitmap)
        return self
    def __exit__(self,*args):
        select(self.dc,self.original)
        delete_obj(self.bitmap)
        delete_dc(self.dc)
    def png(self,top,size,alpha=False,x=0):
        if top<0 or top+size>self.height or x<0 or x+size>self.width: return None
        G.GdiFlush()
        data=b''.join(c.string_at(self.pixels.value+4*((top+j)*self.width+x),size*4) for j in range(size))
        channels=4 if alpha else 3
        buf=bytearray(size*size*channels)
        buf[0::channels]=data[2::4]
        buf[1::channels]=data[1::4]
        buf[2::channels]=data[0::4]
        if alpha: buf[3::4]=data[3::4]
        if max(buf)==0 or (alpha and max(buf[3::4])==0): return None
        def chunk(name,payload):
            body=name+payload
            return struct.pack('>I',len(payload))+body+struct.pack('>I',zlib.crc32(body))
        stride=size*channels
        raw=b''.join(b'\0'+buf[i:i+stride] for i in range(0,len(buf),stride))
        png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,6 if alpha else 2,0,0,0))
            +chunk(b'IDAT',zlib.compress(raw,2))+chunk(b'IEND',b''))
        return 'data:image/png;base64,'+base64.b64encode(png).decode('ascii')

@lru_cache(maxsize=32)
def program_icon(path):
    if not path or path.startswith('\\\\') or not path.lower().endswith('.exe') or not os.path.isfile(path): return None
    h=PTR()
    ident=UINT()
    if extract(path,0,48,48,c.byref(h),c.byref(ident),1,0)!=1 or not h: return None
    try:
        with Surface(48,48) as dib:
            if draw(dib.dc,0,0,h,48,48,0,None,3):
                return dib.png(0,48,True)
    finally:
        destroy_icon(h)

def library_icons(hwnd,area,boxes):
    """Solo i quadrati delle copertine nella finestra Spotify, mai il desktop."""
    ctx=dpi(-4)
    try:
        rect=w.RECT()
        if not get_rect(hwnd,c.byref(rect)) or U.IsIconic(hwnd): return {}
        visible=[(i,r) for i,r in enumerate(boxes) if
                 area.left<=r.left<r.right<=area.right and area.top<=r.top<r.bottom<=area.bottom
                 and 24<=r.right-r.left<=160 and r.right-r.left==r.bottom-r.top]
        if not visible: return {}
        left=visible[0][1].left
        size=visible[0][1].right-left
        top=area.top
        if not (rect.left<=left<left+size<=rect.right and rect.top<=top<area.bottom<=rect.bottom
                and area.bottom-top<=4320):return {}
        x=left-rect.left
        if x>600 or area.bottom-rect.top>5200: return {}
        with Surface(x+size,area.bottom-rect.top) as dib:
            clip(dib.dc,x,top-rect.top,x+size,area.bottom-rect.top)
            if not print_win(hwnd,dib.dc,2):return {}
            return {i:dib.png(r.top-rect.top,size,x=x) for i,r in visible if r.left==left and r.right-left==size}
    finally:
        if ctx: dpi(ctx)
