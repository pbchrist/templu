"""Whitebox teardown/performance test; not a blind playthrough. Run from repo root; requires Playwright Chromium. Set TEMPLU_RENDER_NODE for the GPU. FPS is median browser rAF cadence, not GPU benchmark."""
import os
import json,threading,time
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
out=Path(os.environ.get('QA_OUT','/tmp/templu-cross-room'));out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/'
results=[];errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override='+os.environ.get('TEMPLU_RENDER_NODE','/dev/dri/renderD129'),'--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 pg=b.new_page(viewport={'width':1280,'height':800});pg.set_default_timeout(15000);pg.on('console',lambda m:errors.append(m.text) if m.type=='error' else None);pg.on('pageerror',lambda e:errors.append(str(e)))
 pg.goto(url,wait_until='domcontentloaded')
 save=json.loads((Path('playtests/archive-2026-12-29/door3-saves/door3-919d88d-latest-prev29.json')).read_text())['nyandor-game']
 pg.evaluate('s=>localStorage.setItem("nyandor-game",s)',save);pg.reload(wait_until='domcontentloaded');pg.locator('#on').click()
 def ready():
  pg.wait_for_function('()=>{const g=window.__GAME__,f=document.querySelector("#room iframe");return !g?.moving && !!f?.contentWindow?.document?.querySelector("#view") && !document.querySelector("#veil").classList.contains("on") && !document.querySelector("#menu").hidden}',timeout=45000)
  pg.wait_for_timeout(2200)
 def measure(name):
  r=pg.evaluate('''async()=>{const g=window.__GAME__,f=document.querySelector("#room iframe"),w=f.contentWindow,c=w.document.querySelector("#view"),x=w.__SLICE__||w.__END__,rr=x?.st?.r,gl=rr?.getContext();let times=[];let t=performance.now();await new Promise(done=>{function step(){const now=performance.now();times.push(now-t);t=now;if(times.length>=60)done();else w.requestAnimationFrame(step)}w.requestAnimationFrame(step)});times=times.slice(1).sort((a,b)=>a-b);return {place:g.now.place,world:g.now.w,frames:document.querySelectorAll("#room iframe").length,roomCache:g.rooms.size,canvas:[c.width,c.height],medianFPS:Math.round(10000/times[Math.floor(times.length/2)])/10,p95Ms:Math.round(times[Math.floor(times.length*.95)]*10)/10,textures:rr?.info?.memory?.textures,geometries:rr?.info?.memory?.geometries,heap:performance.memory?.usedJSHeapSize??null,lost:gl?.isContextLost()??null}}''')
  r['name']=name;r['errors']=errors.copy();results.append(r);(out/'report.json').write_text(json.dumps(results,indent=2));print(json.dumps(r),flush=True);pg.screenshot(path=str(out/(name+'.png')))
 ready();measure('archives-start')
 # Whitebox teardown regression: directly request rooms rather than bypassing playthrough as a blind agent.
 route=[('hall','front'),('street','portal'),('manor','servants'),('street','servants'),('hall','front'),('archives','stair'),('street','portal')]
 if os.environ.get('QA_SOAK')=='1':route=[('vault','up'),('archives','stair'),('vault','up'),('hall','front'),('street','portal'),('manor','servants'),('archives','stair'),('vault','up')]*3
 for i,(place,door) in enumerate(route):
  pg.evaluate('([p,d])=>{window.__GAME__.go(p,d)}',[place,door]);ready();measure(str(i+1)+'-'+place)
 b.close()
(out/'report.json').write_text(json.dumps(results,indent=2))
srv.shutdown()
