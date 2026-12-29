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
 for name in ['archives-bays','archives-pike','archives-b4-world2-exit','manor-lab','manor-food-pickup']:
  ctx=browser.new_context(viewport={'width':1280,'height':800});page=ctx.new_page();page.set_default_timeout(10000);res={'case':name,'fixture':'Archived save/explicit quest-stage and location fixture; actual visible interaction and keys.','errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  def place(x,y,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(...a);x.rig.yaw=a[3]+Math.PI;x.rig.snap(x.me)}',[x,y,z,yaw]);page.wait_for_timeout(400)
  def key(k):page.keyboard.press(k);page.wait_for_timeout(400)
  try:
   if name=='archives-bays':
    f=enter(page,save(29));f.evaluate('()=>{const s=__SLICE__.S;Object.assign(s,{piked:true,book:null,signed:false,mine:false,drop:null,q:"get"})}');res['bays']=[]
    for z in [-5.3,-3.25,-1.2,.85]:
     place(-6,0,z,-1.57);res['bays'].append(state(f));shot('bay-'+str(len(res['bays'])))
    key('e');res['taken']=f.evaluate('()=>({book:__SLICE__.S.book,save:JSON.parse(parent.localStorage.getItem("nyandor-game")).now.rooms.archives.book})');place(0,0,-1.95,3.14);res['sign_prompt']=state(f);key('e');f.wait_for_function('()=>__SLICE__.S.signed==="hybrid"',timeout=25000);res['signed']=True;shot('signed')
    res['pass']=len([b for b in res['bays'] if b['offer'] and b['offer'].startswith('Take ')])==4 and res['taken']['book']=='hybrid' and res['signed']
   elif name=='archives-pike':
    f=enter(page,save(29));f.evaluate('()=>{const x=__SLICE__;x.enter("f3",70.45,-4.0,3.14,1);x.S.piked=false;x.S.taught=false}');page.wait_for_timeout(500);res['before_lesson']=state(f);shot('before');f.evaluate('()=>__SLICE__.S.taught=true');page.wait_for_timeout(500);res['after_lesson']=state(f);shot('after')
    page.keyboard.down('e');f.wait_for_function('()=>__SLICE__.W.t>=1.3&&__SLICE__.W.d>.05',timeout=6000);page.keyboard.up('e');page.wait_for_timeout(350);res['piked']=f.evaluate('()=>__SLICE__.S.piked');shot('weighted');res['pass']=res['before_lesson']['offer']=='Syrass' and res['after_lesson']['offer']=='Give it your weight' and res['piked']
   elif name=='archives-b4-world2-exit':
    f=enter(page,save(29));f.evaluate('()=>{const x=__SLICE__;x.enter("b4",-6,-64.2,0,1);Object.assign(x.S,{alone:true,read4:true,names:true,latch:true,tail:0});x.X.gateBox.gone=true}');page.wait_for_timeout(500);res['exit_prompt']=state(f);shot('exit');key('e');page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.solved.includes("paper")',timeout=15000);res['pass']=True;shot('solved')
   elif name=='manor-lab':
    s=save(22);s['now']['w']=0;s['now']['rooms']['manor']['honey']=True;s['mark']=None;f=enter(page,s)
    f.evaluate('()=>{const x=__SLICE__;x.S.away=true;x.S.q="turn"}');place(8.45,3.2,3.1,1.57);res['door']=state(f);shot('door');key('e');res['door_hint']=state(f);shot('door-hint')
    f.evaluate('()=>{const x=__SLICE__;x.S.away=true;x.S.searched=false;x.S.q="pages";x.S.leaves=false}');place(16.75,3.2,4.2,0);res['pile']=state(f);shot('pile');key('e');page.wait_for_timeout(1100);shot('parchment');key('e');f.wait_for_function('()=>!__SLICE__.busy',timeout=25000);res['searched']=f.evaluate('()=>__SLICE__.S.searched')
    res['binders']=f.evaluate('()=>({b:__SLICE__.H.BIND,gap:__SLICE__.H.GAP})');q=res['binders']['b'][res['binders']['gap']];place(q['x'],3.2,q['z']+.8,3.14);res['binder_prompt']=state(f);shot('binder');key('e');f.wait_for_function('()=>__SLICE__.S.leaves',timeout=15000);res['leaves']=current(page)['rooms']['manor'].get('leaves');page.locator('#menu').click();res['map']=page.locator('#next').inner_text();shot('map');res['pass']=bool(res['searched'] and res['leaves'])
   else:
    s=save(22);s['now']['w']=0;s['now']['rooms']['manor'].update({'honey':True,'searched':True,'leaves':True,'paid':True,'night':True,'tuna':False,'salt':False,'supper':False});s['mark']=None;f=enter(page,s);res['dusk_hint']=state(f);shot('dusk');place(-3.45,0,-1.75,0);res['tuna_prompt']=state(f);res['tuna_glint']=f.evaluate('()=>__SLICE__.X.tunaGlint?.visible');shot('tuna');key('e');page.wait_for_timeout(500);res['after_tuna']=f.evaluate('()=>({fed:__SLICE__.S.fed,tunaVisible:__SLICE__.X.tuna.visible,saltGlint:__SLICE__.X.saltGlint?.visible,hint:document.querySelector("#hint")?.innerText})');shot('tuna-taken');place(-4.6,0,-6.8,3.14);res['salt_prompt']=state(f);shot('salt');key('e');page.wait_for_timeout(500);res['after_salt']=f.evaluate('()=>({fed:__SLICE__.S.fed,saltVisible:__SLICE__.X.salt.visible,hint:document.querySelector("#hint")?.innerText})');shot('salt-taken');res['pass']=bool(res['after_salt']['fed'].get('salt') and not res['after_salt']['saltVisible'])
  except Exception as e:res['error']=str(e);traceback.print_exc();shot('failure')
  finally:(out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));print(json.dumps(res,ensure_ascii=False),flush=True);ctx.close()
 browser.close()
srv.shutdown()

