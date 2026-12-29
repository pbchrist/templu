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
 for name in ['cap-retry','manor-focus-w1','manor-focus-w2','mobile-ui','street-resume']:
  mobile=name=='mobile-ui';ctx=browser.new_context(viewport={'width':360 if mobile else 1280,'height':800},is_mobile=mobile,has_touch=mobile,device_scale_factor=1);page=ctx.new_page();page.set_default_timeout(10000)
  res={'case':name,'errors':[],'http_errors':[]};page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None);page.on('response',lambda r:res['http_errors'].append([r.status,r.url]) if r.status>=400 else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  try:
   if name=='cap-retry':
    s=save(29);s['now']['size']=21;s['now']['turns']=21;s['mark']=copy.deepcopy(s['now']);f=enter(page,s);res['before']=state(f);res['warning']=page.locator('#rift-warn').inner_text();res['warning_visible']=page.locator('#rift-warn').is_visible();shot('warning')
    res['turns']=[]
    for right in [True,False,True,False]:
     rift(page,right);n=current(page);res['turns'].append({k:n[k] for k in ['w','size','turns']})
    shot('four-turns');res['pass']=res['warning_visible'] and [n['w'] for n in res['turns']]==[0,1,0,1] and all(n['size']<22 for n in res['turns'])
   elif name.startswith('manor'):
    s=save(22);s['now']['w']=int(name.endswith('w2'));s['mark']=None;f=enter(page,s);res['before']=state(f);res['label']=page.locator('#world-label').inner_text();f.locator('#ask').click();page.wait_for_timeout(500);res['hint']=state(f);shot('hint');move(page,'s');res['after_s']=state(f);move(page,'d');res['after_d']=state(f);shot('moved');res['pass']=max(math.dist(res['hint']['p'],res[k]['p']) for k in ['after_s','after_d'])>.1
   elif mobile:
    page.goto(url,wait_until='domcontentloaded');res['icon']=page.locator('link[rel="icon"]').get_attribute('href');res['icon_status']=page.request.get(url+'favicon.ico').status;res['title_buttons']=page.locator('button').evaluate_all('es=>es.filter(e=>e.getClientRects().length).map(e=>({t:e.innerText,h:e.getBoundingClientRect().height,w:e.getBoundingClientRect().width,font:getComputedStyle(e).fontSize}))');shot('title')
    f=enter(page,save(29));res['default']={s:box(f,s) for s in ['#act','#ask','#rift']};res['default']['#menu']=box(page,'#menu');res['touch_ui']=f.evaluate('()=>Array.from(document.querySelectorAll("[id]")).filter(e=>/stick|joy|pad/i.test(e.id)).map(e=>({id:e.id,rect:e.getBoundingClientRect().toJSON(),display:getComputedStyle(e).display,opacity:getComputedStyle(e).opacity}))');shot('default');page.evaluate('()=>document.documentElement.style.fontSize="125%"');f.evaluate('()=>document.documentElement.style.fontSize="125%"');page.wait_for_timeout(300);res['large']={s:box(f,s) for s in ['#act','#ask','#rift']};res['large']['#menu']=box(page,'#menu');shot('large')
   else:
    f=enter(page,save(12));res['before']=state(f);move(page,'s',900);move(page,'d',900);res['moved']=state(f);shot('moved');page.locator('#menu').click();page.get_by_text('Stop here',exact=True).click();page.locator('#on').click();f=ready(page);res['resumed']=state(f);shot('resumed');res['distance']=math.dist(res['moved']['p'],res['resumed']['p']);res['pass']=res['distance']<.5
  except Exception as e:res['error']=str(e);traceback.print_exc()
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='after_turn'}),flush=True);ctx.close()
 browser.close()
srv.shutdown()

