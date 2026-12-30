import io
import json
import os
import random
import shutil
import tempfile
import unittest
import urllib.request
import urllib.error
from pathlib import Path

from PIL import Image, ImageDraw
from tools.qa_harness.visual_motor import Drive, Landmark, drive, thumbnail
from tools.qa_harness.isolated_daemon import DualSurfaceDaemon, IsolatedPlaytestController, MockBrowserBackend

def png(image):
    b=io.BytesIO(); image.save(b,format="PNG"); return b.getvalue()

def texture():
    r=random.Random(41)
    return Image.frombytes("L",(160,100),bytes(r.randrange(256) for _ in range(160*100)))

class VirtualClock:
    def __init__(self): self.t=0
    def __call__(self): return self.t
    def wait(self,s): self.t+=s

class Tests(unittest.TestCase):
    def run_frames(self, frames, body, fail=False):
        clock=VirtualClock(); held=set(); count=0
        def capture():
            nonlocal count
            count+=1; clock.wait(.025)
            if fail and count==3: raise RuntimeError("capture error")
            return png(frames[min(count-1,len(frames)-1)])
        def down(k): held.add(k)
        def up(k): held.remove(k)
        try:
            return drive(Drive.parse(body),capture,down,up,clock.wait,clock)
        finally:
            self.assertEqual(held,set())

    def test_stall(self):
        x=texture()
        r=self.run_frames([x],{"keys":["w"],"duration_ms":3000})
        self.assertEqual(r["reason"],"possible_stall")
        self.assertLess(r["motion_ms"],1000)
        self.assertGreater(r["sample_count"],3)

    def test_scene(self):
        r=self.run_frames([Image.new("L",(160,100),0),Image.new("L",(160,100),255)],{"keys":["w"]})
        self.assertEqual(r["reason"],"scene_change")

    def test_high_contrast_translation_not_scene_cut(self):
        from PIL import ImageChops
        x=texture()
        frames=[ImageChops.offset(x,i*7,0) for i in range(10)]
        r=self.run_frames(frames,{"keys":["w"],"duration_ms":650})
        self.assertEqual(r["reason"],"duration")

    def test_watch(self):
        x=Image.new("L",(160,100),20); y=x.copy()
        ImageDraw.Draw(y).rectangle((15,10,70,30),fill=200)
        r=self.run_frames([x,y],{"keys":["w"],"watch":[.1,.1,.4,.3]})
        self.assertEqual(r["reason"],"watch_change")

    def test_capture_failure_releases_keys(self):
        with self.assertRaises(RuntimeError):
            self.run_frames([texture()],{"keys":["w","d"]},fail=True)

    def test_report_does_not_fake_human_parity(self):
        from tools.qa_harness.motor_report import report
        r=report([{"event":"player_motor","inference_think_ms":500,
                   "motor":{"sample_gaps_ms":[140]*30,"motion_ms":4200,"wall_ms":4500,
                            "reason":"duration","keys_released":True}}])
        self.assertEqual(r["candidate_latency_gate"],"pass")
        self.assertFalse(r["human_like_navigation_verified"])
        self.assertEqual(r["sample_gap_p95_ms"],140)

    def test_capture_latency_stops(self):
        clock=VirtualClock(); held=set()
        def capture():
            clock.wait(.55)
            return png(texture())
        r=drive(Drive.parse({"keys":["w"],"duration_ms":2500}),capture,held.add,held.remove,clock.wait,clock)
        self.assertEqual(r["reason"],"capture_slow")
        self.assertFalse(held)

    def test_bad_payload(self):
        for b in ({"keys":["F12"]},{"keys":["w"],"duration_ms":99999},
                  {"keys":["w"],"url":"secret"}, {"keys":["w"],"watch":[0,0,1,float("nan")]},
                  {"keys":["w","s"]}, {"keys":["w"],"landmark":[.3,.3,.5,.5],"steer":["w","d"]}):
            with self.assertRaises(ValueError): Drive.parse(b)

    def test_landmark(self):
        x=texture(); target=Landmark(x,(.30,.30,.45,.50))
        y=Image.new("L",x.size,80)
        y.paste(x,(12,0))
        p=target.locate(y)
        self.assertIsNotNone(p)
        self.assertAlmostEqual(p[0],.45,delta=.025)
        self.assertIsNone(target.locate(Image.new("L",x.size,80)))

    def test_motor_steering_and_release(self):
        x=Image.new("L",(160,100),80); x.paste(texture().crop((19,30,43,50)),(19,30)); y=Image.new("L",x.size,80); y.paste(x,(10,0))
        clock=VirtualClock(); events=[]; i=0
        def capture():
            nonlocal i
            i+=1; clock.wait(.025)
            return png(x if i==1 else y)
        result=drive(Drive.parse({"keys":["w"],"landmark":[.12,.30,.27,.50],
                                  "steer":["a","d"],"duration_ms":500}),
                     capture,lambda k: events.append(("down",k)),lambda k: events.append(("up",k)),clock.wait,clock)
        self.assertIn(("down","a"),events)
        self.assertIn(("up","a"),events)
        self.assertIn(("up","w"),events)
        self.assertTrue(result["keys_released"])

    def test_http_boundary_and_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            backend=MockBrowserBackend(); ctrl=IsolatedPlaytestController(backend,Path(td))
            server=DualSurfaceDaemon(ctrl,player_port=0,observer_port=0); server.start()
            def post(port,token,op,body):
                req=urllib.request.Request(f"http://127.0.0.1:{port}/{op}",json.dumps(body).encode(),
                                           {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
                try:
                    with urllib.request.urlopen(req,timeout=8) as r: return r.status,json.load(r)
                except urllib.error.HTTPError as e: return e.code,json.load(e)
            try:
                self.assertEqual(post(server.observer_port,ctrl.observer_token,"observer/new_session",{})[0],200)
                self.assertEqual(post(server.player_port,ctrl.observer_token,"player/motor",{"keys":["w"]})[0],403)
                self.assertEqual(post(server.observer_port,ctrl.observer_token,"observer/motor",{"keys":["w"]})[0],403)
                self.assertEqual(post(server.player_port,ctrl.player_token,"player/motor",{"keys":["w"],"eval":"x"})[0],400)
                code, out=post(server.player_port,ctrl.player_token,"player/motor",{"keys":["w"],"duration_ms":1600,"include_base64":True})
                self.assertEqual(code,200,out)
                self.assertEqual(out["reason"],"possible_stall")
                self.assertTrue(out["keys_released"])
                for pos in ("first","final"): self.assertTrue(Path(out["evidence"][pos]["path"]).is_file())
                self.assertIn("image_base64",out["evidence"]["final"])
                self.assertNotIn("localStorage",out)
                self.assertNotIn("frame_times_ms",out)
                self.assertEqual(ctrl.trace_entries[-1]["event"],"player_motor")
                self.assertEqual(backend.input_history[-1]["action"],"key_up")
            finally: server.stop()

    @unittest.skipUnless(os.getenv("TEMPLU_TEST_CHROMIUM"),"set TEMPLU_TEST_CHROMIUM to a Chromium executable")
    def test_real_browser_fixture(self):
        from playwright.sync_api import sync_playwright
        # A local synthetic animated canvas, no game state available to motor.
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=None if os.environ["TEMPLU_TEST_CHROMIUM"]=="auto" else os.environ["TEMPLU_TEST_CHROMIUM"],headless=True,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":800,"height":500})
            page.set_content("""<canvas width=800 height=500></canvas><script>
            const c=document.querySelector('canvas').getContext('2d'); let held=false,x=0;
            addEventListener('keydown',e=>{if(e.key==='w')held=true});
            addEventListener('keyup',e=>{if(e.key==='w')held=false});
            function draw(){if(held)x+=3;c.fillStyle='#446688';c.fillRect(0,0,800,500);
            for(let i=0;i<40;i++)for(let j=0;j<25;j++){c.fillStyle=(i+j)%2?'#ccaa77':'#335522';c.fillRect(i*24+x%48-48,j*24,18,18)}
            // Non-periodic marker so a 48px wrap cannot make first and final frames identical.
            c.fillStyle='#ffffff';c.fillRect(12+(x%760),12,16,16);requestAnimationFrame(draw)}draw();
            </script>""")
            try:
                r=drive(Drive.parse({"keys":["w"],"duration_ms":1300,"sample_ms":125}),
                        lambda:page.screenshot(timeout=650),page.keyboard.down,page.keyboard.up,
                        lambda sec:page.wait_for_timeout(sec*1000))
                print("REAL_BROWSER_FIXTURE",json.dumps({k:v for k,v in r.items() if k not in ("first_raw","final_raw","samples")}))
                self.assertEqual(r["reason"],"duration")
                self.assertGreaterEqual(r["sample_count"],4)
                self.assertTrue(r["keys_released"])
                self.assertNotEqual(r["first_raw"],r["final_raw"])
            finally: browser.close()


    def test_sample_capture_used_for_loop_and_png_for_evidence(self):
        from PIL import ImageChops
        clock = VirtualClock()
        held = set()
        evidence_calls = 0
        sample_calls = 0
        base = texture()
        def evidence_capture():
            nonlocal evidence_calls
            evidence_calls += 1
            clock.wait(0.05)
            return png(base)
        def sample_capture():
            nonlocal sample_calls
            sample_calls += 1
            clock.wait(0.015)
            buf = io.BytesIO()
            ImageChops.offset(base, sample_calls * 7, 0).save(buf, format="JPEG", quality=50)
            return buf.getvalue()
        r = drive(
            Drive.parse({"keys": ["w"], "duration_ms": 600, "sample_ms": 125}),
            evidence_capture,
            lambda k: held.add(k),
            lambda k: held.remove(k),
            clock.wait,
            clock,
            sample_capture=sample_capture,
        )
        self.assertEqual(held, set())
        self.assertEqual(evidence_calls, 2)
        self.assertGreaterEqual(sample_calls, 4)
        self.assertTrue(r["first_raw"].startswith(b"\x89PNG"))
        self.assertTrue(r["final_raw"].startswith(b"\x89PNG"))

if __name__=="__main__": unittest.main()
