
import os, sys, json, time, threading, traceback
from http.server import HTTPServer, BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright

PORT = 19876
SCREEN_DIR = "/home/patrick/.cache/templu-playtest/screens"
LOG_FILE = "/home/patrick/.cache/templu-playtest/console.log"
os.makedirs(SCREEN_DIR, exist_ok=True)
os.makedirs("/tmp/templu-playtest/screens", exist_ok=True)

def log_event(run_tag, kind, text):
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] [{run_tag}] [{kind}] {text}\n"
    with open(LOG_FILE, "a") as f:
        f.write(line)

class PlaytestController:
    def __init__(self):
        self.pw = sync_playwright().start()
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        env["__EGL_VENDOR_LIBRARY_FILENAMES"] = "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
        self.browser = self.pw.chromium.launch(
            executable_path="/home/patrick/.local/bin/google-chrome",
            headless=False,
            args=[
                "--headless=new",
                "--ignore-gpu-blocklist",
                "--use-gl=angle",
                "--use-angle=gl-egl",
                "--enable-gpu-rasterization",
                "--disable-gpu-vsync",
                "--no-sandbox",
            ],
            env=env,
        )
        self.ctx = None
        self.page = None
        self.run_tag = "init"
        self.events = []

    def new_session(self, run_tag, width=1280, height=800, device_scale_factor=1, is_mobile=False, has_touch=False, extra_css=None):
        if self.ctx:
            try: self.ctx.close()
            except: pass
        self.run_tag = run_tag
        self.events = []
        self.ctx = self.browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=device_scale_factor,
            is_mobile=is_mobile,
            has_touch=has_touch,
        )
        self.page = self.ctx.new_page()
        self.page.on("console", lambda m: self._on_console(m))
        self.page.on("pageerror", lambda e: self._on_error("pageerror", str(e)))
        self.page.on("requestfailed", lambda r: self._on_error("requestfailed", f"{r.method} {r.url} -> {r.failure}"))
        self.page.on("response", lambda r: self._on_error("http_error", f"{r.status} {r.url}") if r.status >= 400 else None)
        if extra_css:
            self.page.add_init_script(f"""
                window.addEventListener('DOMContentLoaded', () => {{
                    const s = document.createElement('style');
                    s.textContent = {json.dumps(extra_css)};
                    document.head.appendChild(s);
                }});
            """)
        return {"ok": True, "run_tag": run_tag, "viewport": [width, height]}

    def _on_console(self, m):
        t = m.type
        txt = m.text
        log_event(self.run_tag, f"console.{t}", txt)
        if t in ("error", "warning"):
            self.events.append({"kind": f"console.{t}", "text": txt})

    def _on_error(self, kind, txt):
        log_event(self.run_tag, kind, txt)
        self.events.append({"kind": kind, "text": txt})

    def state(self):
        if not self.page:
            return {"error": "no page"}
        url = self.page.url
        title = self.page.title()
        ui = self.page.evaluate("""() => {
            const visibleText = (document.body ? document.body.innerText : '').trim().slice(0, 2500);
            const buttons = Array.from(document.querySelectorAll('button, a, [role="button"], input'))
                .filter(el => {
                    const r = el.getBoundingClientRect();
                    const s = getComputedStyle(el);
                    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05;
                })
                .map(el => {
                    const r = el.getBoundingClientRect();
                    return {
                        tag: el.tagName.toLowerCase(),
                        id: el.id || undefined,
                        text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().slice(0, 100),
                        x: Math.round(r.x + r.width/2),
                        y: Math.round(r.y + r.height/2),
                        w: Math.round(r.width),
                        h: Math.round(r.height),
                    };
                });
            return { visibleText, buttons };
        }""")
        return {"url": url, "title": title, "ui": ui, "recent_errors": self.events[-10:]}

    def do(self, cmd):
        op = cmd.get("op")
        if op == "new_session":
            return self.new_session(
                cmd.get("run_tag", "run"),
                cmd.get("width", 1280),
                cmd.get("height", 800),
                cmd.get("device_scale_factor", 1),
                cmd.get("is_mobile", False),
                cmd.get("has_touch", False),
                cmd.get("extra_css"),
            )
        elif op == "goto":
            self.page.goto(cmd["url"], wait_until=cmd.get("wait", "networkidle"), timeout=30000)
            time.sleep(cmd.get("sleep", 1.0))
            return self.state()
        elif op == "screenshot":
            name = cmd["name"]
            path = os.path.join(SCREEN_DIR, name)
            self.page.screenshot(path=path)
            return {"path": path, **self.state()}
        elif op == "click_text":
            txt = cmd["text"]
            exact = cmd.get("exact", False)
            loc = self.page.get_by_text(txt, exact=exact).first
            loc.click(timeout=10000)
            time.sleep(cmd.get("sleep", 0.6))
            return self.state()
        elif op == "click_xy":
            x, y = cmd["x"], cmd["y"]
            self.page.mouse.click(x, y)
            time.sleep(cmd.get("sleep", 0.4))
            return self.state()
        elif op == "press":
            key = cmd["key"]
            hold = cmd.get("hold_ms", 0)
            if hold > 0:
                self.page.keyboard.down(key)
                time.sleep(hold / 1000.0)
                self.page.keyboard.up(key)
            else:
                self.page.keyboard.press(key)
            time.sleep(cmd.get("sleep", 0.3))
            return self.state()
        elif op == "keys_seq":
            for step in cmd["steps"]:
                if "key" in step:
                    hold = step.get("hold_ms", 0)
                    if hold > 0:
                        self.page.keyboard.down(step["key"])
                        time.sleep(hold / 1000.0)
                        self.page.keyboard.up(step["key"])
                    else:
                        self.page.keyboard.press(step["key"])
                elif "drag" in step:
                    x1, y1, x2, y2 = step["drag"]
                    steps_n = step.get("steps", 12)
                    self.page.mouse.move(x1, y1)
                    self.page.mouse.down()
                    self.page.mouse.move(x2, y2, steps=steps_n)
                    self.page.mouse.up()
                elif "click_xy" in step:
                    self.page.mouse.click(step["click_xy"][0], step["click_xy"][1])
                elif "click_text" in step:
                    self.page.get_by_text(step["click_text"]).first.click(timeout=5000)
                elif "wait_ms" in step:
                    time.sleep(step["wait_ms"] / 1000.0)
                time.sleep(step.get("after_ms", 80) / 1000.0)
            return self.state()
        elif op == "hold_drag":
            key = cmd["key"]
            x1, y1, x2, y2 = cmd["x1"], cmd["y1"], cmd["x2"], cmd["y2"]
            self.page.keyboard.down(key)
            time.sleep(cmd.get("pre_ms", 400) / 1000.0)
            self.page.mouse.move(x1, y1)
            self.page.mouse.down()
            self.page.mouse.move(x2, y2, steps=cmd.get("steps", 25))
            time.sleep(cmd.get("hold_end_ms", 300) / 1000.0)
            self.page.mouse.up()
            self.page.keyboard.up(key)
            time.sleep(cmd.get("sleep", 0.5))
            return self.state()
        elif op == "set_storage":
            k, v = cmd["key"], cmd["value"]
            self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [k, v])
            return {"ok": True}
        elif op == "drag":
            x1, y1, x2, y2 = cmd["x1"], cmd["y1"], cmd["x2"], cmd["y2"]
            self.page.mouse.move(x1, y1)
            self.page.mouse.down()
            self.page.mouse.move(x2, y2, steps=cmd.get("steps", 15))
            self.page.mouse.up()
            time.sleep(cmd.get("sleep", 0.3))
            return self.state()
        elif op == "fps":
            return self.page.evaluate("""() => new Promise(resolve => {
                let frames = 0;
                const start = performance.now();
                function tick() {
                    frames++;
                    const elapsed = performance.now() - start;
                    if (elapsed >= 1000) resolve({ frames, elapsedMs: Math.round(elapsed), fps: +(frames*1000/elapsed).toFixed(2) });
                    else requestAnimationFrame(tick);
                }
                requestAnimationFrame(tick);
            })""")
        elif op == "storage":
            return self.page.evaluate("() => ({ ls: {...localStorage}, ss: {...sessionStorage} })")
        elif op == "state":
            return self.state()
        elif op == "shutdown":
            if self.ctx:
                try: self.ctx.close()
                except: pass
            try: self.browser.close()
            except: pass
            try: self.pw.stop()
            except: pass
            threading.Thread(target=lambda: (time.sleep(0.2), os._exit(0)), daemon=True).start()
            return {"ok": True, "shutdown": True}
        else:
            return {"error": f"unknown op {op}"}

ctrl = PlaytestController()

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            out = ctrl.do(body)
            self.send_response(200)
        except Exception as e:
            out = {"error": str(e), "trace": traceback.format_exc()}
            self.send_response(500)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(out).encode("utf-8"))
    def log_message(self, format, *args):
        pass

print("PlaytestController ready on 127.0.0.1:18765", flush=True)
HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

