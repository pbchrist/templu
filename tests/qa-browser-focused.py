"""Targeted development QA, not a blind or full playthrough. Run from repo root. Requires Playwright and Chromium; smoke additionally uses Pillow. Set TEMPLU_RENDER_NODE for the test GPU. Evidence writes under /tmp, not the master register."""
import os
import json,threading,math
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path.cwd();out=Path('/tmp/templu-remediation-evidence-focused');out.mkdir(exist_ok=True)
archive=root/'playtests/archive-2026-12-29/door3-saves'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start(); url=f'http://127.0.0.1:{srv.server_port}/'
def load(n):
 s=json.loads((archive/n).read_text())
 if 'nyandor-game' in s:return json.loads(s['nyandor-game'])
 if 'origins' in s:return json.loads(next(v['value'] for o in s['origins'] for v in o['localStorage'] if v['name']=='nyandor-game'))
 return s
cases=[('archives-w2-movement',1280,800),('archives-w2-mobile',360,800),('hammer-hint-fixture',1280,800)]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override='+os.environ.get('TEMPLU_RENDER_NODE','/dev/dri/renderD129'),'--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 for name,w,h in cases:
  errs=[];res={'case':name};ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,device_scale_factor=1)
  page=ctx.new_page();page.set_default_timeout(15000);page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
  try:
   save=load('door3-919d88d-latest-prev29.json') if name.startswith('archives') else load('door3-storage-state-latest.json')
   if name.startswith('hammer'):
    save['now']['w']=0;save['now']['rooms']['hall'].update({'free':True,'told':True});save['mark']=None
   page.goto(url,wait_until='domcontentloaded')
   page.evaluate('s=>localStorage.setItem("nyandor-game",JSON.stringify(s))',save);page.reload(wait_until='domcontentloaded');page.locator('#on').click()
   page.wait_for_function('()=>{const f=document.querySelector("#room iframe"),x=f?.contentWindow?.__SLICE__;return x?.st?.r && !document.querySelector("#veil")?.classList.contains("on") && !document.querySelector("#menu")?.hidden && !f.contentWindow.document.querySelector("#fade")?.classList.contains("on")}',timeout=60000)
   page.wait_for_timeout(2500);room=page.frames[-1]
   def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
   def state():return room.evaluate('''()=>{const x=window.__SLICE__,gl=x.st.r.getContext(),ext=gl.getExtension("WEBGL_debug_renderer_info");return {w:x.S.w,p:x.me.p.toArray(),mode:x.B.mode,part:x.S.part,free:x.S.free,told:x.S.told,offer:x.offer?.t,hint:document.querySelector("#hint")?.innerText,renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):"",lost:gl.isContextLost()}}''')
   res['before']=state();res['label']=page.locator('#world-label').inner_text();shot('before')
   if name=='archives-w2-movement':
    for key in ['w','s','d']:
     page.keyboard.down(key);page.wait_for_timeout(650);page.keyboard.up(key)
     res[key]=state()
    shot('movement')
   elif name=='archives-w2-mobile':
    # Mobile real touch drag: starting on Rift UI, pointer remains captured as finger moves right.
    box=room.locator('#rift').bounding_box();res['rift_button']=box
    cdp=ctx.new_cdp_session(page)
    x=box['x']+box['width']/2;y=box['y']+box['height']/2
    cdp.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':1}]})
    # Move the captured Rift pointer across the right half of the screen.
    for i in range(1,11):
     xx=x+(w-5-x)*i/10
     cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':xx,'y':y,'id':1}]})
     page.wait_for_timeout(40)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});page.wait_for_timeout(1800)
    res['after']=state();shot('after')
   else:
    # Developer fixture: position at Leba and set already-told flag to inspect actual visible prompt.
    res['fixture']='Archived pre-hammer checkpoint with W1/free/told set; developer positioning at Leba; not a blind run.'
    room.evaluate('''()=>{const x=window.__SLICE__;x.S.free=true;x.S.told=true;x.S.learned=true;const t=x.room.leba1.p;x.me.p.set(t.x+.8,t.y,t.z);x.me.sync(0);x.rig.snap(x.me)}''')
    page.wait_for_timeout(500);res['prompt']=state();shot('prompt')
    room.locator('#ask').click();page.wait_for_timeout(400);res['after']=state();shot('hint')
   res['errors']=errs;print(json.dumps(res,ensure_ascii=False),flush=True)
  except Exception as e:
   res['error']=str(e);res['errors']=errs;print(json.dumps(res,ensure_ascii=False),flush=True)
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));ctx.close()
 browser.close()
srv.shutdown()
