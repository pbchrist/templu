"""Targeted development QA, not a blind or full playthrough. Run from repo root. Requires Playwright and Chromium; smoke additionally uses Pillow. Set TEMPLU_RENDER_NODE for the test GPU. Evidence writes under /tmp, not the master register."""
import os
import json,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
out=Path('/tmp/templu-late-smoke');out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/'
cases=[('door-1','none'),('door-2','fv'),('door-3','both'),('fourth-floor','The fourth floor'),('fifth-floor','The fifth floor'),('top-floor','The top floor'),('bottom-floors','The bottom floors'),('last-night','The last night'),('end','The end')]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override='+os.environ.get('TEMPLU_RENDER_NODE','/dev/dri/renderD129'),'--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 for name,goal in cases:
  errors=[];res={'case':name};ctx=b.new_context(viewport={'width':1280,'height':800});pg=ctx.new_page();pg.set_default_timeout(12000);pg.on('console',lambda m:errors.append(m.text) if m.type=='error' else None);pg.on('pageerror',lambda e:errors.append(str(e)))
  try:
   pg.goto(url,wait_until='domcontentloaded')
   if name.startswith('door-'):pg.locator(f'[data-b="{goal}"]').click()
   else:pg.locator('#rooms summary').click();pg.locator('#rooms .list button').filter(has_text=goal).last.click()
   pg.wait_for_function('()=>{const f=document.querySelector("#room iframe"),d=f?.contentWindow?.document;return d?.querySelector("#view")?.width>0&&!document.querySelector("#veil")?.classList.contains("on")&&!document.querySelector("#menu")?.hidden}',timeout=45000)
   pg.wait_for_timeout(2500)
   res.update(pg.evaluate('''()=>{const g=window.__GAME__,f=document.querySelector("#room iframe"),w=f.contentWindow,d=w.document,c=d.querySelector("#view");return {place:g.now.place,world:g.now.w,stage:g.here.part,canvas:[c.width,c.height],roomTitle:f.title,dialogue:d.querySelector("#talk")?.innerText?.slice(0,200),body:d.body.className,iframeCount:document.querySelectorAll("#room iframe").length}}'''))
   pg.screenshot(path=str(out/(name+'.png')),timeout=15000)
   im=Image.open(out/(name+'.png')).convert('L');crop=im.crop((100,100,1180,700));res['luma_mean']=round(ImageStat.Stat(crop).mean[0],2);res['luma_sd']=round(ImageStat.Stat(crop).stddev[0],2)
   res['errors']=errors;res['render_observed']=res['luma_sd']>5;res['ok']=res['render_observed'] and not errors
  except Exception as e:res['error']=str(e);res['errors']=errors
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True);ctx.close()
 b.close()
srv.shutdown()
