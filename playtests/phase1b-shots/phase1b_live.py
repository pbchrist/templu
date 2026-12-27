#!/usr/bin/env python3
"""Phase 1B live 3D verification of the merged ?qa=1 manual QA reporter.
One headless Chrome instance, pinned to RTX 4060 Ti via DRI_PRIME=1 + ANGLE Vulkan.
Fresh browser context (clean localStorage/IndexedDB). No Skip ahead, no debug warps."""
import base64, io, json, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageStat

ROOT = Path("/tmp/templu-phase1-harness")
SHOTS = Path("/home/patrick/templu-phase1b-shots")
SHOTS.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "phase1b-out"; OUT.mkdir(exist_ok=True)
BASE = "https://pbchrist.github.io/templu/"
QA = BASE + "?qa=1"
R = {"checks": {}, "notes": {}, "errors": [], "shots": {}}

def stats(png_bytes):
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    st = ImageStat.Stat(im)
    colors = im.getcolors(maxcolors=1_000_000)
    return {"size": list(im.size), "mean": [round(v, 1) for v in st.mean],
            "stddev": [round(v, 1) for v in st.stddev], "unique_colors": len(colors) if colors else ">1M"}

def shot(page, name):
    p = SHOTS / name
    data = page.screenshot(path=str(p))
    R["shots"][name] = stats(data)
    return p

def renderer(page):
    return page.evaluate("""() => { const c=document.createElement('canvas'); const gl=c.getContext('webgl2')||c.getContext('webgl');
      const e=gl && gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; }""")

def enter_3d(page):
    page.get_by_role("button", name="Begin", exact=True).click(no_wait_after=True)
    # wait for the fade-in of the 3D scene (rooms/before) to finish
    print("PROGRESS 37: # wait for the fade-in of the 3D scene (rooms/before) to finish", flush=True)
    for _ in range(30):
        time.sleep(1.0)
        s = stats(page.screenshot())
        if max(s["mean"]) > 40:
            break
    time.sleep(2.0)

env = dict(os.environ); env.pop("DISPLAY", None)
env.update({"DRI_PRIME": "1", "VK_ICD_FILENAMES": "/usr/share/vulkan/icd.d/nvidia_icd.json",
            "__EGL_VENDOR_LIBRARY_FILENAMES": "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"})
pw = sync_playwright().start(); browser = None
try:
    browser = pw.chromium.launch(executable_path="/home/patrick/.local/bin/google-chrome", headless=False,
        args=["--headless=new", "--ignore-gpu-blocklist", "--use-gl=angle", "--use-angle=vulkan",
              "--enable-features=Vulkan", "--disable-vulkan-surface", "--enable-gpu-rasterization", "--auto-accept-this-tab-capture", "--no-sandbox"], env=env)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    ctx.set_default_timeout(15000)
    page = ctx.new_page()
    console, net = [], []
    page.on("console", lambda m: console.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: R["errors"].append(str(e)))
    page.on("response", lambda r: net.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.on("requestfailed", lambda r: net.append(f"FAILED {r.url} {r.failure}"))

    # 1. Normal URL: no QA chrome, enter 3D
    print("PROGRESS 61: # 1. Normal URL: no QA chrome, enter 3D", flush=True)
    page.goto(BASE, wait_until="networkidle", timeout=45000); time.sleep(1.5)
    R["gpu_renderer"] = renderer(page)
    n_title = page.locator("#templu-qa-root").count()
    shot(page, "p1b_01_normal_title.png")
    save_fresh = page.evaluate("() => JSON.stringify({...localStorage})")
    enter_3d(page)
    n_3d = page.locator("#templu-qa-root").count()
    qa_text = page.get_by_text("Report a problem").count()
    shot(page, "p1b_02_normal_3d.png")
    R["checks"]["normal_url_no_qa_chrome"] = (n_title == 0 and n_3d == 0 and qa_text == 0)
    R["notes"]["normal_url_counts"] = {"root_title": n_title, "root_3d": n_3d, "report_text": qa_text}
    R["notes"]["normal_frames"] = [f.url for f in page.frames]
    save_normal_3d = page.evaluate("() => localStorage.getItem('nyandor-game')")

    # fresh context for the ?qa=1 run
    print("PROGRESS 76: # fresh context for the ?qa=1 run", flush=True)
    ctx.close()
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    ctx.set_default_timeout(15000)
    page = ctx.new_page()
    page.on("console", lambda m: console.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: R["errors"].append(str(e)))
    page.on("response", lambda r: net.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.on("requestfailed", lambda r: net.append(f"FAILED {r.url} {r.failure}"))

    # 2. ?qa=1 inside the actual 3D scene
    print("PROGRESS 85: # 2. ?qa=1 inside the actual 3D scene", flush=True)
    page.goto(QA, wait_until="networkidle", timeout=45000); time.sleep(1.5)
    shot(page, "p1b_03_qa_title.png")
    enter_3d(page)
    ui = page.locator("#templu-qa-root")
    launch_visible = ui.get_by_role("button", name="Report a problem").is_visible()
    shot(page, "p1b_04_qa_3d_reporter_button.png")
    R["checks"]["qa_reporter_in_3d_scene"] = ui.count() == 1 and launch_visible and any("rooms/" in f.url for f in page.frames)
    R["notes"]["qa_frames"] = [f.url for f in page.frames]
    save_before = page.evaluate("() => localStorage.getItem('nyandor-game')")
    ls_before = page.evaluate("() => JSON.stringify({...localStorage})")
    R["notes"]["save_before_reporter"] = save_before

    # focus baseline: click canvas area so game has focus
    print("PROGRESS 98: # focus baseline: click canvas area so game has focus", flush=True)
    page.mouse.click(640, 500); time.sleep(0.3)
    focus_before = page.evaluate("() => { const a=document.activeElement; return a ? (a.tagName + '#' + a.id + (a.closest && a.closest('#templu-qa-root') ? ' [qa]' : '')) : null }")

    ui.get_by_role("button", name="Report a problem").click(no_wait_after=True)
    ui.locator("#panel").wait_for(state="visible")
    shot(page, "p1b_05_qa_panel_open_3d.png")

    # 3a. Capture game tab (real path; headless auto-accepts this tab via --auto-accept-this-tab-capture)
    print("PROGRESS 106: # 3a. Capture game tab (real path; headless auto-accepts this tab via ", flush=True)
    ui.get_by_role("button", name="Capture game tab").click(no_wait_after=True)
    cap_status = ""
    for _ in range(20):
        time.sleep(0.5)
        cap_status = ui.locator("#status").text_content() or ""
        if "ready" in cap_status.lower() or "unavailable" in cap_status.lower():
            break
    R["notes"]["capture_status_text"] = cap_status
    csrc = ui.locator("#image").get_attribute("src") or ""
    cap_bytes = base64.b64decode(csrc.split(",", 1)[1]) if csrc.startswith("data:") else b""
    R["notes"]["captured_image"] = stats(cap_bytes) if cap_bytes else None
    shot(page, "p1b_06_capture_game_tab_result.png")
    R["checks"]["capture_game_tab_works_nonblank"] = "ready" in cap_status.lower() and bool(cap_bytes) and R["notes"]["captured_image"]["unique_colors"] > 1000 and ui.locator("#image").is_visible()
    if cap_bytes:
        (OUT / "captured_tab.jpg").write_bytes(cap_bytes)

    # Capture permission cancellation (simulated: getDisplayMedia rejects with NotAllowedError, as when a user clicks Cancel)
    print("PROGRESS 123: # Capture permission cancellation (simulated: getDisplayMedia rejects ", flush=True)
    ui.get_by_role("button", name="New screenshot").click(no_wait_after=True)
    page.evaluate("""() => { window.__origGDM = navigator.mediaDevices.getDisplayMedia.bind(navigator.mediaDevices);
        navigator.mediaDevices.getDisplayMedia = () => Promise.reject(new DOMException('Permission denied by user', 'NotAllowedError')); }""")
    ui.get_by_role("button", name="Capture game tab").click(no_wait_after=True)
    time.sleep(1.5)
    cancel_status = ui.locator("#status").text_content() or ""
    panel_back = ui.locator("#panel").is_visible()
    R["notes"]["capture_cancel_status_text"] = cancel_status
    R["notes"]["panel_visible_after_cancel"] = panel_back
    shot(page, "p1b_06b_capture_cancel_fallback.png")
    R["checks"]["capture_cancel_handled_fallback_offered"] = panel_back and "unavailable" in cancel_status.lower() and ("upload" in cancel_status.lower() or "paste" in cancel_status.lower())
    page.evaluate("() => { navigator.mediaDevices.getDisplayMedia = window.__origGDM; }")

    # 3b. Upload fallback with a real 3D frame
    print("PROGRESS 137: # 3b. Upload fallback with a real 3D frame", flush=True)
    live = OUT / "live_3d_frame.png"
    # close panel momentarily? upload input is in panel; take frame of game by screenshot of page
    print("PROGRESS 139: # close panel momentarily? upload input is in panel; take frame of gam", flush=True)
    live = OUT / "captured_tab.jpg" if (OUT / "captured_tab.jpg").exists() else live
    if live.name != "captured_tab.jpg":
        page.screenshot(path=str(live))
    R["notes"]["status_before_upload"] = ui.locator("#status").text_content()
    R["notes"]["panel_visible_before_upload"] = ui.locator("#panel").is_visible()
    R["notes"]["file_input_count"] = ui.locator("#file").count()
    ui.locator("#file").set_input_files(str(live))
    img = ui.locator("#image")
    for _ in range(20):
        time.sleep(0.5)
        if img.is_visible():
            break
    R["notes"]["status_after_upload"] = ui.locator("#status").text_content()
    shot(page, "p1b_07a_after_upload_attempt.png")
    assert img.is_visible(), "uploaded image not visible"; img.scroll_into_view_if_needed()
    src = img.get_attribute("src") or ""
    frozen = base64.b64decode(src.split(",", 1)[1]) if src.startswith("data:") else b""
    R["notes"]["uploaded_frozen_image"] = stats(frozen) if frozen else None
    box1 = img.bounding_box()
    R["checks"]["upload_screenshot_nonblank"] = bool(frozen) and R["notes"]["uploaded_frozen_image"]["unique_colors"] != 1 and max(R["notes"]["uploaded_frozen_image"]["stddev"]) > 5
    shot(page, "p1b_07_uploaded_screenshot_in_panel.png")

    # 3c. Paste fallback (clipboard image paste event)
    print("PROGRESS 162: # 3c. Paste fallback (clipboard image paste event)", flush=True)
    frame_b64 = base64.b64encode(live.read_bytes()).decode()
    ui.get_by_role("button", name="New screenshot").click(no_wait_after=True)
    pasted = page.evaluate("""async (b64) => {
        const bin = atob(b64); const arr = new Uint8Array(bin.length); for (let i=0;i<bin.length;i++) arr[i]=bin.charCodeAt(i);
        const dt = new DataTransfer(); dt.items.add(new File([arr], 'paste.png', {type:'image/png'}));
        const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
        window.dispatchEvent(ev); return true; }""", frame_b64)
    time.sleep(1.0)
    paste_status = ui.locator("#status").text_content() or ""
    R["notes"]["paste_status_text"] = paste_status
    R["checks"]["paste_fallback_works"] = img.is_visible() and "ready" in paste_status.lower()

    # 4. Pin 1 at desktop
    print("PROGRESS 175: # 4. Pin 1 at desktop", flush=True)
    img.scroll_into_view_if_needed(); box1 = img.bounding_box()
    page.mouse.click(box1["x"] + box1["width"] * 0.30, box1["y"] + box1["height"] * 0.40)
    R["notes"]["coords_after_pin1"] = ui.locator("#coords").text_content()
    ui.locator("#note").fill("Phase 1B live smoke pin 1 (synthetic test, not a game defect): desktop pin placement")
    ui.locator("#category").select_option("Visual / clipping")
    ui.locator("#severity").select_option("Minor")
    ui.get_by_role("button", name="Save QA ticket").click(no_wait_after=True)
    ui.get_by_text("QA-001 saved.", exact=False).wait_for(timeout=5000)
    pins_after_1 = ui.locator(".pin:not(.draft)").count()
    shot(page, "p1b_08_pin1_desktop.png")

    # resize to Android Chrome width
    print("PROGRESS 187: # resize to Android Chrome width", flush=True)
    page.set_viewport_size({"width": 412, "height": 915}); time.sleep(0.6)
    dims = ui.locator("#panel").evaluate("e => ({ width: e.clientWidth, scroll: e.scrollWidth, docScroll: document.documentElement.scrollWidth, inner: innerWidth })")
    R["notes"]["mobile_dims"] = dims
    R["checks"]["mobile_no_horizontal_overflow"] = dims["scroll"] <= dims["width"] + 1 and dims["docScroll"] <= dims["inner"] + 1
    img.scroll_into_view_if_needed(); box2 = img.bounding_box()
    # record pin1 rendered position relative to image on mobile
    print("PROGRESS 193: # record pin1 rendered position relative to image on mobile", flush=True)
    def pin_rel():
        return page.evaluate("""() => { const im=document.querySelector('#templu-qa-root #image').getBoundingClientRect();
          return [...document.querySelectorAll('#templu-qa-root .pin:not(.draft)')].map(p => { const r=p.getBoundingClientRect();
            return [ +(((r.left+r.width/2)-im.left)/im.width).toFixed(3), +(((r.top+r.height/2)-im.top)/im.height).toFixed(3) ]; }); }""")
    R["notes"]["pins_rel_mobile_before_pin2"] = pin_rel()
    shot(page, "p1b_09_mobile_412_pin1.png")
    page.mouse.click(box2["x"] + box2["width"] * 0.70, box2["y"] + box2["height"] * 0.60)
    R["notes"]["coords_after_pin2"] = ui.locator("#coords").text_content()
    ui.locator("#note").fill("Phase 1B live smoke pin 2 (synthetic test, not a game defect): mobile-width pin placement")
    ui.locator("#category").select_option("Navigation / collision")
    ui.locator("#severity").select_option("Major")
    ui.get_by_role("button", name="Save QA ticket").click(no_wait_after=True)
    ui.get_by_text("QA-002 saved.", exact=False).wait_for(timeout=5000)
    pins_after_2 = ui.locator(".pin:not(.draft)").count()
    R["notes"]["pins_rel_mobile_after_pin2"] = pin_rel()
    shot(page, "p1b_10_mobile_412_two_pins.png")

    page.set_viewport_size({"width": 1280, "height": 800}); time.sleep(0.6)
    img.scroll_into_view_if_needed()
    R["notes"]["pins_rel_desktop_after_resize_back"] = pin_rel()
    shot(page, "p1b_11_desktop_two_pins_after_resize.png")
    R["checks"]["two_pins_saved"] = pins_after_1 == 1 and pins_after_2 == 2

    # queue listing shows room/location
    print("PROGRESS 217: # queue listing shows room/location", flush=True)
    R["notes"]["queue_text"] = ui.locator("#queue").inner_text()

    # 6. Export JSON
    print("PROGRESS 220: # 6. Export JSON", flush=True)
    with page.expect_download() as dl_info:
        ui.get_by_role("button", name="Export JSON").click(no_wait_after=True)
    export_path = OUT / "templu-qa-phase1b-export.json"
    dl_info.value.save_as(str(export_path))
    ex = json.loads(export_path.read_text())
    R["notes"]["export_schema"] = ex.get("schema"); R["notes"]["export_ticket_count"] = len(ex.get("tickets", []))
    tks = ex.get("tickets", [])
    ok_pts = len(tks) == 2 and abs(tks[0]["point"]["x"] - 0.30) < 0.04 and abs(tks[0]["point"]["y"] - 0.40) < 0.04 \
        and abs(tks[1]["point"]["x"] - 0.70) < 0.04 and abs(tks[1]["point"]["y"] - 0.60) < 0.04
    imgs_ok = all(t["screenshot"]["data"].startswith("data:image/") for t in tks)
    R["notes"]["export_points"] = [t["point"] for t in tks]
    R["notes"]["export_tickets_summary"] = [{k: t.get(k) for k in ("ticket_id", "severity", "category", "note", "status")} | {"context": t.get("context"), "point": t.get("point"), "pixel": t.get("pixel")} for t in tks]
    R["checks"]["export_json_valid_nonempty"] = ex.get("schema") == "templu.qa.v1" and len(tks) == 2 and imgs_ok
    R["checks"]["pin_coordinates_mapped_across_resize"] = ok_pts
    # pin render positions should stay near the normalized points after resize back
    print("PROGRESS 235: # pin render positions should stay near the normalized points after re", flush=True)
    rel = R["notes"]["pins_rel_desktop_after_resize_back"]
    R["checks"]["pin_render_positions_stable_after_resize"] = len(rel) == 2 and abs(rel[0][0]-tks[0]["point"]["x"]) < 0.03 and abs(rel[1][0]-tks[1]["point"]["x"]) < 0.03

    # 7. Back to game restores focus
    print("PROGRESS 239: # 7. Back to game restores focus", flush=True)
    ui.get_by_role("button", name="Back to game").click(no_wait_after=True)
    ui.locator("#panel").wait_for(state="hidden"); time.sleep(0.5)
    focus_after = page.evaluate("() => { const a=document.activeElement; return a ? (a.tagName + '#' + a.id + (a.closest && a.closest('#templu-qa-root') ? ' [qa]' : '')) : null }")
    R["notes"]["focus_before_open"] = focus_before; R["notes"]["focus_after_back"] = focus_after
    # keyboard reaches the game: press a movement key and confirm no reporter field changes / panel stays hidden
    print("PROGRESS 244: # keyboard reaches the game: press a movement key and confirm no repor", flush=True)
    page.keyboard.press("w"); time.sleep(0.8)
    shot(page, "p1b_12_back_to_game_3d.png")
    R["checks"]["back_to_game_hides_panel"] = ui.locator("#panel").is_hidden()
    R["checks"]["back_to_game_focus_not_in_reporter"] = "[qa]" not in (focus_after or "") or (focus_after or "").startswith("BUTTON#launch")
    R["checks"]["back_to_game_focus_on_game"] = (focus_after or "").startswith("IFRAME") or focus_after == focus_before

    # 8. IndexedDB persistence across reload
    print("PROGRESS 251: # 8. IndexedDB persistence across reload", flush=True)
    page.reload(wait_until="networkidle", timeout=45000); time.sleep(1.5)
    enter_3d_needed = page.get_by_role("button", name="Begin", exact=True).is_visible()
    R["notes"]["after_reload_title_shown"] = enter_3d_needed
    if enter_3d_needed:
        # a save exists -> title may show continue; try Begin anyway
        try:
            enter_3d(page)
        except Exception as e:
            R["notes"]["reload_begin_error"] = str(e)
    shot(page, "p1b_13_after_reload_3d.png")
    ui.get_by_role("button", name="Report a problem").click(no_wait_after=True)
    ui.locator("#panel").wait_for(state="visible")
    time.sleep(0.8)
    count_text = ui.locator("#count").text_content()
    R["notes"]["queue_count_after_reload"] = count_text
    R["notes"]["queue_text_after_reload"] = ui.locator("#queue").inner_text()
    idb = page.evaluate("""async () => { const dbs = await indexedDB.databases(); return dbs.map(d => d.name + '@' + d.version); }""")
    R["notes"]["indexeddb_databases"] = idb
    shot(page, "p1b_14_queue_persisted_after_reload.png")
    R["checks"]["indexeddb_persistence_across_reload"] = "(2)" in (count_text or "")

    # re-export after reload to confirm annotations identical
    print("PROGRESS 273: # re-export after reload to confirm annotations identical", flush=True)
    with page.expect_download() as dl2:
        ui.get_by_role("button", name="Export JSON").click(no_wait_after=True)
    p2 = OUT / "templu-qa-phase1b-export-after-reload.json"
    dl2.value.save_as(str(p2))
    ex2 = json.loads(p2.read_text())
    same = [{k: t.get(k) for k in ("id", "note", "severity", "category", "point")} for t in ex["tickets"]] == \
           [{k: t.get(k) for k in ("id", "note", "severity", "category", "point")} for t in ex2["tickets"]]
    R["checks"]["annotations_identical_after_reload"] = same

    # 9. Game save unaffected
    print("PROGRESS 283: # 9. Game save unaffected", flush=True)
    save_after = page.evaluate("() => localStorage.getItem('nyandor-game')")
    ls_after = page.evaluate("() => JSON.stringify({...localStorage})")
    R["notes"]["save_after_reporter"] = save_after
    R["notes"]["localstorage_keys_before"] = sorted(json.loads(ls_before).keys())
    R["notes"]["localstorage_keys_after"] = sorted(json.loads(ls_after).keys())
    R["checks"]["game_save_unaffected"] = save_before == save_after
    R["notes"]["save_normal_3d_vs_qa_3d_equal"] = save_normal_3d == save_before

    # 10. Import + repeat import dedup (staging dir, not production queue)
    print("PROGRESS 292: # 10. Import + repeat import dedup (staging dir, not production queue)", flush=True)
    imp_out = OUT / "human-qa-staging"
    runs = []
    for i in range(2):
        cp = subprocess.run([sys.executable, str(ROOT / "tools/import_human_qa.py"), str(export_path), "--out", str(imp_out)], capture_output=True, text=True)
        runs.append({"rc": cp.returncode, "stdout": cp.stdout.strip(), "stderr": cp.stderr.strip()})
    R["notes"]["import_runs"] = runs
    tj = imp_out / "tickets.json"
    if tj.exists():
        t = json.loads(tj.read_text())
        lst = t["tickets"] if isinstance(t, dict) and "tickets" in t else t
        R["notes"]["imported_ids"] = [x.get("id") or x.get("ticket_id") for x in lst]
    R["notes"]["import_files"] = sorted(str(p.relative_to(imp_out)) for p in imp_out.rglob("*") if p.is_file())
    R["checks"]["import_then_repeat_dedup"] = runs[0]["rc"] == 0 and runs[1]["rc"] == 0 and "Imported 2 new" in runs[0]["stdout"] and "Imported 0 new" in runs[1]["stdout"]

    R["console"] = console; R["network_errors"] = net
    R["checks"]["zero_page_errors"] = len(R["errors"]) == 0
    R["passed"] = all(R["checks"].values())
except Exception as e:
    import traceback
    R["exception"] = traceback.format_exc()
    R["passed"] = False
finally:
    if browser:
        try: browser.close()
        except Exception: pass
    pw.stop()
(OUT / "phase1b_results.json").write_text(json.dumps(R, indent=2))
print(json.dumps(R, indent=2))
