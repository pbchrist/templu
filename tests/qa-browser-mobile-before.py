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
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override=/dev/dri/renderD129','--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 ctx=browser.new_context(viewport={'width':360,'height':800},is_mobile=True,has_touch=True,device_scale_factor=1);page=ctx.new_page();page.set_default_timeout(15000);res={'case':'mobile-before','errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
 def shot(n):page.screenshot(path=str(out/('mobile-before-'+n+'.png')),timeout=15000)
 def sizes(f,sels):return {s:box(f,s) for s in sels}
 try:
  page.goto(url,wait_until='domcontentloaded');res['title100']=sizes(page,['#title h1','[data-b="none"]','[data-b="fv"]','[data-b="dp"]','[data-b="both"]']);shot('title100')
  page.evaluate('()=>document.documentElement.style.fontSize="125%"');res['title125']=sizes(page,list(res['title100']));shot('title125')
  page.evaluate('()=>document.documentElement.style.fontSize=""');page.locator('[data-b="none"]').tap()
  page.wait_for_function('()=>{const f=document.querySelector("#room iframe"),x=f?.contentWindow?.__SLICE__;return x?.st?.r&&!document.querySelector("#veil")?.classList.contains("on")&&!document.querySelector("#menu")?.hidden}',timeout=45000);f=page.locator('#room iframe').element_handle().content_frame();page.wait_for_timeout(2000)
  res['hud100']=sizes(page,['#menu']);res['act100']=box(f,'#act');shot('hud100')
  page.evaluate('()=>document.documentElement.style.fontSize="125%"');f.evaluate('()=>document.documentElement.style.fontSize="125%"');res['hud125']=sizes(page,['#menu']);res['act125']=box(f,'#act');shot('hud125')
  page.evaluate('()=>document.documentElement.style.fontSize=""');f.evaluate('()=>document.documentElement.style.fontSize=""')
  # Actual left-thumb hold, with visible joystick displacement.
  cdp=ctx.new_cdp_session(page);cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':70,'y':620,'id':7}]})
  cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':95,'y':560,'id':7}]});page.wait_for_timeout(500)
  res['joy']=f.evaluate('()=>{const e=document.querySelector("#joy");return {on:e.classList.contains("on"),opacity:getComputedStyle(e).opacity,rect:e.getBoundingClientRect().toJSON(),transform:e.firstChild.style.transform,body:document.body.className,hint:document.querySelector("#hint").innerText,next:document.querySelector("#next").innerText}}');shot('joy');cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  page.locator('#menu').tap();page.wait_for_timeout(500);res['map100']=sizes(page,['#next','#quit','#tally']);shot('map100');page.evaluate('()=>document.documentElement.style.fontSize="125%"');page.wait_for_timeout(200);res['map125']=sizes(page,['#next','#quit','#tally']);shot('map125')
  res['pass_joy']=res['joy']['on'] and float(res['joy']['opacity'])>.5
 except Exception as e:res['error']=str(e);traceback.print_exc()
 finally:(out/'mobile-before.json').write_text(json.dumps(res,indent=2));print(json.dumps(res),flush=True);ctx.close();browser.close()
srv.shutdown()

