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
def readsave(path):
 s=json.loads(path.read_text())
 if 'nyandor-game' in s:s=json.loads(s['nyandor-game'])
 if 'origins' in s:s=json.loads(next(v['value'] for o in s['origins'] for v in o['localStorage'] if v['name']=='nyandor-game'))
 return s
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override=/dev/dri/renderD129','--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 for name in ['manor-run-home','manor-honey','archives-pike-hint','hammer-pour','street-acolyte']:
  ctx=browser.new_context(viewport={'width':1280,'height':800},device_scale_factor=1);page=ctx.new_page();page.set_default_timeout(10000);res={'case':name,'errors':[],'fixture':'Archived saves and developer positioning or explicit quest-stage fixture; actual UI interactions.'};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  def place(x,y,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(...a);x.rig.yaw=a[3]+Math.PI;x.rig.snap(x.me)}',[x,y,z,yaw]);page.wait_for_timeout(500)
  def waitidle():f.wait_for_function('()=>!__SLICE__.busy&&!__SLICE__.B.mode',timeout=30000)
  def key(k):page.keyboard.press(k);page.wait_for_timeout(350)
  try:
   if name=='manor-run-home':
    s=readsave(root/'playtests/archive-2026-12-29/door2-handoff/door2-storage-state-latest.json');s['now'].update(place='manor',door='servants',w=1,size=13,turns=13);s['mark']=None
    f=enter(page,s);res['entry']=state(f);assert res['entry']['part']==6
    place(-11,0,4.3,0);res['before_turn']=state(f);res['yaw0']=f.evaluate('()=>__SLICE__.rig.yaw')
    rift(page,True);res['after_turn']=state(f);res['yaw1']=f.evaluate('()=>__SLICE__.rig.yaw');shot('rift')
    res['drag_pass']=res['after_turn']['w']==0 and abs(res['yaw1']-res['yaw0'])<.3
    if res['after_turn']['w']==0:rift(page,False);waitidle()
    place(-5.55,0,-3,4.7);res['mother_prompt']=state(f);shot('mother-prompt');key('e');page.wait_for_timeout(3000);res['mother_reply']=f.evaluate('()=>({asked:__SLICE__.S.asks.m,line:document.querySelector("#line")?.innerText,who:document.querySelector("#who")?.innerText})');shot('mother-reply');waitidle()
    place(2.05,0,-3.65,3.14);key('r');page.wait_for_timeout(900);res['stool']=f.evaluate('()=>({mode:__SLICE__.B.mode,target:__SLICE__.B.target?.id,seenSmoke:__SLICE__.S.seenSmoke,hint:document.querySelector("#hint")?.innerText})');shot('stool-look')
    if res['stool']['mode']=='look':
     page.mouse.move(100,400);page.mouse.move(1180,400,steps=25);page.wait_for_timeout(1000);res['stool_open']=f.evaluate('()=>({mode:__SLICE__.B.mode,target:__SLICE__.B.target?.id,seenSmoke:__SLICE__.S.seenSmoke})');shot('stool-open');key('r');page.wait_for_timeout(1300)
    res['final']=state(f)
   elif name=='manor-honey':
    s=save(22);s['now']['w']=0;s['mark']=None;f=enter(page,s);place(-2.12,0,-7.4,3.14);res['honey_prompt']=state(f);shot('take');key('e');f.locator('#ask').click();page.wait_for_timeout(300);res['hint']=state(f);shot('hint')
    place(-4.3,0,-6.65,3.14);res['hide_prompt']=state(f);key('e');page.wait_for_timeout(4500);res['after']=f.evaluate('()=>({honey:__SLICE__.S.honey,held:__SLICE__.S.held,q:__SLICE__.S.q,hint:document.querySelector("#hint")?.innerText})');shot('hidden');res['pass']=res['after']['honey'] and 'kitchen' in res['hint']['hint']
   elif name=='archives-pike-hint':
    f=enter(page,save(29));f.evaluate('()=>{__SLICE__.S.q="learn"}');res['hints']=[]
    for i in range(3):f.locator('#ask').click();page.wait_for_timeout(300);res['hints'].append(state(f)['hint']);shot('hint-'+str(i))
    res['pass']=any('Templu' in h and 'third floor' in h for h in res['hints'])
   elif name=='hammer-pour':
    s=readsave(archive/'door3-storage-state-latest.json');s['now']['w']=0;s['now']['rooms']['hall'].update({'free':True,'told':True});s['mark']=None;f=enter(page,s)
    f.evaluate('()=>{const x=__SLICE__;x.S.free=true;x.S.told=true;x.S.learned=true;const t=x.room.leba1.p;x.me.p.set(t.x+.8,t.y,t.z);x.me.sync(0);x.rig.snap(x.me)}');page.wait_for_timeout(400);res['leba_prompt']=state(f);shot('leba');f.locator('#ask').click();res['hint']=state(f);shot('hint')
    f.evaluate('()=>{const x=__SLICE__,t=x.room.basin;x.me.place(t.x+.9,0,t.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(350);res['ladle_prompt']=state(f);key('e')
    f.evaluate('()=>{const x=__SLICE__,t=x.room.pourSpot;x.me.place(t.x,0,t.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(350);res['stand_prompt']=state(f);key('e');page.wait_for_timeout(500);shot('stand')
    res['pours']=[]
    for i in range(4):
     if f.evaluate('()=>__SLICE__.S.hammer==="mended"'):break
     if f.evaluate('()=>__SLICE__.S.water<.3'):key('e')
     f.wait_for_function('()=>{const x=__SLICE__;const b=x.BREATH;let t=x.T%b.period;return t>=b.open-.2&&t<b.open+.05}',timeout=15000)
     page.keyboard.down('e');page.wait_for_timeout(1550);res['pours'].append(f.evaluate('()=>({water:__SLICE__.S.water,fill:__SLICE__.P.fill,hammer:__SLICE__.S.hammer,hint:document.querySelector("#hint")?.innerText})'));shot('pour-'+str(i));page.keyboard.up('e');page.wait_for_timeout(150)
    res['after']=f.evaluate('()=>({hammer:__SLICE__.S.hammer,water:__SLICE__.S.water,fill:__SLICE__.P.fill})');res['pass']=res['after']['hammer']=='mended'
   else:
    s=save(12);n=s['now'];n['solved']=[k for k in n['solved'] if k in ['before','rock','morning']];n.update(place='street',door='portal',w=0,size=5,turns=5);n['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};s['mark']=None;f=enter(page,s)
    res['entry']=state(f);f.wait_for_function('()=>__SLICE__.S.may',timeout=35000);res['greeting']=state(f);shot('greeting');f.locator('#ask').click();page.wait_for_timeout(500);res['hint']=state(f);shot('hint');rift(page,False);res['after']=state(f);shot('after');res['pass']='right to left' in res['hint']['hint'] and res['after']['w']==1
  except Exception as e:res['error']=str(e);traceback.print_exc()
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));print(json.dumps(res,ensure_ascii=False),flush=True);ctx.close()
 browser.close()
srv.shutdown()

