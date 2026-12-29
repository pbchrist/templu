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
 for name in ['manor-basement-return']:
  ctx=browser.new_context(viewport={'width':1280,'height':800});page=ctx.new_page();page.set_default_timeout(10000);res={'case':name,'fixture':'Archived save and explicit quest-stage/developer positioning; actual key and Rift input.','errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  def place(x,y,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(...a);x.rig.yaw=a[3]+Math.PI;x.rig.snap(x.me)}',[x,y,z,yaw]);page.wait_for_timeout(450)
  def key(k):page.keyboard.press(k);page.wait_for_timeout(400)
  try:
   if name=='hall-candle-stair':
    s=save(28);n=s['now'];n.update(place='hall',door='front',w=1,size=8,turns=8);n['solved']=[v for v in n['solved'] if v in ['before','rock','morning','street','hammer']];s['mark']=None;f=enter(page,s);res['initial']=state(f)
    c=f.evaluate('()=>__SLICE__.room.candle.home.toArray()');res['candle_home']=c;place(c[0],0,c[2],0);res['candle_offer']=state(f);key('e');res['carried']=f.evaluate('()=>__SLICE__.two.has');shot('carried')
    place(-11,0,2,0);rift(page,True);res['turned']=state(f);res['carried_after']=f.evaluate('()=>__SLICE__.two.has');shot('turned')
    place(-15,0,-5.9,0);res['stair']=state(f);key('e');res['blocked']=state(f);shot('blocked');page.wait_for_timeout(3300);p0=state(f)['p'];move(page,'d',1000);move(page,'s',750);p1=state(f)['p'];res.update(p0=p0,p1=p1,distance=math.dist(p0,p1));shot('moved');res['pass']=res['carried'] and res['turned']['w']==0 and not res['carried_after'] and res['distance']>.3
   elif name=='manor-basement-return':
    s=save(22);s['now']['w']=1;s['mark']=None;f=enter(page,s);res['start']=state(f);res['paths']=[]
    for z in [2.6,3.1,3.6]:
     place(10.1,0,z,1.57);p0=state(f);move(page,'w',1600);p1=state(f);move(page,'a',1100);p2=state(f);move(page,'d',2100);p3=state(f);move(page,'s',1000);p4=state(f);res['paths'].append([p0,p1,p2,p3,p4]);shot('path-'+str(len(res['paths'])))
    place(13.1,-3,3.1,4.71);res['ascent_start']=state(f);move(page,'w',2400);res['ascent_end']=state(f);shot('ascent')
    f.evaluate('()=>{__SLICE__.me.p.set(21,-5,3.1)}');page.wait_for_timeout(500);res['after_forced_oob']=state(f);p0=state(f)['p'];move(page,'w',800);res['after_move']=state(f);shot('recovered');res['pass']=res['ascent_end']['p'][1]>-0.5 and res['after_forced_oob']['p'][0]<20.5 and res['after_forced_oob']['p'][1]>-4.1 and math.dist(p0,res['after_move']['p'])>.1

   else:
    s=save(5);s['mark']=None;f=enter(page,s);res['initial']=state(f);shot('initial');page.wait_for_timeout(18000);res['after']=state(f);shot('after');res['pass']=not res['errors']
  except Exception as e:res['error']=str(e);traceback.print_exc();shot('failure')
  finally:(out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));print(json.dumps(res,ensure_ascii=False),flush=True);ctx.close()
 browser.close()
srv.shutdown()
