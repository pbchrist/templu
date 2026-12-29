import os,json,threading,math,copy,traceback
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path.cwd();out=Path('/tmp/templu-qa-batch');out.mkdir(exist_ok=True)
archive=root/'playtests/archive-2026-12-29/door3-saves'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/'
def save(n):
 s=json.loads((archive/('door3-919d88d-latest-prev'+str(n)+'.json')).read_text())
 if 'nyandor-game' in s:s=json.loads(s['nyandor-game'])
 if 'origins' in s:s=json.loads(next(v['value'] for o in s['origins'] for v in o['localStorage'] if v['name']=='nyandor-game'))
 return s
def current(page):return page.evaluate('()=>JSON.parse(localStorage.getItem("nyandor-game")).now')
def enter(page,s):
 page.goto(url,wait_until='domcontentloaded');page.evaluate('s=>localStorage.setItem("nyandor-game",JSON.stringify(s))',s);page.reload(wait_until='domcontentloaded');page.locator('#on').click()
 return ready(page)
def ready(page):
 page.wait_for_function('()=>{const f=document.querySelector("#room iframe"),x=f?.contentWindow?.__SLICE__;return x?.st?.r && !document.querySelector("#veil")?.classList.contains("on") && !document.querySelector("#menu")?.hidden && !f.contentWindow.document.querySelector("#fade")?.classList.contains("on")}',timeout=40000)
 page.wait_for_timeout(1200);return page.locator('#room iframe').element_handle().content_frame()
def state(f):
 return f.evaluate('()=>{const x=__SLICE__;return {p:x.me.p.toArray(),w:x.S.w,part:x.S.part,offer:x.offer?.t,hint:document.querySelector("#hint")?.innerText,focus:document.activeElement?.id,mode:x.B.mode}}')
def move(page,key='w',ms=700):
 page.keyboard.down(key);page.wait_for_timeout(ms);page.keyboard.up(key);page.wait_for_timeout(150)
def rift(page, right=True):
 a,b=(60,1220) if right else (1220,60)
 page.keyboard.down('r');page.mouse.move(a,400);page.mouse.down();page.mouse.move(b,400,steps=18);page.keyboard.up('r');page.mouse.up();page.wait_for_timeout(1800)
def box(f,sel):
 return f.locator(sel).evaluate('e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height,font:getComputedStyle(e).fontSize,display:getComputedStyle(e).display,visible:!!e.getClientRects().length})')
import sys
phase=sys.argv[1]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override=/dev/dri/renderD129','--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 ctx=browser.new_context(viewport={'width':1280,'height':800});page=ctx.new_page();page.set_default_timeout(10000);res={'phase':phase,'errors':[],'fixture':'Archived Manor stage-five save, both food pickups recorded before supper checkpoint; developer positioned at kitchen after resume.'};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
 def snap(n):page.screenshot(path=str(out/('manor-food-resume-'+phase+'-'+n+'.png')),timeout=15000)
 def status():return f.evaluate('()=>{const x=__SLICE__,s=x.S;return {q:s.q,night:s.night,fed:s.fed,shut:s.shut,paid:s.paid,offer:x.offer?.t,father:x.A.father.on,hint:document.querySelector("#hint")?.innerText}}')
 try:
  s=save(22);s['now']['w']=0;s['now']['rooms']['manor'].update({'honey':True,'searched':True,'leaves':True,'paid':True,'night':True,'tuna':True,'salt':True,'supper':False});s['mark']=None
  f=enter(page,s);res['resume']=status();snap('entry');f.evaluate('()=>{const x=__SLICE__;x.me.place(-4.6,0,-6.7,0);x.rig.snap(x.me)}');page.wait_for_timeout(4500);res['kitchen']=status();snap('kitchen')
  if phase=='after':
   res['pass_scene_start']=res['kitchen']['father'] and res['kitchen']['q']!='food'
   page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.rooms.manor.supper===true',timeout=120000);res['supper']=status();res['pass']=True;snap('supper')
 except Exception as e:res['error']=str(e);traceback.print_exc()
 finally:
  (out/('manor-food-resume-'+phase+'.json')).write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True);ctx.close();browser.close()
srv.shutdown()

