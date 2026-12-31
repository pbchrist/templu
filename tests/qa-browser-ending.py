"""Targeted final-scene regression from public Skip ahead. Actual mouse gestures directed with source geometry; not blind playtesting or a full Door 3 run. Requires Playwright Chromium. Set TEMPLU_RENDER_NODE for the GPU."""
import os
import json,math,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
out=Path('/tmp/templu-ending-kept-retest');out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--no-sandbox','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=gl-egl','--render-node-override='+os.environ.get('TEMPLU_RENDER_NODE','/dev/dri/renderD129'),'--enable-gpu-rasterization','--disable-gpu-vsync','--disable-dev-shm-usage'])
 for goal in ['kept','alone']:
  ctx=b.new_context(viewport={'width':1280,'height':800}); pg=ctx.new_page();pg.set_default_timeout(12000);errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
  result={'goal':goal,'method':'Public Skip ahead > The end; developer-directed real mouse gestures using geometry targets; no direct scene or ending state mutation.'}
  try:
   pg.goto(url,wait_until='domcontentloaded');pg.locator('#rooms summary').click();pg.locator('#rooms .list button').filter(has_text='The end').click()
   pg.wait_for_function('()=>{const f=document.querySelector("#room iframe");return f?.contentWindow?.__END__?.name==="dark"&&!document.querySelector("#veil").classList.contains("on")}',timeout=45000);r=pg.locator('#room iframe').element_handle().content_frame()
   pg.wait_for_timeout(11000)
   print('END_FRAME',goal,r.url,pg.evaluate('()=>Array.from(document.querySelectorAll("#room iframe")).map(f=>({src:f.src,end:!!f.contentWindow.__END__,title:f.title}))'),flush=True);lost=pg.evaluate('()=>document.querySelector("#room iframe").contentWindow.__END__.G.save.lost.map(x=>x.id)'); known=[x for x in ['ulro','leba','old1','syrass','doye','initiate','hort','old2','chartruel','acolyte','old3'] if x not in lost];n=len(known)+len(lost);result['targets']=n
   def drag(dx,dy):
    pg.mouse.move(640,400);pg.mouse.down();pg.mouse.move(640+dx,400+dy,steps=2);pg.mouse.up()
   def cam():
    return r.evaluate('''()=>{const c=window.__END__.st.cam,d=c.getWorldDirection(c.position.clone());return {p:c.position.toArray(),d:d.toArray(),card:document.querySelector("#card")?.innerText,hint:document.querySelector("#hint")?.innerText}}''')
   last_yaw=0;last_pitch=0;turned=False
   for i in range(n):
    yaw=-.24-i/n*math.pi*2;pitch=([.02,.46,-.4][i%3]+math.sin(i*2.3)*.05 if n>16 and i else math.sin(i*2.3+.4)*.24)
    drag((last_yaw-yaw)/.0038,(last_pitch-pitch)/.0034);last_yaw=yaw;last_pitch=pitch;pg.wait_for_timeout(1350)
    if math.hypot(*cam()['p'])>.1:turned=True;break
   pg.screenshot(path=str(out/(goal+'-search.png')))
   # If missing targets remain, allow built-in assist to call them forward.
   for i in range(18):
    st=cam()
    if math.hypot(*st['p'])>.1:turned=True;break
    pg.wait_for_timeout(1000)
   result['turned']=turned
   if turned:
    # Wait for the scripted turn, then rotate around the sleeping character.
    pg.wait_for_timeout(6500)
    for i in range(5):
     drag(210,0);pg.wait_for_timeout(350)
    pg.wait_for_timeout(6500)
    if goal=='alone':
     # Deliberately look away, repeatedly, to exercise the failure ending.
     for i in range(8):
      drag(300,100);pg.wait_for_timeout(1850)
    else:
     # Center camera on the character using camera geometry; actual pointer movements.
     center=None
     for i in range(42):
      st=cam();v=[-st['p'][0],0,-st['p'][2]]
      act=math.atan2(-st['d'][0],-st['d'][2]);want=math.atan2(-v[0],-v[2]);delta=(want-act+math.pi)%(2*math.pi)-math.pi
      pitch=math.asin(max(-1,min(1,st['d'][1])));
      if abs(delta)>.025 or abs(pitch)>.025:drag(max(-300,min(300,-delta/.0032)),max(-150,min(150,pitch/.003)))
      pg.wait_for_timeout(500)
      if r.get_by_text('Again',exact=True).count() or r.get_by_text('Look again',exact=True).count():break
    pg.wait_for_timeout(7000)
   result['final']=cam();result['again_button']=r.get_by_text('Again',exact=True).count();result['look_again_button']=r.get_by_text('Look again',exact=True).count()
   pg.screenshot(path=str(out/(goal+'-final.png')))
  except Exception as e:result['error']=str(e);pg.screenshot(path=str(out/(goal+'-error.png')))
  finally:
   result['errors']=errs;(out/(goal+'.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);ctx.close()
 b.close()
srv.shutdown()
