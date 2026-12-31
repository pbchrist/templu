import os,json,threading,math,copy,traceback
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
root=Path.cwd();out=Path(os.environ.get('QA_OUT','/tmp/templu-qa-dec30'));out.mkdir(exist_ok=True)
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

def fixture(place_,door,w,keys=None,base=22,room=None):
 s=save(base);s['mark']=None;n=s['now'];n.update(place=place_,door=door,w=w,size=12,turns=12)
 if keys is not None:n['solved']=keys
 if room:n['rooms'][place_].update(room)
 return s
def inspect(f):
 return f.evaluate("""()=>{const x=__SLICE__,el=n=>document.querySelector(n),q=n=>{let e=el(n);if(!e)return null;let c=getComputedStyle(e);return {text:e.innerText,rect:e.getBoundingClientRect().toJSON(),hidden:e.hidden,opacity:c.opacity,bg:c.backgroundColor,color:c.color,visibility:c.visibility,display:c.display}};return {p:x.me.p.toArray(),w:x.S?.w,part:x.S?.part,phase:x.phase,offer:x.offer?.t??(el('#act')?.hidden?null:el('#act')?.innerText),busy:x.busy,mode:x.B?.mode,hint:q('#hint'),act:q('#act'),talk:q('#talk'),card:q('#card'),next:q('#next'),panel:q('#panel'),yaw:x.rig.yaw}}""")
def mdist(a,b):return math.dist(a,b)
def subset(s,fields):return {k:s.get(k) for k in fields}
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override=/dev/dri/renderD129','--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 for name in (__import__('sys').argv[1:] or ['manor-doors-rift','manor-twins','manor-salt-dusk','hall-pour-feedback','hall-doors','rock-ritual','map-and-mobile','archives-creek-casebook','street-resume-and-greeting']):
  ctx=browser.new_context(viewport={'width':360 if name in ('map-and-mobile','morning-mobile') else 1280,'height':800},is_mobile=name in ('map-and-mobile','morning-mobile'),has_touch=name in ('map-and-mobile','morning-mobile'),device_scale_factor=1)
  page=ctx.new_page();page.set_default_timeout(10000)
  res={'case':name,'errors':[],'fixture':'Archived saves with explicit quest flags and developer positioning; physical player inputs; not blind navigation.'}
  page.on('pageerror',lambda e:res['errors'].append(str(e)));page.on('console',lambda m:res['errors'].append(m.text) if m.type=='error' else None)
  page.on('response',lambda r:res.setdefault('http_errors',[]).append([r.status,r.url]) if r.status>=400 else None)
  def shot(n):page.screenshot(path=str(out/(name+'-'+n+'.png')),timeout=15000)
  def place(x,y,z,yaw=0):f.evaluate('a=>{const x=__SLICE__;x.me.place(...a);x.rig.yaw=a[3]+Math.PI;x.rig.snap(x.me)}',[x,y,z,yaw]);page.wait_for_timeout(400)
  def key(k):page.keyboard.press(k);page.wait_for_timeout(400)
  def grab(n):
   res[n]=inspect(f);shot(n);return res[n]
  def waitidle(t=35000):f.wait_for_function('()=>!__SLICE__.busy&&!__SLICE__.B?.mode',timeout=t)
  def drag(a,b):
   page.keyboard.down('r');page.mouse.move(a,400);page.mouse.down();page.mouse.move(b,400,steps=25);page.keyboard.up('r');page.mouse.up();page.wait_for_timeout(2200)
  try:
   if name=='manor-doors-rift':
    s=fixture('manor','servants',0,room={'honey':True});f=enter(page,s)
    f.evaluate('()=>{const x=__SLICE__;x.S.away=true;x.S.q="turn"}')
    place(-1.5,3.2,-2.55,3.14);grab('guest-door');key('e');grab('guest-door-feedback')
    place(6.2,3.2,3.1,1.57);grab('lab-approach');place(8.45,3.2,3.1,1.57);grab('lab-door');key('e');grab('lab-door-hint')
    place(-11,0,4.3,0);grab('short-start');drag(900,300);grab('short-end')
    if res['short-end']['w']==0:drag(1220,60)
    waitidle();place(-11,0,4.3,0);drag(300,900);grab('short-reverse')
    if res['short-reverse']['w']==1:drag(60,1220)
    waitidle()
    # Actual kitchen actor proximity should explicitly reject, never spin or report short drag.
    f.evaluate('()=>{const x=__SLICE__;x.A.father.put(-3.7,0,-5.1,0);x.A.father.show(true);x.S.shut=false;x.S.q="turn"}')
    place(-3.1,0,-5.1,0);grab('blocked-start');drag(1220,60);grab('blocked-result')
    # Actual wrong binder interaction then correct binder, normal approaches in World 1.
    f.evaluate('()=>{let x=__SLICE__;x.S.away=true;x.S.searched=true;x.S.q="pages";x.S.shut=false}')
    if f.evaluate('()=>__SLICE__.S.w')==1:
     place(-11,0,4.3,0);drag(60,1220);waitidle()
    f.evaluate('()=>{const x=__SLICE__;x.A.father.show(false);x.S.away=true;x.S.searched=true;x.S.leaves=false}')
    b=f.evaluate('()=>({b:__SLICE__.H.BIND,gap:__SLICE__.H.GAP})');res['binders']=b
    i=2 if b['gap']!=2 else 1;t=b['b'][i];place(t['x'],3.2,t['z']+.8,3.14);grab('wrong-binder');key('e');page.wait_for_timeout(1400);grab('wrong-feedback');waitidle();res['wrong_leaves']=f.evaluate('()=>__SLICE__.S.leaves')
    t=b['b'][b['gap']];place(t['x'],3.2,t['z']+.8,3.14);grab('correct-binder');key('e');f.wait_for_function('()=>__SLICE__.S.leaves',timeout=15000);res['correct_leaves']=current(page)['rooms']['manor'].get('leaves');grab('correct-pickup')
   elif name=='manor-twins':
    s=fixture('manor','servants',1,room={'honey':False,'leaves':False,'paid':False,'night':False});f=enter(page,s)
    place(-3.5,3.2,-.8,3.14);grab('twins-w2');page.locator('#menu').click();res['map-w2']=page.locator('#next').inner_text();shot('map-w2');page.locator('#shut').click();page.wait_for_timeout(250)
    place(-11,0,4.3,0);drag(60,1220);waitidle();place(-3.5,3.2,-.8,3.14);grab('twins-w1');f.locator('#ask').click();grab('twins-hint')
    res['actors']=f.evaluate('()=>Object.fromEntries(["ysaris","myrrha"].map(k=>[k,{on:__SLICE__.A[k].on,here:__SLICE__.A[k].here,p:__SLICE__.A[k].p.toArray()}]))')
    key('e')
    # Advance actual dialogue using mouse/space, only until real player choice appears.
    for i in range(24):
     if f.locator('.choice').count() and f.locator('.choice').is_visible():break
     key('Space')
    res['choices']=f.locator('.choice').inner_text() if f.locator('.choice').count() else '';shot('choices')
    if 'stomachache' in res['choices']:
     f.locator('.choice button').filter(has_text='stomachache').click()
     for i in range(15):
      if not f.evaluate('()=>__SLICE__.busy'):break
      key('Space')
     grab('pre-honey');f.locator('#ask').click();grab('honey-hint')
   elif name=='manor-salt-dusk':
    s=fixture('manor','servants',0,room={'honey':True,'searched':True,'leaves':True,'paid':False,'night':False,'tuna':False,'salt':False,'supper':False});f=enter(page,s)
    place(-3.4,3.2,-.8,3.14);grab('promise');key('e')
    for i in range(60):
     if f.evaluate('()=>__SLICE__.S.night&&!__SLICE__.busy'):break
     page.keyboard.press('Space');page.wait_for_timeout(300)
    f.wait_for_function('()=>__SLICE__.S.night&&!__SLICE__.busy',timeout=45000);grab('post-promise')
    place(-3.45,0,-1.75,0);grab('tuna');key('e');page.wait_for_timeout(900);grab('after-tuna')
    for label,x,z,yaw in [('sink',-.8,-7.6,3.14),('dresser-front',-4.6,-6.8,3.14),('dresser-away',-4.6,-6.8,0)]:
     place(x,0,z,yaw);grab(label)
    place(-4.6,0,-6.8,3.14);key('e')
    for i in range(65):
     if current(page)['rooms']['manor'].get('supper'):break
     page.keyboard.press('Space');page.wait_for_timeout(500)
    f.wait_for_function('()=>__SLICE__.S.q==="same"',timeout=90000);grab('dusk-rift-cue')
    place(-11,0,4.3,0);drag(1220,60);grab('dusk-turn')
   elif name=='manor-father-camera':
    s=fixture('manor','servants',0,room={'honey':True,'searched':True,'leaves':True,'paid':True,'night':True,'tuna':True,'salt':False,'supper':False});f=enter(page,s)
    place(-4.6,0,-6.8,3.14);grab('salt');key('e')
    res['dialogue']=[]
    for i in range(180):
     v=f.evaluate('()=>{const x=__SLICE__,a=x.A.father;return {said:x.said,who:document.querySelector("#who").innerText,head:x.scr(a.cat.headPos(x.V())),telling:x.S.telling,camera:x.st.cam.position.toArray()}}')
     if v['said'] and v['who']=='Father' and not any(d['said']==v['said'] for d in res['dialogue']):
      page.wait_for_timeout(500)
      v=f.evaluate('()=>{const x=__SLICE__,a=x.A.father;return {said:x.said,who:document.querySelector("#who").innerText,head:x.scr(a.cat.headPos(x.V())),telling:x.S.telling,camera:x.st.cam.position.toArray()}}')
      if v['said'] and v['who']=='Father':
       res['dialogue'].append(v);shot('father-'+str(len(res['dialogue'])))
     if current(page)['rooms']['manor'].get('supper'):break
     page.keyboard.press('Space');page.wait_for_timeout(500)
    res['supper']=current(page)['rooms']['manor'].get('supper');grab('finish')
   elif name=='manor-salt-target':
    s=fixture('manor','servants',0,room={'honey':True,'searched':True,'leaves':True,'paid':True,'night':True,'tuna':True,'salt':False,'supper':False});f=enter(page,s)
    for label,x,z,yaw in [('sink',-.8,-7.6,3.14),('dresser-away',-4.6,-6.8,0),('dresser-front',-4.6,-6.8,3.14)]:
     place(x,0,z,yaw);grab(label)
    key('e');res['salt_saved']=current(page)['rooms']['manor'].get('salt');grab('salt-taken')
   elif name=='hall-signpost':
    s=fixture('hall','square',0,keys=['before','rock','morning','street','hammer'],base=28);f=enter(page,s)
    place(-11,0,2,0);waitidle()
    for i in range(3):
     f.locator('#ask').click();grab('hint-'+str(i))
    drag(900,300);grab('turn-w2')
    t=f.evaluate('()=>__SLICE__.room.candle.home.toArray()');place(t[0],0,t[2],0);grab('candle');key('e');res['taken']=f.evaluate('()=>__SLICE__.two.has')
   elif name=='manor-geometry':
    s=fixture('manor','servants',1,base=22);f=enter(page,s);waitidle()
    for label,x,y,z,yaw in [('closet',-3.4,3.2,14.0,0),('grand-stair',3,1.6,.1,1.57),('window-mullion',-7.8,3.2,0,-1.57),('foyer-pillar',-11,0,4.3,1.57),('bedroom-door',-3.45,3.2,-5.2,3.14),('kitchen-table',.2,0,-3.9,3.14),('back-stair',-6,1.6,4.3,1.57),('lab-wall',12.5,3.2,5.7,0)]:
     place(x,y,z,yaw);grab(label+'-start')
     move(page,'w',800);grab(label+'-forward')
     move(page,'s',800);grab(label+'-reverse')
   elif name=='archives-b4-probes':
    f=enter(page,save(29));f.evaluate('()=>__SLICE__.down()');page.wait_for_timeout(700);grab('entry')
    f.wait_for_function('()=>__SLICE__.S.caged',timeout=85000);grab('caged')
    # Guard telegraph is actually drawn; sample from known cage and solid shelf edges.
    res['guard']=f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;return {p:k.p.toArray(),yaw:k.yaw,cone:x.X.kcone?.visible,boxes:x.st.boxes.filter(q=>!q.off&&q.z0<-63&&q.z1>-84).slice(0,60).map(q=>[q.x0,q.x1,q.z0,q.z1,q.tag])}}')
    place(-.4,0,-80.35,0);grab('lectern');key('e');grab('lectern-hint')
    for label,x,z,yaw in [('center-gap',0,-73,3.14),('pilaster',-7.1,-74.3,3.14)]:
     place(x,0,z,yaw);grab(label+'-start');move(page,'w',900);grab(label+'-forward');move(page,'s',900);grab(label+'-back')
   elif name in ('hall-pour-feedback','hall-pour-w2'):
    s=readsave(archive/'door3-storage-state-latest.json');s['now']['w']=1 if name=='hall-pour-w2' else 0;s['now']['rooms']['hall'].update({'free':True,'told':True});s['mark']=None;f=enter(page,s)
    f.evaluate('()=>{let x=__SLICE__;x.S.free=true;x.S.told=true;x.S.learned=true;let t=x.room.basin;x.me.place(t.x+.9,0,t.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(350);grab('ladle');key('e')
    f.evaluate('()=>{let x=__SLICE__,t=x.room.pourSpot;x.me.place(t.x,0,t.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(350);key('e');grab('stand')
    f.wait_for_function('()=>{let x=__SLICE__;return x.T%x.BREATH.period<.35}',timeout=12000);page.keyboard.down('e');page.wait_for_timeout(1100);grab('bad-beat');page.keyboard.up('e')
    # Small explicit water fixture verifies actual empty/re-fill interaction without burning a cycle.
    f.evaluate('()=>{__SLICE__.S.water=.08;__SLICE__.P.fill=0}');f.wait_for_function('()=>__SLICE__.T%__SLICE__.BREATH.period<.45',timeout=12000);page.keyboard.down('e');page.wait_for_timeout(600);page.keyboard.up('e');grab('empty');res['water-empty']=f.evaluate('()=>__SLICE__.S.water');key('e');grab('refill');res['water-refill']=f.evaluate('()=>__SLICE__.S.water')
    # CSS actually rendered in this scene; both W1 and W2 map style same.
    res['map-css']=page.locator('#menu').evaluate('e=>({bg:getComputedStyle(e).backgroundColor,fg:getComputedStyle(e).color,opacity:getComputedStyle(e).opacity,rect:e.getBoundingClientRect().toJSON()})')
   elif name=='hall-doors':
    s=fixture('hall','front',1,keys=['before','rock','morning','street','hammer','gold'],base=28);f=enter(page,s)
    place(0,0,-7.1,0);grab('w2-stone-door');key('e');page.wait_for_timeout(1800);grab('w2-response')
    if current(page)['place']=='hall':
     f.locator('#ask').click();grab('w2-hint')
    s=fixture('hall','front',0,keys=['before','rock','morning','street','hammer','gold'],base=28);f=enter(page,s);place(0,0,-7.1,0);grab('w1-stone-door');key('e');grab('w1-response');f.locator('#ask').click();grab('w1-hint')
    place(7.9,0,-7.2,0);grab('masons');res['world']=current(page)['w']
   elif name=='street-porch':
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12);s['now']['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};f=enter(page,s)
    res['samples']=[]
    for z in [-7.7,-8.5,-6.9]:
     y=f.evaluate('a=>__SLICE__.st.ground(a[0],a[1],4)',[11.8,z]);place(11.8,y,z,1.57);grab('steps-start-'+str(z));page.keyboard.down('w')
     for i in range(16):
      page.wait_for_timeout(180);res['samples'].append({'z':z,'p':f.evaluate('()=>__SLICE__.me.p.toArray()')})
     page.keyboard.up('w');grab('steps-end-'+str(z))
   elif name in ('manor-visual-w1','manor-visual-w2'):
    w=int(name.endswith('w2'));s=fixture('manor','servants',w,base=22);f=enter(page,s);waitidle()
    for label,x,y,z,yaw in [('closet-aisle',-3.8,3.2,13.8,1.57),('closet-door',-3.8,3.2,13.43,1.57),('gallery',-4.25,3.2,-.4,0),('gallery-end',-4.25,3.2,-1.68,3.14),('foyer-pillar',-12,0,4.3,1.57),('foyer-side',-11.6,0,-.4,0),('half-landing',-6,1.6,4.3,1.57),('grand-stair',3,1.6,.1,1.57),('bedroom-desk',-3.95,3.2,-7.1,1.57),('bedroom-window',-2.9,3.2,-7.9,3.14),('lab-to-door',12.2,3.2,3.1,-1.57),('lab-banners',10.6,3.2,3.1,1.57),('lab-east-wall',17,3.2,3.1,1.57),('lab-south-wall',15.5,3.2,5.4,0)]:
     place(x,y,z,yaw);grab(label+'-start');move(page,'w',750);grab(label+'-forward');move(page,'s',750);grab(label+'-reverse')
   elif name in ('manor-lab-visual-w1','manor-lab-visual-w2'):
    w=int(name.endswith('w2'));s=fixture('manor','servants',w,base=22,room={'honey':True,'searched':True});f=enter(page,s);waitidle()
    for label,x,z,yaw in [('door',12.2,3.1,-1.57),('banners',15.5,5.4,0),('window',17,3.1,1.57),('ingress',8.45,3.1,1.57)]:
     place(x,3.2,z,yaw);grab(label+'-start');move(page,'w',850);grab(label+'-forward')
   elif name=='manor-lab-door-settled':
    s=fixture('manor','servants',1,base=22);f=enter(page,s);waitidle();page.wait_for_timeout(5000)
    place(12.2,3.2,3.1,-1.57);page.wait_for_timeout(1800);grab('door');move(page,'w',1800);grab('toward');move(page,'w',900);grab('exit')
   elif name=='manor-margin-note':
    s=fixture('manor','servants',0,base=22,room={'honey':True,'searched':False,'leaves':False});f=enter(page,s);waitidle()
    f.evaluate('()=>{let x=__SLICE__;x.S.away=true;x.S.q="pages";x.A.father.show(false)}');place(16.75,3.2,4.2,0);grab('pile');page.keyboard.press('e');f.wait_for_function('()=>document.querySelector("#card").classList.contains("on")&&Number(getComputedStyle(document.querySelector("#card")).opacity)>.80',timeout=12000);grab('note');res['note_style']=f.locator('#card').evaluate('e=>({text:e.innerText,bg:getComputedStyle(e).backgroundColor,opacity:getComputedStyle(e).opacity,color:getComputedStyle(e).color})')
   elif name=='manor-closet-doorway':
    s=fixture('manor','servants',1,base=22);f=enter(page,s);waitidle();page.wait_for_timeout(3500)
    for z in [13.82,13.70,13.94]:
     place(-3.45,3.2,z,-1.57);page.mouse.move(420,400);page.mouse.down();page.mouse.move(740,400,steps=8);page.mouse.up();page.wait_for_timeout(350);grab('inside-'+str(z));move(page,'w',1500);grab('outside-'+str(z));move(page,'s',2100);grab('returned-'+str(z))
    res['bedroom']=[]
    for x in [-3.45,-3.2,-3.67]:
     place(x,3.2,-5.2,0);grab('bed-door-'+str(x));move(page,'w',1500);grab('bed-out-'+str(x));move(page,'s',1700);grab('bed-in-'+str(x))
   elif name=='street-garden-return':
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12);s['now']['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};f=enter(page,s)
    place(29.5,3,-6.8,0);grab('garden');move(page,'w',700);grab('garden-moved');page.locator('#menu').click();page.locator('#quit').click();page.locator('#on').click();f=ready(page);grab('garden-resume');move(page,'s',850);grab('resume-moved');res['hint_visible']=f.locator('#ask').is_visible();res['street_drift']=mdist(res['garden-moved']['p'],res['garden-resume']['p']);f.locator('#ask').click();grab('hint')
    place(30.75,3,-7.1,3.14);grab('servants');key('e');page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.place==="manor"',timeout=25000);f=ready(page);grab('manor-arrival');move(page,'w',900);grab('manor-moved');res['manor_hint_visible']=f.locator('#ask').is_visible();f.locator('#ask').click();grab('manor-hint')
   elif name=='street-manor-transition':
    s=fixture('street','servants',0,keys=['before','rock','morning','street','hammer','gold'],base=22);f=enter(page,s);waitidle();place(25,3,-6.8,0);grab('street');place(30.75,3,-7.1,3.14);grab('servants');key('e');page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.place==="manor"',timeout=25000);f=ready(page);grab('arrival');waitidle();move(page,'w',900);grab('moved');res['hint_visible']=f.locator('#ask').is_visible();f.locator('#ask').click();grab('hint')
   elif name=='archives-cap-visual':
    s=save(29);s['now']['size']=21;s['now']['turns']=21;s['mark']=copy.deepcopy(s['now']);f=enter(page,s);res['warning']=page.locator('#rift-warn').inner_text();grab('rest')
    page.keyboard.down('r');page.mouse.move(60,400);page.mouse.down();page.mouse.move(640,400,steps=16);page.wait_for_timeout(800);grab('half');res['dot_half']=f.evaluate('()=>__SLICE__.st.B.uDot.value.toArray()');page.mouse.move(1220,400,steps=16);page.wait_for_timeout(500);grab('full');res['dot_full']=f.evaluate('()=>__SLICE__.st.B.uDot.value.toArray()');page.keyboard.up('r');page.mouse.up();page.wait_for_timeout(1400);grab('after');res['world']=current(page)['w']
   elif name=='finish-manor-angles':
    s=fixture('manor','servants',1,base=22);f=enter(page,s);waitidle()
    res['actor_positions']=f.evaluate('()=>Object.fromEntries(Object.entries(__SLICE__.A).map(([k,a])=>[k,{p:a.p?.toArray(),here:a.here}]))')
    for label,x,y,z,yaw in [('gallery1',6.9,3.2,3.45,0),('gallery2',6.9,3.2,3.45,3.14),('gallery3',-3.45,3.2,5.2,1.57),('pillar',-11.5,0,1.4,1.57),('pillar2',-11.5,0,2.1,3.14),('bedroom-inner',-3.45,3.2,-5.2,3.14),('desk',-1.2,3.2,-7.6,1.57),('alcove',-3.6,3.2,11.5,0),('suite-window',-8.2,3.2,11.6,0),('foyer-stair',4.2,1.6,.1,1.57)]:
     place(x,y,z,yaw);grab(label+'-start');move(page,'w',650);grab(label+'-move')
    for i,x in enumerate([-3.2,-3.45,-3.67]):
     place(x,3.2,-3.5,3.14);grab('outer-'+str(i));move(page,'w',1100);grab('enter-'+str(i));key('e');move(page,'w',700);grab('enter-e-'+str(i));move(page,'s',1400);grab('exit-'+str(i))
    for k in ['hort','hort2']:
     a=res['actor_positions'].get(k)
     if a and a['here']:
      t=a['p'];place(t[0],t[1],t[2]+.8,3.14);grab(k+'-offer');key('e');page.wait_for_timeout(1200);grab(k+'-response')
   elif name in ('morning-desktop','morning-mobile'):
    s=fixture('manor','bed',1,keys=['before','rock'],base=12);s['now']['rooms']['manor']={};f=enter(page,s);res['first']=inspect(f);shot('initial')
    for i in range(25):
     if not f.evaluate('()=>__SLICE__.busy'):break
     page.keyboard.press('Space');page.wait_for_timeout(400)
    f.locator('#ask').click();page.wait_for_timeout(600);grab('hint')
    page.evaluate('()=>document.documentElement.style.fontSize="125%"');f.evaluate('()=>document.documentElement.style.fontSize="125%"');page.wait_for_timeout(300);grab('hint-125')
    res['sizes']=f.locator('#hint').evaluate('e=>({scroll:[e.scrollWidth,e.scrollHeight],client:[e.clientWidth,e.clientHeight],inner:[innerWidth,innerHeight]})')
   elif name=='finish-hall-hint':
    s=fixture('hall','front',0,keys=['before','rock','morning','street','hammer','gold'],base=28);f=enter(page,s);place(0,0,-7.1,0);key('e');page.wait_for_timeout(800);grab('door-response');f.locator('#ask').click();page.wait_for_timeout(750);grab('readable-hint')
   elif name=='finish-street-garden':
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12);s['now']['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};f=enter(page,s)
    res['actors']=f.evaluate('()=>{let x=__SLICE__;return Object.fromEntries(Object.entries(x.cast||{}).filter(([k,a])=>a?.p?.toArray).map(([k,a])=>[k,{p:a.p.toArray(),here:a.here}]))}')
    for k,a in res['actors'].items():
     if 'gard' in k and a['here']:
      t=a['p'];place(t[0],t[1],t[2]+1,3.14);grab('garden');key('e');grab('garden-e');key('r');grab('garden-r')
    f.locator('#ask').click();page.wait_for_timeout(650);grab('hint')
   elif name=='finish-archives-cage':
    f=enter(page,save(29));f.evaluate('()=>__SLICE__.down()');page.wait_for_timeout(1000)
    res['guard_initial']=f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;return {p:k.p.toArray(),yaw:k.yaw,cone:x.X.kcone?.visible}}')
    f.wait_for_function('()=>__SLICE__.S.caged',timeout=85000);grab('caged')
    res['guard_caged']=f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;return {p:k.p.toArray(),yaw:k.yaw,cone:x.X.kcone?.visible,w:x.S.w}}')
    for i,(x,z,yaw) in enumerate([(0,-73,3.14),(.7,-73,3.14),(-.7,-73,3.14),(-7.1,-74.3,3.14),(-6.6,-74.3,3.14),(6.7,-74.3,3.14)]):
     place(x,0,z,yaw);grab('start-'+str(i));move(page,'w',900);grab('forward-'+str(i));move(page,'s',900);grab('reverse-'+str(i))
    # Direct controlled exposure in front of the patrolling guard, measure warning before reset.
    if f.evaluate('()=>__SLICE__.S.w')==1:drag(60,1220)
    f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;k.stop();k.yaw=k.home=Math.PI; x.S.kup=false;x.S.ksee=0;x.me.place(k.p.x,0,k.p.z-3,0);x.rig.snap(x.me)}')
    res['guard_warning']=[]
    for i in range(30):
     v=f.evaluate('()=>{let x=__SLICE__;return {ksee:x.S.ksee,hint:document.querySelector("#hint").innerText,opacity:getComputedStyle(document.querySelector("#hint")).opacity,lost:!!x.S.lostAt,cone:x.X.kcone.visible}}')
     res['guard_warning'].append(v)
     if i in (2,6,10):shot('warning-'+str(i))
     if v['lost']:break
     page.wait_for_timeout(70)
   elif name=='finish-guard-warning':
    page.add_init_script('''(()=>{window.__qa_pan=[];const a=window.AudioContext?.prototype;if(!a?.createStereoPanner)return;const f=a.createStereoPanner;a.createStereoPanner=function(){const n=f.call(this);window.__qa_pan.push(n);return n}})()''')
    f=enter(page,save(29));f.evaluate('()=>__SLICE__.down()');page.wait_for_timeout(500);page.mouse.click(600,400)
    # Controlled patrol exposure in a clear aisle; audio nodes captured through actual browser API.
    f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;x.me.place(0,0,-65.6,0);x.rig.snap(x.me)}')
    page.wait_for_timeout(3200)
    res['pan']=f.evaluate('()=>window.__qa_pan.map(n=>n.pan.value)')
    res['exposure']=f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;x.S.tail=0;x.S.lostAt=null;x.S.caged=false;x.S.alone=false;k.stop();k.put(4.1,0,-65.8,Math.PI/2);x.S.kup=false;x.S.ksee=0;let found=false;for(const angle of [Math.PI/2,0,Math.PI, -Math.PI/2]){k.yaw=k.home=angle;for(const d of [3,2,1.2,0.85]){x.me.place(k.p.x+Math.sin(angle)*d,0,k.p.z+Math.cos(angle)*d,angle+Math.PI);if(x.sees(k,6.2,.52)){found=true;break}}if(found)break}x.rig.snap(x.me);return {found,p:x.me.p.toArray(),k:k.p.toArray(),yaw:k.yaw,w:x.S.w}}')
    res['samples']=[]
    for i in range(28):
     v=f.evaluate('()=>{let x=__SLICE__;return {ksee:x.S.ksee,hint:document.querySelector("#hint").innerText,opacity:getComputedStyle(document.querySelector("#hint")).opacity,lost:!!x.S.lostAt,cone:x.X.kcone.visible,busy:x.busy}}')
     res['samples'].append(v)
     if i in (2,6,10):shot('warning-'+str(i))
     if v['lost']:break
     page.wait_for_timeout(65)
   elif name=='finish-bedroom-pocket':
    s=fixture('manor','servants',1,base=22);f=enter(page,s)
    for i,(x,z,yaw) in enumerate([(-4.35,-5.27,1.57),(-4.12,-5.27,1.57),(-3.45,-5.2,0)]):
     place(x,3.2,z,yaw);grab('pocket-'+str(i));move(page,'w',1050);grab('moved-'+str(i))
     page.locator('#menu').click();page.wait_for_timeout(300);shot('map-'+str(i));res['map-'+str(i)]=page.locator('#next').inner_text();page.locator('#shut').click();page.wait_for_timeout(300)
    place(-3.45,3.2,-5.2,0);move(page,'w',1800);grab('exit')
   elif name=='finish-stair-routes':
    s=fixture('manor','servants',1,base=22);f=enter(page,s)
    for label,x,y,z,yaw,ms in [('back-first',1.8,.2,.1,1.57,1600),('back-landing',4.55,1.6,.15,0,950),('back-second',4.5,1.6,1.5,-1.57,1850),('grand-first',-9.6,0,4.3,1.57,1750),('grand-upper',-7.5,1.6,5.55,0,1300),('foyer-column',-8.1,0,7.6,1.57,750)]:
     place(x,y,z,yaw);grab(label+'-before');move(page,'w',ms);grab(label+'-after')
   elif name=='finish-proving-layout':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'called':1,'act':'ground'};f=enter(page,s)
    for i in range(45):
     if f.evaluate('()=>__SLICE__.spots?.some(s=>s.t==="Take your place")'):break
     page.keyboard.press('Space');page.wait_for_timeout(350)
    f.wait_for_function('()=>__SLICE__.spots?.some(s=>s.t==="Take your place")',timeout=30000);f.evaluate('()=>{let x=__SLICE__,s=x.spots.find(s=>s.t==="Take your place");x.me.place(s.x,0,s.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(450);grab('take-place')
    # Layout stress test only: synthetic same-frame subtitle, not claimed naturally simultaneous.
    f.evaluate('()=>{let e=document.querySelector("#talk");e.classList.add("on");document.querySelector("#line").textContent="Take your place in the circle. The Assessment is about to begin."}');page.wait_for_timeout(450);grab('stress-desktop')
    page.set_viewport_size({"width":360,"height":800});f.evaluate('()=>document.documentElement.style.fontSize="125%"');page.wait_for_timeout(450);grab('stress-mobile')
   elif name=='finish-alley-opening':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'act':'alley'};f=enter(page,s)
    for i in range(10):
     page.wait_for_timeout(750);grab('opening-'+str(i))
    # Original alley wall and robe scene, capture direct approach and actual camera rather than assuming after-day scene is equivalent.
    a=f.evaluate('()=>{let a=__SLICE__.A.robed;return {p:a.p.toArray(),yaw:a.yaw,gone:a.gone}}');res['robed']=a
    if not a['gone']:
     for i in range(4):
      page.keyboard.press('Space');page.wait_for_timeout(700);grab('robed-'+str(i))
   elif name=='finish-archive-dialogues':
    s=fixture('archives','stair',1,keys=['before','rock','morning','street','hammer','gold'],base=29,room={'creek':True,'told':True,'scrap':False,'read':False,'open':False});f=enter(page,s)
    res['actors']=f.evaluate('()=>Object.fromEntries(Object.entries(__SLICE__.A).filter(([k,a])=>/leba|kaelen/.test(k)).map(([k,a])=>[k,{p:a.p.toArray(),here:a.here}]))')
    place(0,0,-2.6,3.14);grab('approach');key('e')
    for i in range(5):
     page.wait_for_timeout(900);grab('dialogue-'+str(i));page.keyboard.press('Space')
   elif name=='finish-morning-map':
    s=fixture('manor','bed',1,keys=['before','rock'],base=12);s['now']['rooms']['manor']={};f=enter(page,s)
    page.locator('#menu').click();page.wait_for_timeout(500);shot('map-desktop');res['map-desktop']=page.locator('#next').evaluate('e=>({text:e.innerText,rect:e.getBoundingClientRect().toJSON(),client:[e.clientWidth,e.clientHeight],scroll:[e.scrollWidth,e.scrollHeight]})')
    page.set_viewport_size({"width":360,"height":800});page.evaluate('()=>document.documentElement.style.fontSize="125%"');page.wait_for_timeout(400);shot('map-mobile');res['map-mobile']=page.locator('#next').evaluate('e=>({text:e.innerText,rect:e.getBoundingClientRect().toJSON(),client:[e.clientWidth,e.clientHeight],scroll:[e.scrollWidth,e.scrollHeight]})')
   elif name=='finish-exterior-and-door':
    s=fixture('manor','servants',1,base=22);f=enter(page,s)
    for label,x,z,yaw in [('alcove-window',-3.6,12.15,1.57),('alcove-window2',-3.4,12.15,1.57),('alcove-outer',-3.6,12.6,1.57),('alcove-other',-3.7,12.15,-1.57),('desk-original',-1.7,-7.6,3.14),('desk-front',-1.4,-7.5,3.14)]:
     place(x,3.2,z,yaw);grab(label);move(page,'w',450);grab(label+'-move')
    s=fixture('manor','servants',0,base=22);f=enter(page,s)
    for label,x,z in [('ajar',-2.15,-2.55),('ajar-front',-1.5,-2.55)]:
     place(x,3.2,z,1.57);grab(label);key('e');page.wait_for_timeout(500);grab(label+'-e')
   elif name=='finish-grand-upper':
    s=fixture('manor','servants',1,base=22);f=enter(page,s)
    place(-6.4,1.6,4.3,0);move(page,'w',2800);grab('upper-right')
    place(-6.4,1.6,4.3,3.14);move(page,'w',2800);grab('upper-left')
   elif name=='finish-cage-long':
    f=enter(page,save(29));f.evaluate('()=>__SLICE__.down()')
    f.wait_for_function('()=>__SLICE__.S.caged',timeout=85000)
    res['exposure']=f.evaluate('()=>{let x=__SLICE__,k=x.A.kaelen4;x.S.tail=0;x.S.lostAt=null;x.S.kup=true;x.S.ksee=0;k.stop();let found=false;for(const angle of [Math.PI,0,Math.PI/2,-Math.PI/2]){k.yaw=k.home=angle;for(const d of [9.5,8,6,4,2]){x.me.place(k.p.x+Math.sin(angle)*d,0,k.p.z+Math.cos(angle)*d,angle+Math.PI);if(x.sees(k,10.5,.8)){found=true;break}}if(found)break}x.rig.snap(x.me);return {found,p:x.me.p.toArray(),k:k.p.toArray(),yaw:k.yaw,w:x.S.w,dist:k.p.distanceTo(x.me.p)}}')
    res['samples']=[]
    for i in range(30):
     v=f.evaluate('()=>{let x=__SLICE__;return {ksee:x.S.ksee,hint:document.querySelector("#hint").innerText,opacity:getComputedStyle(document.querySelector("#hint")).opacity,lost:!!x.S.lostAt,cone:x.X.kcone.visible,scale:x.X.kcone.scale.toArray()}}')
     res['samples'].append(v)
     if i in (3,7,12):shot('warning-'+str(i))
     if v['lost']:break
     page.wait_for_timeout(65)
   elif name=='finish-b4-collision':
    f=enter(page,save(29));f.evaluate('()=>{let x=__SLICE__;x.down();x.S.alone=true;x.S.tail=0}');page.wait_for_timeout(600)
    for i,(x,z,yaw) in enumerate([(-7.1,-74.3,3.14),(-6.8,-74.3,3.14),(-6.6,-74.3,3.14),(6.7,-74.3,3.14),(0,-73,3.14),(.7,-73,3.14),(-.7,-73,3.14)]):
     place(x,0,z,yaw);grab('start-'+str(i));move(page,'w',800);grab('forward-'+str(i));move(page,'d' if x<0 else 'a',500);grab('side-'+str(i));move(page,'w',800);grab('escape-'+str(i))
   elif name=='creek-perf':
    s=fixture('archives','creek',1,base=29);f=enter(page,s);res['measurements']=[]
    for label,x,z,yaw in [('path',220.5,5.2,3.14),('bank',220.55,.25,3.14),('bank-left',218.5,.25,3.14),('bank-right',223,.25,3.14),('foliage',223,1.8,1.57)]:
     y=f.evaluate('a=>__SLICE__.st.ground(a[0],a[1],3)',[x,z]);place(x,y,z,yaw);grab(label)
     r=f.evaluate('()=>new Promise(resolve=>{let a=[],t=performance.now();function tick(s){a.push(s-t);t=s;if(a.length>=100)resolve({a,p:__SLICE__.me.p.toArray(),cam:__SLICE__.st.cam.position.toArray(),info:__SLICE__.st.r.info.memory});else requestAnimationFrame(tick)}requestAnimationFrame(tick)})');r['label']=label;res['measurements'].append(r)
   elif name=='street-left-stairs':
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12);s['now']['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};f=enter(page,s)
    z=-63; y=f.evaluate('z=>__SLICE__.st.land(105,z)+.85',z);place(105,y,z,1.57);grab('edge-start');move(page,'w',2200);grab('edge-end');res['greeting']=f.evaluate('()=>({may:__SLICE__.S.may,first:__SLICE__.S.first,asked:__SLICE__.S.asked,busy:__SLICE__.busy})')
    for i in range(25):
     if f.evaluate('()=>__SLICE__.S.may'):break
     page.keyboard.press('Space');page.wait_for_timeout(400)
    grab('edge-greeting');res['after']=f.evaluate('()=>({may:__SLICE__.S.may,asked:__SLICE__.S.asked})')
   elif name=='street-carriage-map':
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12);s['now']['rooms']['street']={'walk':{'out':1,'hort':True,'turnedOnce':True}};f=enter(page,s)
    page.locator('#menu').click();res['map']=page.locator('#next').inner_text();shot('map');page.locator('#shut').click();page.wait_for_timeout(300)
    y=f.evaluate('()=>__SLICE__.st.land(-1.12,7.2)');place(-1.12,y,7.2,0);grab('carriage');key('e');grab('driver');res['dialogue']=f.locator('#line').inner_text()
   elif name=='hall-archives-arrival':
    s=fixture('hall','front',1,keys=['before','rock','morning','street','hammer','gold'],base=28);f=enter(page,s)
    place(0,0,-7.1,0);grab('door');key('e');page.wait_for_function('()=>JSON.parse(localStorage.getItem("nyandor-game")).now.place==="archives"',timeout=30000);f=ready(page);grab('arrival');res['destination']=current(page)['place'];f.locator('#ask').click();grab('hint')
   elif name=='archives-logbook':
    s=fixture('archives','stair',1,keys=['before','rock','morning','street','hammer','gold'],base=29,room={'creek':True,'told':True,'scrap':True,'read':False,'open':True});f=enter(page,s)
    place(0,0,-2.75,0);grab('desk');key('e');page.wait_for_timeout(900);grab('log');res['layout']=f.evaluate('()=>[...document.querySelectorAll("#panel .log,#panel .shut,#panel button,#panel svg")].map(e=>({tag:e.tagName,cls:e.getAttribute("class"),text:e.textContent.slice(0,500),rect:e.getBoundingClientRect().toJSON()}))')
   elif name=='before-dayafter':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'knock':1,'act':'alley'};f=enter(page,s)
    f.wait_for_function('()=>__SLICE__.spots?.some(s=>s.id==="door")',timeout=30000);grab('street')
    res['start_y']=f.evaluate('()=>__SLICE__.me.p.y')
    page.keyboard.down('Space');res['height_samples']=[]
    for i in range(20):
     page.wait_for_timeout(125);res['height_samples'].append(f.evaluate('()=>__SLICE__.me.p.y'))
    page.keyboard.up('Space');page.wait_for_timeout(500);grab('after-space');res['final_y']=f.evaluate('()=>__SLICE__.me.p.y')
    place(909.3,0,-3.35,1.57);grab('door');key('e');page.wait_for_timeout(3500);grab('bookshop-dialogue');res['next_text']=f.locator('#next').inner_text()
   elif name=='before-alley-hide':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'act':'alley'};f=enter(page,s)
    for i in range(140):
     v=f.evaluate('()=>{let x=__SLICE__;return {busy:x.busy,spots:x.spots.map(o=>({id:o.id,t:o.t,x:o.x,z:o.z})),r:x.A.robed.p.toArray(),gone:x.A.robed.gone}}')
     if any(q['id']=='hide' for q in v['spots']):break
     if not v['busy']:
      sign=next((q for q in v['spots'] if q['id']=='sign'),None)
      if sign:
       place(sign['x']-.35,0,sign['z'],1.57);grab('sign');key('e')
      elif not v['gone']:place(v['r'][0]-.15,0,v['r'][2]+.6,3.14)
     else:page.keyboard.press('Space');page.wait_for_timeout(350)
     page.wait_for_timeout(350)
    f.wait_for_function('()=>__SLICE__.spots?.some(s=>s.id==="hide")',timeout=20000)
    t=f.evaluate('()=>{let a=__SLICE__.spots.find(s=>s.id==="hide");return [a.x,a.z,a.r]}');res['hide_target']=t
    for k,dx,dz in [('behind',0,0),('left',-.5,.6),('right',.6,.6)]:
     place(t[0]+dx,0,t[1]+dz,3.14);grab(k)
    place(t[0],0,t[1],3.14);key('e');page.wait_for_timeout(650);grab('hidden')
   elif name=='before-cellar':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'act':'cellar'};f=enter(page,s)
    for i in range(130):
     if f.evaluate('()=>__SLICE__.spots.some(s=>s.id==="crate")'):break
     page.keyboard.press('Space');page.wait_for_timeout(400)
    f.wait_for_function('()=>__SLICE__.spots.some(s=>s.id==="crate")',timeout=20000);grab('free')
    res['boxes']=f.evaluate('()=>__SLICE__.st.boxes.filter(b=>b.x0>290&&b.x0<310).map(b=>[b.x0,b.x1,b.z0,b.z1,b.tag])')
    for label,x,z,yaw in [('stool',299.1,1.1,3.14),('table-aisle',300.2,1.5,3.14),('far-aisle',301.65,.2,-1.57)]:
     place(x,0,z,yaw);grab(label+'-start');move(page,'w',700);grab(label+'-forward');move(page,'s',700);grab(label+'-back')
    place(299.1,0,.95,3.14);grab('crate');key('e');page.wait_for_timeout(800);grab('sit')
   elif name=='before-tavern':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'act':'tavern'};f=enter(page,s)
    for i in range(45):
     if f.evaluate('()=>__SLICE__.spots.some(s=>s.id==="fire")'):break
     page.keyboard.press('Space');page.wait_for_timeout(400)
    f.wait_for_function('()=>__SLICE__.spots.some(s=>s.id==="fire")',timeout=20000)
    t=f.evaluate('()=>{let a=__SLICE__.spots.find(s=>s.id==="fire");return [a.x,a.z,a.r]}');res['fire_target']=t
    place(t[0],0,t[1]+.6,3.14);grab('fire-approach');key('e')
    for i in range(8):
     page.wait_for_timeout(900);grab('fire-dialogue-'+str(i));page.keyboard.press('Space')
   elif name=='rock-ritual':
    s=fixture('rock','rickshaw',1,keys=['before'],base=22);f=enter(page,s)
    # Wait for real near-tree affordance; direct position only.
    web=f.evaluate('()=>({x:__SLICE__.om.web.x,z:__SLICE__.om.web.z})')
    place(web['x'],0,web['z']+.1);page.wait_for_timeout(500)
    for i in range(30):
     if f.evaluate('()=>document.querySelector("#hint").innerText.includes("Go round")'):break
     page.keyboard.press('Space');page.wait_for_timeout(650)
    place(0,0,5.1);page.wait_for_timeout(700)
    for i in range(45):
     if not f.evaluate('()=>__SLICE__.busy'):break
     page.keyboard.press('Space');page.wait_for_timeout(650)
    place(1.75,1.32,-2.2,3.14)
    f.wait_for_function('()=>!document.querySelector("#act").hidden&&document.querySelector("#act").innerText.includes("paw")',timeout=35000);grab('tree');key('e')
    for label in ['Right paw up','Left paw up','A diagonal cut','Gather it between your paws']:
     f.wait_for_function('t=>!document.querySelector("#act").hidden&&document.querySelector("#act").innerText.includes(t)',arg=label,timeout=45000);grab('step-'+label.split()[0]);key('e')
    f.wait_for_function('()=>__SLICE__.phase==="hold"',timeout=20000);grab('hold')
   elif name=='map-and-mobile':
    s=fixture('before','front',0,keys=[],base=22);s['now']['rooms']['before']={'called':1,'act':'ground'};f=enter(page,s)
    for i in range(45):
     if f.evaluate('()=>__SLICE__.spots?.some(s=>s.t==="Take your place")'):break
     page.keyboard.press('Space');page.wait_for_timeout(350)
    f.wait_for_function('()=>__SLICE__.spots?.some(s=>s.t==="Take your place")',timeout=30000);f.evaluate('()=>{let x=__SLICE__,s=x.spots.find(s=>s.t==="Take your place");x.me.place(s.x,0,s.z,0);x.rig.snap(x.me)}');page.wait_for_timeout(450);grab('take-place');res['map-css']=page.locator('#menu').evaluate('e=>({bg:getComputedStyle(e).backgroundColor,fg:getComputedStyle(e).color,opacity:getComputedStyle(e).opacity,rect:e.getBoundingClientRect().toJSON()})')
    # Run actual tap on prompt and sample dialogue positioning and text.
    f.locator('#act').tap();page.wait_for_timeout(1000);grab('ceremony')
    page.locator('#menu').tap();page.wait_for_timeout(400);shot('map')
    res['svg']=page.evaluate('()=>[...document.querySelectorAll("svg text")].filter(x=>x.getClientRects().length).slice(0,20).map(x=>({text:x.textContent,pointer:getComputedStyle(x).pointerEvents,rect:x.getBoundingClientRect().toJSON()}))')
    res['map-text']=page.locator('#next').inner_text()
   elif name=='graphics-loss':
    f=enter(page,save(29));res['before']=current(page);shot('before')
    res['lose']=f.evaluate('()=>{let g=__SLICE__.st.r.getContext(),e=g.getExtension("WEBGL_lose_context");if(!e)return false;e.loseContext();return true}')
    page.locator('#buttons button').filter(has_text='Retry this room').wait_for(state='visible',timeout=13000);shot('recovery')
    res['recovery_text']=page.locator('#why').inner_text();page.locator('#buttons button').filter(has_text='Retry this room').click();f=ready(page);shot('reopened')
    res['after']=current(page);res['restored']=f.evaluate('()=>!__SLICE__.st.r.getContext().isContextLost()');res['frames']=page.locator('#room iframe').count()
   elif name=='archives-casebook-save':
    s=fixture('archives','stair',1,keys=['before','rock','morning','street','hammer','gold'],base=29,room={'creek':True,'told':True,'scrap':True,'read':True,'met':['doye','notch','log','kaelen']});f=enter(page,s)
    res['prior']=current(page)['solved'];f.locator('#case').click();page.wait_for_timeout(350);grab('case-open')
    res['page']=f.locator('#pg').inner_text();res['overlay']=f.evaluate('()=>{let t=document.querySelector("#talk"),p=document.querySelector("#panel");t.classList.add("on");return {talk:getComputedStyle(t).opacity,panel:getComputedStyle(p).backgroundColor,panelZ:getComputedStyle(p).zIndex,talkZ:getComputedStyle(t).zIndex}}')
    f.locator('#fit').focus();page.keyboard.press('Enter');page.wait_for_timeout(350);grab('fit');res['immediate']=current(page)['solved'];res['fit_internal']=f.evaluate('()=>__SLICE__.S.fits')
    page.reload(wait_until='domcontentloaded');page.locator('#on').click();f=ready(page);res['resume']=current(page)['solved'];res['resume_fits']=f.evaluate('()=>__SLICE__.S.fits');grab('resumed')
   elif name=='map-label':
    s=fixture('street','portal',0,base=22);f=enter(page,s)
    page.locator('#menu').click();page.wait_for_timeout(300);shot('map');res['spots']=page.locator('[data-spot]').evaluate_all('xs=>xs.map(x=>({k:x.dataset.spot,t:x.textContent}))')
    target=page.locator('[data-spot] text').first
    res['clicked']=target.text_content();target.click();f=ready(page);res['destination']=current(page)['place'];grab('destination')
   elif name=='manor-lab-ingress':
    s=fixture('manor','servants',0,room={'honey':True,'searched':False,'leaves':False});f=enter(page,s)
    f.evaluate('()=>{const x=__SLICE__;x.S.away=true;x.S.q="turn";x.A.father.put(-3.7,0,-5.1,0)}');place(8.45,3.2,3.1,1.57);key('e');grab('locked')
    drag(900,300);grab('other-world');move(page,'w',1700);grab('through');res['inside']=f.evaluate('()=>__SLICE__.me.p.x>9.5')
    place(16.75,3.2,4.2,0);grab('pile-w2');drag(300,900);grab('pile-w1');key('e');page.wait_for_timeout(1700);grab('margin-note');res['searched']=current(page)['rooms']['manor'].get('searched')
   elif name=='archives-creek-casebook':
    s=fixture('archives','creek',1,base=29);f=enter(page,s);grab('creek-w2');res['doye-before']=f.evaluate('()=>Object.fromEntries(Object.entries(__SLICE__.A).filter(([k])=>k.includes("doye")).map(([k,a])=>[k,{on:a.on,here:a.here,p:a.p.toArray()}]))')
    drag(60,1220);grab('creek-w1');res['doye-after']=f.evaluate('()=>Object.fromEntries(Object.entries(__SLICE__.A).filter(([k])=>k.includes("doye")).map(([k,a])=>[k,{on:a.on,here:a.here,p:a.p.toArray()}]))')
    s=fixture('archives','stair',0,base=29);f=enter(page,s);grab('archives')
    f.evaluate('()=>{__SLICE__.S.met.add("creek");__SLICE__.S.met.add("f3");__SLICE__.S.met.add("f2");__SLICE__.S.met.add("b2")}')
    f.locator('#case').click();page.wait_for_timeout(500);grab('casebook')
    res['case-controls']=f.evaluate('()=>[...document.querySelectorAll("#panel button")].map(e=>({text:e.innerText,rect:e.getBoundingClientRect().toJSON(),disabled:e.disabled}))')
   else:
    s=fixture('street','servants',0,keys=['before','rock','morning'],base=12,room={'walk':{'out':1,'hort':True,'turnedOnce':True}});f=enter(page,s);grab('street-start');move(page,'w',1100);grab('street-moved')
    page.locator('#menu').click();page.locator('#quit').click();page.locator('#on').click();f=ready(page);grab('street-resume');res['distance']=mdist(res['street-moved']['p'],res['street-resume']['p']);move(page,'w',900);grab('street-resume-moved')
  except Exception as e:
   res['error']=str(e);traceback.print_exc()
   try:shot('failure')
   except:pass
  finally:
   (out/(name+'.json')).write_text(json.dumps(res,indent=2,ensure_ascii=False));print(name,'results',list(res), 'errors',res.get('errors'),res.get('error',''),flush=True);ctx.close()
 browser.close()
srv.shutdown()
