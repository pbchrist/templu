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
 for name in ['run-home-complete','robe-square-stair','archives-death-retry']:
  ctx=browser.new_context(viewport={'width':1280,'height':800});page=ctx.new_page();page.set_default_timeout(10000);res={'case':name,'fixture':'Archived save, explicit quest state and developer positioning; physical UI input.','errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  def place(x,y,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(...a);x.rig.yaw=a[3]+Math.PI;x.rig.snap(x.me)}',[x,y,z,yaw]);page.wait_for_timeout(450)
  def key(k):page.keyboard.press(k);page.wait_for_timeout(450)
  try:
   if name=='run-home-complete':
    s=readsave(root/'playtests/archive-2026-12-29/door2-handoff/door2-storage-state-latest.json');s['now'].update(place='manor',door='servants',w=1,size=13,turns=13);s['mark']=None;f=enter(page,s)
    place(-5.55,0,-3,4.7);res['mother']=state(f);key('e');f.wait_for_function('()=>document.querySelector("#who")?.innerText?.includes("Mother")',timeout=35000);res['mother_reply']=f.evaluate('()=>({who:document.querySelector("#who").innerText,line:document.querySelector("#line").innerText,asked:__SLICE__.S.asks.m})');shot('reply');f.wait_for_function('()=>!__SLICE__.busy',timeout=20000)
    place(2.05,0,-3.65,3.14);key('r');page.wait_for_timeout(1000);page.mouse.move(70,400);page.mouse.move(1200,400,steps=25);page.wait_for_timeout(1100);res['first_look']=f.evaluate('()=>({mode:__SLICE__.B.mode,seen:__SLICE__.S.seenSmoke})');shot('first-look');key('r');page.wait_for_timeout(1000)
    res['leba_offer']=state(f);key('e');f.wait_for_function('()=>__SLICE__.S.posted&&!__SLICE__.busy',timeout=35000);shot('leba-ready');key('r');page.wait_for_timeout(1000);page.mouse.move(40,400);page.mouse.move(1240,400,steps=25);page.wait_for_timeout(1300);shot('second-look');res['second']=f.evaluate('()=>({saw:__SLICE__.S.saw,posted:__SLICE__.S.posted,target:__SLICE__.B.target?.id})');f.get_by_role('button',name='Let it close').wait_for(timeout=45000);shot('choice');f.get_by_role('button',name='Let it close').click();page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.solved.includes("six")',timeout=35000);res['save']=current(page);res['pass']=True;shot('solved')
   elif name=='robe-square-stair':
    s=save(28);s['now'].update(place='hall',door='portal',w=0,size=12,turns=12);s['mark']=None;f=enter(page,s);res['entry']=state(f);place(-15,0,-5.9,0);res['gate']=state(f);key('e');res['blocked_hint']=state(f);shot('blocked')
    # Move to open side hall before true Rift; no debug world flip.
    page.wait_for_timeout(3300);place(-11,0,2,0);rift(page,False);res['turned']=state(f);shot('robe');place(-15,0,-5.9,0);res['unlocked_gate']=state(f);key('e');page.wait_for_function('()=>window.__GAME__.now.place==="archives"&&!window.__GAME__.moving',timeout=35000);res['arrival']=current(page);res['pass']=res['turned']['w']==1 and res['arrival']['place']=='archives';shot('arrived')
   else:
    s=save(29);n=s['now'];n.update(size=21,turns=21);n['solved']=list(dict.fromkeys(n['solved']+['paper','five','brine','six','pikes','watch','chair','book','dark']));s['mark']=copy.deepcopy(n);f=enter(page,s);res['before']=state(f);res['fixture']+=' Synthetic severed message from actual child frame tests root retry handler; ordinary capped turns verified separately.';f.evaluate('()=>window.parent.postMessage({nyandor:1,ended:"severed"},"*")');page.get_by_role('button',name='Try this place again').wait_for(timeout=14000);shot('death');page.get_by_role('button',name='Try this place again').click();f=ready(page);res['recovered']={k:current(page)[k] for k in ['size','turns','w','place']};shot('retry');res['pass']=res['recovered']['size']<=18 and res['recovered']['turns']<=18
  except Exception as e:res['error']=str(e);traceback.print_exc();shot('failure')
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));print(json.dumps({k:v for k,v in res.items() if k not in ['save','arrival']} ,ensure_ascii=False),flush=True);ctx.close()
 browser.close()
srv.shutdown()

