#!/usr/bin/env python3
import json, os, secrets, subprocess, sys, time, urllib.request, socket
from pathlib import Path
H = Path("/tmp/templu-phase1-harness")
ptok, otok = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
env = dict(os.environ)
env.update({"TEMPLU_PLAYER_TOKEN": ptok, "TEMPLU_OBSERVER_TOKEN": otok, "DRI_PRIME": "1",
            "VK_ICD_FILENAMES": "/usr/share/vulkan/icd.d/nvidia_icd.json"})
env.pop("DISPLAY", None)
def port_open(p):
    s = socket.socket(); s.settimeout(1)
    try:
        s.connect(("127.0.0.1", p)); return True
    except Exception:
        return False
    finally:
        s.close()
def call(port, surface, op, tok, body=None, timeout=60):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/{surface}/{op}", data=json.dumps(body or {}).encode(),
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
R = {"checks": {}}
log = open(H / "daemon-smoke.log", "w")
proc = subprocess.Popen([sys.executable, "-u", str(H / "tools/qa_harness/isolated_daemon.py"), "--mode", "playwright",
                         "--chrome-path", "/home/patrick/.local/bin/google-chrome",
                         "--gpu-vendor-json", "/usr/share/glvnd/egl_vendor.d/10_nvidia.json",
                         "--runs-dir", str(H / "runs")], env=env, stdout=log, stderr=subprocess.STDOUT, cwd=str(H))
try:
    for _ in range(60):
        if port_open(19881) and port_open(19882): break
        time.sleep(0.5)
    R["ports_up"] = {"19881": port_open(19881), "19882": port_open(19882)}
    R["legacy_19876_open_before"] = port_open(19876)
    c, h = call(19882, "observer", "new_session", otok, {"lore_background": "Begin", "run_tag": "phase1b-smoke"})
    R["new_session"] = {"code": c, "run_id": h.get("run_id")}
    c, g = call(19882, "observer", "goto", otok, {"url": "https://pbchrist.github.io/templu/", "sleep": 2})
    R["goto"] = {"code": c, "load_ms": g.get("load_ms")}
    time.sleep(3)
    player_responses = {}
    c, r1 = call(19881, "player", "screenshot", ptok, {"name": "smoke_title.png", "include_base64": True})
    player_responses["screenshot_title"] = (c, {k: v for k, v in r1.items() if k != "image_base64"})
    import base64
    (H / "smoke_title.png").write_bytes(base64.b64decode(r1.get("image_base64", ""))) if r1.get("image_base64") else None
    # Begin via human click (Begin button center ~ (640, 354) at 1280x800)
    c, r2 = call(19881, "player", "input", ptok, {"action": "click_xy", "x": 640, "y": 354})
    player_responses["click_begin"] = (c, r2)
    time.sleep(12)
    c, r3 = call(19881, "player", "input", ptok, {"action": "press", "key": "w", "hold_ms": 600})
    player_responses["press_w"] = (c, r3)
    c, r4 = call(19881, "player", "screenshot", ptok, {"name": "smoke_after_begin.png", "include_base64": True})
    player_responses["screenshot_after_begin"] = (c, {k: v for k, v in r4.items() if k != "image_base64"})
    if r4.get("image_base64"):
        (H / "smoke_after_begin.png").write_bytes(base64.b64decode(r4["image_base64"]))
    R["player_responses"] = player_responses
    forbidden = ["localStorage", "sessionStorage", "console", "pageerror", "source", "state", "fps", "dom", "html", "eval", "save", "nyandor"]
    leaks = []
    for name, (code, body) in player_responses.items():
        txt = json.dumps(body).lower()
        for f in forbidden:
            if f in txt: leaks.append((name, f))
        if code != 200: leaks.append((name, "status_" + str(code)))
    R["player_leaks"] = leaks
    R["checks"]["player_returns_only_allowed_fields"] = not leaks
    # adversarial player requests
    adv = {}
    for op in ["telemetry", "evaluate", "storage", "trace_log", "goto", "shutdown", "fps"]:
        adv[op] = call(19881, "player", op, ptok, {})[0]
    adv["observer_route_on_player_port"] = call(19881, "observer", "telemetry", otok, {})[0]
    adv["observer_token_on_player_port"] = call(19881, "player", "screenshot", otok, {})[0]
    adv["player_token_on_observer_port"] = call(19882, "observer", "telemetry", ptok, {})[0]
    R["adversarial_status"] = adv
    R["checks"]["adversarial_all_403"] = all(v == 403 for v in adv.values())
    c, tel = call(19882, "observer", "telemetry", otok, {})
    R["observer_telemetry"] = {"code": c, "keys": sorted(tel.keys()), "url": tel.get("url"),
        "console": tel.get("console"), "pageerror": tel.get("pageerror"), "http_error": tel.get("http_error"),
        "requestfailed": tel.get("requestfailed"), "frame_times_ms": tel.get("frame_times_ms"),
        "localStorage_keys": sorted((tel.get("localStorage") or {}).keys())}
    ft = tel.get("frame_times_ms") or {}
    R["checks"]["observer_telemetry_independent"] = c == 200 and "console" in tel and "frame_times_ms" in tel
    c, tr = call(19882, "observer", "trace_log", otok, {})
    R["trace_events"] = [t.get("event") for t in tr.get("traces", [])]
    R["security_audit_count"] = len(tr.get("security_audit", []))
    c, sd = call(19882, "observer", "shutdown", otok, {})
    R["shutdown"] = {"code": c, "body": sd}
except Exception:
    import traceback; R["exception"] = traceback.format_exc()
finally:
    try:
        proc.wait(timeout=20)
    except Exception:
        proc.terminate()
        try: proc.wait(timeout=10)
        except Exception: proc.kill()
    time.sleep(1)
    R["daemon_exit_code"] = proc.returncode
    R["ports_after"] = {str(p): ("OPEN" if port_open(p) else "CLOSED") for p in (19876, 19881, 19882)}
log.close()
R["daemon_log_tail"] = (H / "daemon-smoke.log").read_text()[-800:]
(H / "daemon_smoke_results.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
