"""Minecraft Java tracking and allowlisted Litematica shortcuts."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import zipfile

import psutil

# Data folders of an installed Prism Launcher and of a portable copy kept in Documents.
PRISM_DATA = (Path(os.environ['APPDATA']) / 'PrismLauncher', Path.home() / 'Documents' / 'PrismLauncher')
PRISM_PROGRAM = (Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'PrismLauncher' / 'prismlauncher.exe',
                 *(data / 'prismlauncher.exe' for data in PRISM_DATA),
                 *(Path(os.environ[menu]) / 'Microsoft/Windows/Start Menu/Programs/Prism Launcher.lnk'
                   for menu in ('APPDATA','PROGRAMDATA')))
U = C.windll.user32
U.GetForegroundWindow.restype = C.c_void_p
_lock = threading.Lock()
_input = threading.Lock()


KEYS = {
    'easyPlaceToggle': ('','M,E'), 'pickBlockToggle': ('M,MOUSE_MIDDLE','M,B'),
    'layerModePrevious': ('M,PAGE_DOWN',''), 'layerModeNext': ('M,PAGE_UP',''),
    'layerPrevious': ('PAGE_DOWN',''), 'layerNext': ('PAGE_UP',''), 'layerSetHere': ('','M,H'),
    'openGuiMainMenu': ('M',''), 'openGuiLoadedSchematics': ('','M,K'),
    'openGuiSchematicPlacements': ('M,P',''), 'openGuiPlacementSettings': ('KP_MINUS',''),
    'openGuiMaterialList': ('M,L',''), 'openGuiSchematicVerifier': ('M,V',''),
    'openGuiSelectionManager': ('M,S',''), 'openGuiAreaSettings': ('KP_MULTIPLY',''),
    'openGuiSettings': ('M,C',''),
    'toggleAllRendering': ('M,R',''), 'toggleSchematicRendering': ('M,G',''),
    'toggleOverlayRendering': ('','M,O'), 'toggleTranslucentRendering': ('','M,U'),
    'togglePlacementBoxesRendering': ('','M,J'), 'toggleAreaSelectionBoxesRendering': ('','M,N'),
    'toolEnabledToggle': ('M,T',''), 'togglePlacementRestriction': ('','M,Y'),
    'toggleInfoOverlayRendering': ('','M,I'),
}
CODES = {key: i+n for i,letters in [(2,'1234567890'),(16,'QWERTYUIOP'),(30,'ASDFGHJKL'),(44,'ZXCVBNM')]
         for n,key in enumerate(letters)}
CODES.update(PAGE_UP=0x149,PAGE_DOWN=0x151,UP=0x148,DOWN=0x150,LEFT=0x14b,RIGHT=0x14d,
             KP_MINUS=0x4a,KP_MULTIPLY=0x37,KP_ADD=0x4e,KP_SUBTRACT=0x4a,KP_PLUS=0x4e,
             KP_DIVIDE=0x135,LEFT_SHIFT=42,RIGHT_SHIFT=54,LEFT_CONTROL=29,RIGHT_CONTROL=0x11d,
             COMMA=51,PERIOD=52,MINUS=12,EQUAL=13,LEFT_BRACKET=26,RIGHT_BRACKET=27,
             HOME=0x147,END=0x14f,INSERT=0x152,APOSTROPHE=40,SEMICOLON=39,GRAVE_ACCENT=41)
CODES.update({'KP_'+str(i):scan for i,scan in enumerate((82,79,80,81,75,76,77,71,72,73))})
CODES.update({'F'+str(i):58+i for i in range(1,11)})
CODES.update(F11=87,F12=88)
VKEY = {'MOUSE_MIDDLE':4}
_MIDDLE = 'MOUSE_MIDDLE'

def _keys(obj):
    s=obj.get('keys','') if isinstance(obj,dict) else obj
    if not isinstance(s,str): return ''
    s=s.upper().replace(' ','')
    return '' if s=='NONE' else s

def _combo(text):
    parts=text.split(',')
    if text in ('M,MOUSE_MIDDLE','MOUSE_MIDDLE'): return parts
    if len(parts)>3 or len(set(parts))!=len(parts) or not all(p in CODES for p in parts):
        return []
    if any('CONTROL' in p for p in parts) and len(parts)>1 and parts[-1] in ('F4','ESCAPE','F10','F11'):
        return []
    if parts[-1].endswith(('_CONTROL','_SHIFT')):return []
    return parts

GAME_FOLDERS = Path(__file__).with_name('minecraft-folders.json')
DEFAULT_GAME = Path(os.environ['APPDATA']) / '.minecraft'

def _usable(folder):
    """Only real, local game folders may be configured by the host."""
    if not folder.is_absolute() or str(folder).startswith('\\\\'):
        return False
    if not folder.is_dir() or folder.is_symlink() or folder.is_junction():
        return False
    return any((folder/item).exists() for item in ('mods','config','options.txt','versions','saves'))

def _extra_folders():
    if not GAME_FOLDERS.exists():
        return []
    try:
        paths = json.loads(GAME_FOLDERS.read_text('utf-8-sig'))['folders']
        if not isinstance(paths,list) or not all(isinstance(s,str) and s.strip() for s in paths):
            raise ValueError()
        return [Path(os.path.expandvars(s)).expanduser() for s in paths]
    except (OSError,ValueError,TypeError,KeyError):
        return []

def _prism_roots():
    """Instance folders of each Prism data folder, including the one chosen in its settings."""
    roots=[]
    for data in PRISM_DATA:
        place='instances'
        try:
            for line in (data/'prismlauncher.cfg').read_text('utf8',errors='ignore').splitlines():
                if line.startswith('InstanceDir='):place=line.partition('=')[2].strip().strip('"') or place
        except OSError:pass
        root=data/place # An absolute path replaces the data folder.
        if not str(root).startswith('\\\\') and root.is_dir():roots.append(root.resolve())
    return list(dict.fromkeys(roots))

def _prism_program():
    return next((path for path in PRISM_PROGRAM if path.is_file()),None)

def _folders():
    """Prism, the standard Java game folder and directories chosen on the PC."""
    folders=[]
    for root in _prism_roots():
        for parent in root.iterdir():
            if not parent.is_dir() or parent.is_symlink() or parent.is_junction():continue
            if not (parent/'instance.cfg').is_file():continue
            for name in ('minecraft','.minecraft'):
                folder=parent/name
                if folder.is_dir() and folder.resolve().parent==parent.resolve() and not folder.is_symlink():
                    folders.append(folder.resolve())
                    break
    for folder in [DEFAULT_GAME,*_extra_folders()]:
        if _usable(folder):folders.append(folder.resolve())
    return sorted(set(folders),key=lambda path:str(path).casefold())

def _label(folder):
    if folder==DEFAULT_GAME.resolve():return 'Minecraft Java (default)'
    return folder.parent.name if folder.name in ('minecraft','.minecraft') else folder.name

def _folder_id(folder):
    # The browser can select an existing folder but cannot send an arbitrary path.
    return hashlib.sha256(os.fsencode(str(folder).casefold())).hexdigest()[:20]

def _instance_dir(folder):
    folder=folder.resolve()
    if folder.name in ('minecraft','.minecraft') and folder.parent.parent in _prism_roots():
        if (folder.parent/'instance.cfg').is_file() and not folder.parent.is_junction():return folder
    if folder==DEFAULT_GAME.resolve() and _usable(folder):return folder
    if any(_usable(candidate) and folder==candidate.resolve() for candidate in _extra_folders()):
        return folder
    return None


def _mods(folder):
    mods=folder/'mods'
    found=set()
    if not mods.is_dir():return found
    for p in mods.glob('*.jar'):
        if not any(x in p.name.lower() for x in ('litematica','malilib','pawdeck','timodeck')): continue
        try:
            with zipfile.ZipFile(p) as z:
                if z.getinfo('fabric.mod.json').file_size<262144:
                    found.add(json.loads(z.read('fabric.mod.json')).get('id'))
        except (KeyError,ValueError,OSError,zipfile.BadZipFile,TypeError,AttributeError):continue
    return found

def _config(folder):
    cfg=folder/'config'/'litematica.json'
    if cfg.resolve()!=cfg or cfg.is_symlink():
        raise RuntimeError('Unexpected configuration path.')
    if cfg.is_file() and cfg.stat().st_size>2000000:
        raise RuntimeError('Configuration file too large.')
    data=cfg.read_bytes() if cfg.exists() else None
    obj=json.loads(data.decode('utf-8-sig')) if data is not None else {}
    if not isinstance(obj,dict) or not isinstance(obj.get('Hotkeys',{}),dict):
        raise ValueError()
    return cfg,data,obj

def _bindings(obj):
    hk=obj.get('Hotkeys',{})
    return {key:_keys(hk.get(key,pair[0])) for key,pair in KEYS.items()}

def _use(folder):
    options=folder/'options.txt'
    if options.is_file():
        for line in options.read_text('utf8',errors='ignore').splitlines():
            if line.startswith('key_key.use:') and line.strip()!='key_key.use:key.mouse.right':
                return ''
    return 'MOUSE_RIGHT'

def _missing(obj,folder):
    hk=obj.get('Hotkeys',{})
    current=_bindings(obj)
    used={_keys(k) for k in hk.values()} | set(current.values()) | {'M,A','M,C','M,S','M,T'}
    result={}
    for key,(default,proposal) in KEYS.items():
        if current[key]:continue
        for new in (proposal,default):
            if new and new not in used:
                result[key]=new
                used.add(new)
                break
    if not _keys(hk.get('pickBlockLast')) and _use(folder):
        result['pickBlockLast']='MOUSE_RIGHT'
    return result

def _instance(proc):
    try:
        if proc.name().lower() not in ('java.exe','javaw.exe','java','javaw'):return None
        return _instance_dir(Path(proc.cwd()))
    except (OSError,psutil.Error):return None

def _active():
    hwnd=U.GetForegroundWindow()
    if not hwnd or U.IsIconic(C.c_void_p(hwnd)):return None
    name=C.create_unicode_buffer(128)
    U.GetClassNameW(C.c_void_p(hwnd),name,len(name))
    if not name.value.startswith('GLFW'):return None
    pid=C.c_ulong()
    U.GetWindowThreadProcessId(C.c_void_p(hwnd),C.byref(pid))
    try:folder=_instance(psutil.Process(pid.value))
    except psutil.Error:return None
    return (hwnd,folder) if folder else None

def _busy(folder):
    folder=folder.resolve()
    for proc in psutil.process_iter(['name']):
        if (proc.info['name'] or '').lower() in ('javaw.exe','java.exe','java','javaw'):
            try:
                if Path(proc.cwd()).resolve()==folder:return True
            except psutil.NoSuchProcess:continue
            except (OSError,psutil.AccessDenied):
                # An unrelated Java service may belong to a different Windows account.
                # A known process in the requested instance is still checked below.
                try:
                    args=proc.cmdline()
                    if '--gameDir' in args and Path(args[args.index('--gameDir')+1]).resolve()==folder:
                        return True
                except (psutil.Error,OSError,IndexError,ValueError):
                    continue
    return False

def _save(cfg,original,obj):
    data=(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    cfg.parent.mkdir(exist_ok=True)
    if original is not None:
        bak=cfg.with_name('litematica.pawdeck-'+str(time.time_ns())+'.bak')
        with bak.open('xb') as f:f.write(original)
    with tempfile.NamedTemporaryFile(dir=cfg.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(data)
    try:
        if (cfg.read_bytes() if cfg.exists() else None)!=original:
            raise RuntimeError('Settings changed. Reopen this screen.')
        os.replace(tmp,cfg)
    finally:
        if tmp.exists():tmp.unlink()

def setup(body):
    with _lock:
        rows=[]
        for folder in _folders():
            mods=_mods(folder)
            ready={'litematica','malilib'}<=mods
            row={'name':_label(folder),'id':_folder_id(folder),'missing':[m for m in ['litematica','malilib'] if m not in mods]}
            rows.append(row)
            if not ready:continue
            try:
                cfg,original,obj=_config(folder)
                changes=_missing(obj,folder)
            except (ValueError,RuntimeError,OSError):
                row['error']='Check litematica.json'
                continue
            row.update(changes=changes,busy=_busy(folder),bridge=bool({'pawdeck','timodeck'} & mods),
                       canBridge=BRIDGE.is_file() and not {'pawdeck','timodeck'} & mods)
            if body.get('apply')!=row['id']:continue
            if row['busy']:raise RuntimeError('Close this Minecraft instance before configuring controls.')
            if body.get('installBridge') is True:
                if not row['canBridge']:raise ValueError()
                _install_bridge(folder)
                return {'ok':True,'bridge':True}
            if not changes or changes!=body.get('preview'):
                raise RuntimeError('Keybindings changed. Reopen setup.')
            hk=obj.setdefault('Hotkeys',{})
            for key,combo in changes.items():
                entry=hk.get(key)
                if isinstance(entry,dict):entry['keys']=combo
                else:hk[key]={'keys':combo}
            _save(cfg,original,obj)
            return {'ok':True,'count':len(changes)}
        if 'apply' in body:raise ValueError()
        # Distinguish identically named profiles without returning local paths.
        labels = [r['name'] for r in rows]
        for row in rows:
            if labels.count(row['name'])>1:
                row['name']+=' ('+row['id'][:6]+')'
        return {'instances':rows}

_running_lock = threading.Lock()
_last_check = 0.0
_games = []
BRIDGE = Path(__file__).resolve().parents[1]/'integrations'/'minecraft'/'pawdeck.jar'

def games():
    """Track Java processes that run from registered game directories."""
    global _games, _last_check
    now=time.monotonic()
    with _running_lock:
        if now-_last_check>.72:
            found=[]
            for p in psutil.process_iter(['name']):
                if (p.info['name'] or '').lower() not in ('java.exe','javaw.exe','java','javaw'):continue
                folder=_instance(p)
                if folder: found.append((p,folder))
            _last_check=now
            _games=found
        return _games[:]

def _indicators(proc,folder):
    state=folder/'config'/('pawdeck-'+str(proc.pid)+'.json')
    if not state.is_file():state=folder/'config'/('timodeck-'+str(proc.pid)+'.json')
    try:
        info=state.stat()
        if info.st_size>128 or info.st_mtime+1<proc.create_time():return None
        values=json.loads(state.read_bytes())
        if all(type(values[k]) is bool for k in ('easy','pick')):
            return {'easy':values['easy'],'pick':values['pick']}
    except (OSError,ValueError,TypeError,KeyError,psutil.Error):
        pass
    return None

def _install_bridge(folder):
    directory=folder/'mods'
    jar=directory/'pawdeck.jar'
    if directory.resolve()!=directory or not BRIDGE.is_file() or jar.is_symlink():
        raise RuntimeError('Check the mods folder and pawdeck.jar.')
    if jar.exists():raise RuntimeError('pawdeck.jar already exists.')
    content=BRIDGE.read_bytes()
    with jar.open('xb') as f:f.write(content)

def status():
    target=_active()
    found=games()
    result={'running':bool(found or target),'focus':bool(target),
            'prism':bool(_prism_program()),'ready':False}
    if not result['running']:return result
    folder=target[1] if target else found[0][1]
    result['name']=_label(folder)
    for p,path in found:
        if folder==path:
            result['indicators']=_indicators(p,folder)
            break
    if not target:return result
    mods=_mods(folder)
    if not {'litematica','malilib'}<=mods:return result
    try:
        _,_,obj=_config(folder)
        binds=_bindings(obj)
        result.update(ready=True,bridge=bool({'pawdeck','timodeck'} & mods),keys={n:k for n,k in binds.items() if _combo(k)},
                      auto=bool(_keys(obj.get('Hotkeys',{}).get('pickBlockLast'))=='MOUSE_RIGHT' and _use(folder)))
    except (ValueError,OSError,RuntimeError):result['error']='Check the Litematica settings'
    return result


def _send(hwnd,keys):
    from windows_controls import Input, KeyboardEvent
    class Mouse(C.Structure):
        _fields_=[('dx',C.c_long),('dy',C.c_long),('data',C.c_ulong),('flags',C.c_ulong),
                  ('time',C.c_ulong),('info',C.c_size_t)]
    def emit(k,up):
        inp=Input()
        if k==_MIDDLE:
            mouse=Mouse(0,0,0,0x40 if up else 0x20,0,0)
            C.memmove(C.byref(inp.data),C.byref(mouse),C.sizeof(mouse))
        else:
            sc=CODES[k]
            inp.kind=1
            inp.data.key=KeyboardEvent(0,sc&255,8|(sc>>8)|(2 if up else 0),0,0)
        if U.SendInput(1,C.byref(inp),C.sizeof(inp))!=1:
            raise RuntimeError('Windows rejected the key.')
    vks=[0x10,0x11,0x12,0x5b,0x5c]
    for k in keys:
        if k==_MIDDLE:vks.append(4)
        else:
            sc=CODES[k]
            vks.append(U.MapVirtualKeyW((sc&255)|(0xe000 if sc>255 else 0),3))
    if any(U.GetAsyncKeyState(v)&0x8000 for v in vks):
        raise RuntimeError('Release held keys and try again.')
    held=[]
    try:
        for k in keys:
            if hwnd!=U.GetForegroundWindow():raise RuntimeError('Minecraft lost focus.')
            emit(k,False)
            held.append(k)
        time.sleep(.075)
    finally:
        failed=False
        for k in reversed(held):
            try:emit(k,True)
            except RuntimeError:failed=True
        if failed:raise RuntimeError('Check your keyboard on the PC.')

def command(name):
    if name=='prism':
        launcher=_prism_program()
        if not launcher:raise RuntimeError('Prism Launcher not found.')
        os.startfile(str(launcher),cwd=str(launcher.parent))
        return 'Opening Prism Launcher'
    if name not in KEYS:raise KeyError(name)
    if not _input.acquire(timeout=.18):raise RuntimeError('Try again shortly.')
    try:
        target=_active()
        if not target:raise RuntimeError('Bring Minecraft to the front.')
        hwnd,folder=target
        if not {'litematica','malilib'}<=_mods(folder):raise RuntimeError('Litematica and MaLiLib are required.')
        _,_,obj=_config(folder)
        keys=_combo(_bindings(obj)[name])
        if not keys:raise RuntimeError('Assign this key in Litematica.')
        _send(hwnd,keys)
    finally:
        _input.release()
