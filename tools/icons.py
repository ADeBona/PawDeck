"""Generate the launcher icons from the local Windows installation."""
import base64
import ctypes as c
import os
from pathlib import Path
import sys

app = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(app))
import windows_icons as ni

def store_assets(family,asset):
    kernel=c.windll.kernel32
    n,size=c.c_uint(),c.c_uint()
    query=kernel.GetPackagesByPackageFamily
    query(family,c.byref(n),None,c.byref(size),None)
    if not n.value:return
    names=(c.c_wchar_p*n.value)()
    buf=c.create_unicode_buffer(size.value)
    if query(family,c.byref(n),names,c.byref(size),buf):return
    for name in names:
        length=c.c_uint(1024)
        location=c.create_unicode_buffer(length.value)
        if kernel.GetPackagePathByFullName(name,c.byref(length),location)==0:
            yield Path(location.value)/'Assets'/asset

def extract(path):
    if not path.is_file():return
    if path.suffix.lower()=='.png':return path.read_bytes()
    handle=ni.PTR()
    ident=ni.UINT()
    if ni.extract(str(path),0,128,128,c.byref(handle),c.byref(ident),1,0)!=1 or not handle:return
    try:
        with ni.Surface(128,128) as surface:
            if ni.draw(surface.dc,0,0,handle,128,128,0,None,3):
                result=surface.png(0,128,True)
                if result:return base64.b64decode(result.split(',')[1])
    finally:
        ni.destroy_icon(handle)

def main(folder=app/'icons'):
    folder.mkdir(exist_ok=True)
    local=Path(os.environ['LOCALAPPDATA'])
    roaming=Path(os.environ['APPDATA'])
    program=Path(os.environ['ProgramFiles'])
    x86=Path(os.environ.get('ProgramFiles(x86)',str(program)))
    windows=Path(os.environ['WINDIR'])
    apps={
        'Spotify':[*store_assets('SpotifyAB.SpotifyMusic_zpdnekdrzrea0','Square44x44Logo.targetsize-96_altform-unplated.png'),roaming/'Spotify/Spotify.exe'],
        'Telegram':[*store_assets('TelegramMessengerLLP.TelegramDesktop_t4vj0pshhgkwm','logo44/logo44.targetsize-96_altform-unplated.png'),roaming/'Telegram Desktop/Telegram.exe'],
        'Discord':[local/'Discord/app.ico',*sorted((local/'Discord').glob('app-*/Discord.exe'),reverse=True)],
        'Settings':[windows/'ImmersiveControlPanel/Images/logo.targetsize-96_altform-unplated.png',windows/'ImmersiveControlPanel/SystemSettings.exe'],
        'Brave':[p/'BraveSoftware/Brave-Browser/Application/brave.exe' for p in (program,local)],
        'Steam':[x86/'Steam/steam.exe'],
        'EpicGames':[local/'Epic Games/Launcher/EpicGamesLauncher.exe',x86/'Epic Games/Launcher/Portal/Binaries/Win64/EpicGamesLauncher.exe'],
        'Files':[windows/'explorer.exe']
    }
    import launchers
    for name in ("Browser","Brave","Steam","Spotify","Telegram","Discord","Epic Games"):
        path=launchers.locate(name)
        if path and path.lower().endswith(".exe"):
            apps.setdefault(name.replace(" ",""),[]).insert(0,Path(path))
    for name,paths in apps.items():
        dest=folder/(name+'.png')
        for path in paths:
            try:icon=extract(path)
            except OSError:continue
            if icon:
                dest.write_bytes(icon)
                break
        else:
            print('App icon unavailable:',name)

if __name__=='__main__':main()
