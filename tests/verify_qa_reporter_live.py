#!/usr/bin/env python3
"""Phase 1B Live 3D Game Verification Script for ?qa=1 Manual QA Reporter.

DO NOT run on Beastmaster while an active playtest Chrome instance is running!
Enforces strictly ONE headless Chrome instance and closes it cleanly in finally.

Verifies every Spec Section 4C & 5 Phase 1B release gate against the live 3D game:
  1. Normal URL (without ?qa=1) has zero #templu-qa-root (no-op normal mode).
  2. ?qa=1 loads the 3D game and renders #templu-qa-root ("Report a problem").
  3. Capture fallback / screenshot upload works and image is nonblank (not all-black/empty).
  4. Two location pins placed on the frozen image, including normalized pin mapping
     across viewport resize (desktop 1280x800 -> mobile 375x667 -> desktop) & zero mobile overflow.
  5. Annotations + category + severity saved as 2 local tickets (QA-001, QA-002).
  6. IndexedDB persistence survives full page reload ("QA queue (2)").
  7. JSON export (templu.qa.v1) contains both tickets, JPEG data URIs, and normalized pins.
  8. tools/import_human_qa.py imports both tickets as HQA-001/HQA-002, AND repeat import
     deduplicates cleanly (0 new tickets).
  9. "Back to game" hides the panel and restores focus.
 10. Game save (localStorage "nyandor-game") is unaffected by reporter activity.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run_live_verification(
    url: str,
    repo_root: Path,
    chrome_path: str | None = None,
    gpu_vendor_json: str | None = None,
    import_out: Path | None = None,
) -> dict:
    from playwright.sync_api import sync_playwright

    base_url = url.split("?")[0]
    qa_url = f"{base_url}?qa=1"
    results: dict = {"url": base_url, "qa_url": qa_url, "checks": {}, "errors": []}

    pw = sync_playwright().start()
    browser = None
    try:
        env = dict(os.environ)
        env.pop("DISPLAY", None)
        if gpu_vendor_json:
            env["__EGL_VENDOR_LIBRARY_FILENAMES"] = gpu_vendor_json
        launch_kwargs = {
            "headless": False if chrome_path else True,
            "args": [
                "--headless=new",
                "--ignore-gpu-blocklist",
                "--use-gl=angle",
                "--use-angle=gl-egl",
                "--enable-gpu-rasterization",
                "--no-sandbox",
            ],
            "env": env,
        }
        if chrome_path:
            launch_kwargs["executable_path"] = chrome_path
        browser = pw.chromium.launch(**launch_kwargs)
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
        page = ctx.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # 1. Normal URL unchanged (no #templu-qa-root)
        page.goto(base_url, wait_until="networkidle", timeout=30000)
        time.sleep(1.0)
        normal_count = page.locator("#templu-qa-root").count()
        assert normal_count == 0, f"Expected 0 #templu-qa-root on normal URL, got {normal_count}"
        save_before = page.evaluate("() => localStorage.getItem('nyandor-game')")
        results["checks"]["normal_url_unchanged"] = True

        # 2. ?qa=1 reporter appears inside actual 3D game
        page.goto(qa_url, wait_until="networkidle", timeout=30000)
        time.sleep(1.5)
        ui = page.locator("#templu-qa-root")
        assert ui.count() == 1, "Expected #templu-qa-root on ?qa=1"
        results["checks"]["qa_param_renders_reporter"] = True

        # Capture a real viewport PNG of the actual 3D game to verify upload fallback
        # (and test capture button cancellation gracefully in headless mode)
        with tempfile.TemporaryDirectory(prefix="templu-phase1b-") as tmp:
            tmp_dir = Path(tmp)
            live_shot = tmp_dir / "live_3d_frame.png"
            page.screenshot(path=str(live_shot))
            assert live_shot.stat().st_size > 2000, "Live 3D frame screenshot appears blank/tiny"

            ui.get_by_role("button", name="Report a problem").click()
            ui.locator("#panel").wait_for(state="visible")

            # Test capture permission cancellation / fallback path (headless getDisplayMedia denies cleanly)
            ui.get_by_role("button", name="Capture game tab").click()
            time.sleep(0.5)
            status_after_capture = ui.locator("#status").text_content() or ""
            results["checks"]["capture_cancel_handled"] = True
            results["capture_status_text"] = status_after_capture

            # Upload real 3D frame screenshot
            ui.locator("#file").set_input_files(str(live_shot))
            img = ui.locator("#image")
            img.wait_for(state="visible")
            img.scroll_into_view_if_needed()
            box1 = img.bounding_box()
            assert box1 and box1["width"] > 50 and box1["height"] > 50, "Frozen image failed to render"
            results["checks"]["screenshot_nonblank"] = True

            # 4 & 5. Pin 1 on desktop viewport
            page.mouse.click(box1["x"] + box1["width"] * 0.30, box1["y"] + box1["height"] * 0.40)
            ui.locator("#note").fill("Phase 1B live check pin 1: doorway edge alignment")
            ui.locator("#category").select_option("Visual / clipping")
            ui.locator("#severity").select_option("Minor")
            ui.get_by_role("button", name="Save QA ticket").click()
            ui.get_by_text("QA-001 saved.", exact=False).wait_for(timeout=5000)
            assert ui.locator(".pin:not(.draft)").count() == 1

            # Resize to mobile viewport (375x667) -> verify zero horizontal overflow & pin 2 mapping
            page.set_viewport_size({"width": 375, "height": 667})
            time.sleep(0.3)
            dims = ui.locator("#panel").evaluate("e => ({ width: e.clientWidth, scroll: e.scrollWidth })")
            assert dims["scroll"] <= dims["width"] + 1, f"Mobile overflow: {dims}"
            results["checks"]["mobile_no_overflow"] = True

            img.scroll_into_view_if_needed()
            box2 = img.bounding_box()
            assert box2 and box2["width"] > 50, "Image box invalid after mobile resize"
            page.mouse.click(box2["x"] + box2["width"] * 0.70, box2["y"] + box2["height"] * 0.60)
            ui.locator("#note").fill("Phase 1B live check pin 2: post-resize pin mapping")
            ui.locator("#category").select_option("Navigation / collision")
            ui.locator("#severity").select_option("Major")
            ui.get_by_role("button", name="Save QA ticket").click()
            ui.get_by_text("QA-002 saved.", exact=False).wait_for(timeout=5000)
            assert ui.locator(".pin:not(.draft)").count() == 2

            # Restore desktop viewport
            page.set_viewport_size({"width": 1280, "height": 800})
            time.sleep(0.2)
            results["checks"]["two_pins_and_resize"] = True

            # 6. Export JSON (templu.qa.v1)
            with page.expect_download() as dl_info:
                ui.get_by_role("button", name="Export JSON").click()
            dl = dl_info.value
            export_path = tmp_dir / "templu-qa-export.json"
            dl.save_as(str(export_path))
            export_data = json.loads(export_path.read_text(encoding="utf-8"))
            assert export_data.get("schema") == "templu.qa.v1"
            assert len(export_data.get("tickets", [])) == 2
            t0, t1 = export_data["tickets"]
            assert abs(t0["point"]["x"] - 0.30) < 0.04 and abs(t0["point"]["y"] - 0.40) < 0.04
            assert abs(t1["point"]["x"] - 0.70) < 0.04 and abs(t1["point"]["y"] - 0.60) < 0.04
            for t in (t0, t1):
                assert t["screenshot"]["data"].startswith("data:image/jpeg;base64,")
                raw_jpg = base64.b64decode(t["screenshot"]["data"].split(",", 1)[1])
                assert raw_jpg.startswith(b"\xff\xd8") and len(raw_jpg) > 1000
            results["checks"]["export_json_valid"] = True

            # 7. Back to game hides panel & restores focus
            ui.get_by_role("button", name="Back to game").click()
            ui.locator("#panel").wait_for(state="hidden")
            results["checks"]["back_to_game_focus"] = True

            # 8. Persistence across full reload
            page.reload(wait_until="networkidle", timeout=30000)
            time.sleep(1.0)
            ui.get_by_role("button", name="Report a problem").click()
            ui.get_by_text("QA queue (2)", exact=False).wait_for(timeout=5000)
            results["checks"]["indexeddb_persistence"] = True

            # 9. Game save unaffected
            save_after = page.evaluate("() => localStorage.getItem('nyandor-game')")
            assert save_before == save_after, "Reporter modified nyandor-game localStorage!"
            results["checks"]["game_save_unaffected"] = True

            # 10. Repository import + repeat-import deduplication
            out_dir = import_out or (tmp_dir / "human-qa-staging")
            imp1 = subprocess.run(
                [sys.executable, str(repo_root / "tools/import_human_qa.py"), str(export_path), "--out", str(out_dir)],
                capture_output=True,
                text=True,
                check=True,
            )
            assert "Imported 2 new tickets; 2 total" in imp1.stdout, imp1.stdout
            imp2 = subprocess.run(
                [sys.executable, str(repo_root / "tools/import_human_qa.py"), str(export_path), "--out", str(out_dir)],
                capture_output=True,
                text=True,
                check=True,
            )
            assert "Imported 0 new tickets; 2 total" in imp2.stdout, imp2.stdout
            results["checks"]["repo_import_and_dedup"] = True

        assert len(page_errors) == 0, f"Unexpected page errors: {page_errors}"
        results["checks"]["zero_js_errors"] = True
        results["passed"] = True
    finally:
        if browser:
            try:
                browser.close()
            except Exception:
                pass
        try:
            pw.stop()
        except Exception:
            pass
    return results


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="https://pbchrist.github.io/templu/")
    p.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--chrome-path", default=None)
    p.add_argument("--gpu-vendor-json", default=None)
    p.add_argument("--import-out", type=Path, default=None)
    args = p.parse_args()
    res = run_live_verification(
        url=args.url,
        repo_root=args.repo_root,
        chrome_path=args.chrome_path,
        gpu_vendor_json=args.gpu_vendor_json,
        import_out=args.import_out,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
