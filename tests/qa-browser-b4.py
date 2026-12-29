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
# Targeted developer-positioned lower-Stacks progression from archived Door 3;
# all latch/notes/drawer actions use the actual browser UI.
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override=/dev/dri/renderD129','--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 ctx=browser.new_context(viewport={'width':1280,'height':800},device_scale_factor=1);page=ctx.new_page();page.set_default_timeout(10000)
 res={'case':'b4-progression','fixture':'Archived Door 3 prev29; developer-positioned at each interaction, using genuine NPC timing and physical UI input','errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
 def shot(n):page.screenshot(path=str(out/('b4-'+n+'.png')),timeout=15000)
 def flags():return f.evaluate('()=>{const x=__SLICE__,s=x.S;return {area:s.area,w:s.w,p:x.me.p.toArray(),caged:s.caged,hid:s.hid,latch:s.latch,alone:s.alone,locked:s.locked,read4:s.read4,names:s.names,offer:x.offer?.t,hint:document.querySelector("#hint")?.innerText}}')
 def place(x,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(a[0],0,a[1],a[2]);x.rig.snap(x.me)}',[x,z,yaw]);page.wait_for_timeout(300)
 def waitflag(k,t=20000):f.wait_for_function('k=>!!__SLICE__.S[k]',arg=k,timeout=t)
 try:
  f=enter(page,save(29));res['before']=flags();f.evaluate('()=>__SLICE__.down()');page.wait_for_timeout(500);res['entry']=flags();shot('entry');print('B4 entered, waiting for actual NPC to reach cage',flush=True)
  waitflag('caged',85000);res['caged']=flags();shot('caged');place(5,-76.8,3.14);res['latch_prompt']=flags();shot('latch-prompt')
  for _ in range(3):
   page.keyboard.down('e')
   f.wait_for_function('()=>__SLICE__.W.t>=1.30&&__SLICE__.W.d>.05',timeout=4500)
   page.keyboard.up('e');page.wait_for_timeout(250)
   if flags()['latch']:break
  res['latched']=flags();shot('latched')
  assert res['latched']['latch'],'latch did not catch'
  place(6.8,-79.2,3.14);waitflag('hid',12000);res['hidden']=flags();shot('hidden');waitflag('alone',25000);res['alone']=flags();shot('alone')
  place(8,-80.9,3.14);res['notes_prompt']=flags();page.keyboard.press('e')
  for i in range(12):
   if flags()['read4']:break
   nxt=f.locator('#panel .next')
   if nxt.is_visible():shot('notes-'+str(i));nxt.click();page.wait_for_timeout(400)
   else:page.wait_for_timeout(500)
  waitflag('read4',15000);res['notes_read']=flags();page.wait_for_timeout(10000)
  place(3.6,-81.5,3.14);res['drawer_prompt']=flags();page.keyboard.press('e');slip=f.locator('.slips:not(.ink) .slip').nth(4);slip.wait_for(timeout=10000);q=slip.bounding_box();x=q['x']+q['width']/2;y=q['y']+q['height']/2
  page.mouse.move(x,y);page.mouse.down()
  for i in range(10):page.mouse.move(x+(i%2)*3,y+(i%3)*3);page.wait_for_timeout(80)
  page.mouse.up();shot('drawer');close=f.locator('#panel .shut')
  if close.is_visible():close.click()
  else:page.keyboard.press('e')
  waitflag('names',35000);res['names']=flags();page.wait_for_timeout(16000)
  place(-6,-64.2,0);res['exit_prompt']=flags();shot('exit');page.keyboard.press('e');page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.solved.includes("paper")',timeout=25000)
  res['solved']=current(page)['solved'];res['pass']=True;shot('solved')
 except Exception as e:res['error']=str(e);traceback.print_exc();shot('failure')
 finally:(out/'b4-progression.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,ensure_ascii=False),flush=True);ctx.close();browser.close()
srv.shutdown()

