import sys,os,time,threading,json,ssl,http.client,re
from pathlib import Path
import psutil
root=Path('.').resolve(); sys.path[:0]=[str(root/'app'),str(root/'tools')]
import server,sources,start_menu,ctypes
print('unlocked',server.unlocked(),'language id',hex(ctypes.windll.kernel32.GetUserDefaultUILanguage()))
t=time.time(); c0=time.process_time(); sources.catalog.scan(); print('scan: wall',round(time.time()-t,2),'cpu',round(time.process_time()-c0,2),'apps',len(start_menu.apps()),'launchers',sources.catalog.public())
threading.Thread(target=server.main,daemon=True).start()
for _ in range(60):
    time.sleep(.5)
    if server.lan_servers: break
ip=next(iter(server.lan_servers)); print('ip',ip)
server.auth.redeem(server.auth.ticket('/connect').split('#')[1]); s,token=server.auth.pair('x',server.auth.current_pin()); print('pair',s)
C=ssl._create_unverified_context(); H={'Cookie':'__Host-paw='+token}; lat=[]; bad=[]
stop=False
def poll():
    c=http.client.HTTPSConnection(ip,server.PORT,context=C,timeout=10); v=server.page_version()
    while not stop:
        t=time.time()
        try: c.request('GET','/api/state?v='+v,headers=H); r=c.getresponse(); d=r.read(); lat.append(time.time()-t); r.status==200 or bad.append((r.status,d[:80]))
        except Exception as e: bad.append(repr(e)); c.close()
        time.sleep(.95)
if len(sys.argv)<2 or True:
    threading.Thread(target=poll,daemon=True).start(); time.sleep(8)
    me=psutil.Process(); me.cpu_percent(None); xs=[]
    for i in range(130): time.sleep(1); xs.append(me.cpu_percent(None))
    print('cpu % of one core per second:',' '.join(f'{x:.0f}' for x in xs)); print('mean',sum(xs)/len(xs),'max',max(xs)); print('rss MB',me.memory_info().rss/1e6)
    lat.sort(); print('latency ms median',round(lat[len(lat)//2]*1000),'max',round(lat[-1]*1000),'errors',bad[:3])
    import cProfile,pstats
    for name,fn in (('game',lambda:(server.ets2.status(),server.minecraft.status())),('media',server.backend.media),('volume',server.backend.volume),('mixer',server.backend.mixer),('context',server.backend.context),('stats',server.backend.stats),('scan',lambda:(setattr(start_menu,'_read_at',-1e9),sources.catalog.scan())),('version',server.page_version),('unlocked',server.unlocked)):
        try:
            t=time.time();c0=time.process_time(); n=1 if name=='scan' else 10
            for _ in range(n): fn()
            print(name,'wall ms',round((time.time()-t)/n*1000,1),'cpu ms',round((time.process_time()-c0)/n*1000,1))
        except Exception as e: print(name,'ERR',repr(e))
stop=True
print(open(server.DATA/'deck.log',encoding='utf-8').read()[-1200:])
os._exit(0)
