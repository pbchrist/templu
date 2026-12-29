#!/usr/bin/env python3
"""Live-VM run against the public Templu build. Not Beastmaster qualification."""
from __future__ import annotations

import json
import os
import shutil
import time
import urllib.request
from pathlib import Path

from tools.qa_harness.isolated_daemon import DualSurfaceDaemon, IsolatedPlaytestController, PlaywrightBrowserBackend
from tools.qa_harness.player_runtime.client import PlayerClient
from tools.qa_harness.player_runtime.ocr import detect_prompt_text
from tools.qa_harness.player_runtime.perception import decode_image, distinctive_box, find_dark_opening, find_road_center
from tools.qa_harness.player_runtime.runtime import LayeredPlayerRuntime
from tools.qa_harness.watchdog import load_jsonl


def _find_begin_button(image) -> dict:
    import numpy as np
    arr = np.array(image.convert("RGB"))
    h, w = arr.shape[:2]
    band = arr[int(h * 0.38):int(h * 0.52), int(w * 0.35):int(w * 0.65)]
    mask = (band[:, :, 0] > 180) & (band[:, :, 1] > 140) & (band[:, :, 2] < 140)
    ys, xs = np.where(mask)
    if len(xs) < 20:
        return {"x": w // 2, "y": int(h * 0.445), "method": "center_fallback"}
    x = int(w * 0.35 + xs.mean())
    y = int(h * 0.38 + ys.mean())
    return {"x": x, "y": y, "method": "gold_button_pixels", "pixels": int(len(xs))}


def observer_post(port: int, token: str, op: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/observer/{op}",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    out = Path("playtests/qualification/live-vm")
    out.mkdir(parents=True, exist_ok=True)
    shots_dir = out / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    runs = Path("/tmp/templu-live-vm-runs")
    if runs.exists():
        shutil.rmtree(runs)
    chrome = os.environ.get("TEMPLU_TEST_CHROMIUM", "auto")
    chrome_path = None if chrome in ("", "auto") else chrome
    backend = PlaywrightBrowserBackend(chrome_path=chrome_path)
    ctrl = IsolatedPlaytestController(backend=backend, runs_dir=runs)
    daemon = DualSurfaceDaemon(ctrl, player_port=0, observer_port=0)
    daemon.start()
    report = {
        "label": "LIVE-VM — headless Chromium on the engineering VM, not Beastmaster",
        "url": "https://pbchrist.github.io/templu/",
        "beastmaster_live_claimed": False,
        "swiftshader_or_host_gl": True,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "steps": [],
        "limitations": [],
    }
    t0 = time.perf_counter()
    try:
        observer_post(daemon.observer_port, ctrl.observer_token, "new_session", {
            "run_tag": "live-vm", "lore_background": "Begin", "width": 1280, "height": 800,
        })
        observer_post(daemon.observer_port, ctrl.observer_token, "goto", {
            "url": "https://pbchrist.github.io/templu/?v=919d88d",
            "wait": "domcontentloaded",
            "sleep": 4.0,
        })
        client = PlayerClient(f"http://127.0.0.1:{daemon.player_port}", ctrl.player_token, timeout_s=90)
        shot = client.screenshot("live_00_title.png", include_base64=True)
        src = Path(shot["path"])
        shutil.copy2(src, shots_dir / "live_00_title.png")
        image = decode_image(shot)
        prompt = detect_prompt_text(image)
        report["steps"].append({"screenshot": "live_00_title.png", "prompt": prompt})
        # Title screen: click the visible BEGIN button from pixels. No skip/warp.
        begin = _find_begin_button(image)
        report["steps"].append({"begin_button": begin})
        client.input({"action": "click_xy", "x": begin["x"], "y": begin["y"]})
        after = None
        shot = None
        for i in range(16):
            time.sleep(4.0)
            shot = client.screenshot(f"live_01_wait_{i:02d}.png", include_base64=True)
            after = decode_image(shot)
            extrema = after.convert("L").getextrema()
            shot_bytes = Path(shot["path"]).stat().st_size
            # MAP chrome alone can push luma max above 80 on a black load screen.
            if extrema[1] > 80 and shot_bytes > 200_000:
                break
        shutil.copy2(shot["path"], shots_dir / "live_01_after_door.png")
        runtime = LayeredPlayerRuntime(client, Path("/tmp/templu-live-vm-memory"), ctrl.run_id or "live-vm")
        # If still on the title screen, record that plainly.
        report["left_title"] = after.convert("L").getextrema()[1] > 80
        report["after_door_luma_max"] = after.convert("L").getextrema()[1]
        goto_results = []
        for i in range(5):
            shot = client.screenshot(f"live_goto_pick_{i:02d}.png", include_base64=True)
            image = decode_image(shot)
            opening = find_dark_opening(image)
            road = find_road_center(image)
            if opening:
                box, label = opening["box"], f"opening_{i}"
            elif road:
                box, label = road["box"], f"road_{i}"
            else:
                box, label = distinctive_box(image), f"texture_{i}"
            try:
                result = runtime.go_to(box, label, max_cycles=2)
            except Exception as exc:
                result = {"status": "error", "error": str(exc), "box": box, "label": label}
            goto_results.append({"call": i + 1, "box": box, "label": label, "result": result})
            latest = client.screenshot(f"live_after_goto_{i:02d}.png", include_base64=True)
            shutil.copy2(latest["path"], shots_dir / f"live_after_goto_{i:02d}.png")
        report["go_to_calls"] = goto_results
        report["go_to_count"] = len(goto_results)
        traces = load_jsonl(Path(ctrl.observer_dir) / "trace.jsonl") if ctrl.observer_dir else []
        gaps = [g for e in traces if e.get("event") == "player_motor" for g in (e.get("motor") or {}).get("sample_gaps_ms", [])]
        report["motor_sample_gaps_ms"] = {
            "n": len(gaps),
            "p50": sorted(gaps)[len(gaps)//2] if gaps else None,
            "p95": sorted(gaps)[max(0, int(round(0.95*(len(gaps)-1))))] if gaps else None,
            "max": max(gaps) if gaps else None,
        }
        drop_rates = [
            (e.get("motor") or {}).get("tracker_drop_rate")
            for e in traces if e.get("event") == "player_motor" and (e.get("motor") or {}).get("tracker_drop_rate") is not None
        ]
        report["tracker_drop_rates"] = drop_rates
        report["wall_time_s"] = round(time.perf_counter() - t0, 3)
        report["reasoning_calls"] = runtime.reasoning_calls
        report["places"] = runtime.spatial.data.get("places")
        report["run_id"] = ctrl.run_id
        report["violations"] = ctrl.enforcer.violation_count
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["limitations"].append("Live-VM run failed or was incomplete; see error.")
        report["wall_time_s"] = round(time.perf_counter() - t0, 3)
    finally:
        try:
            daemon.stop()
        except Exception:
            pass
        try:
            backend.close()
        except Exception:
            pass
    report["limitations"].extend([
        "This is a live public-build run on the engineering VM, not Beastmaster GPU1.",
        "No skip, warp, save edit, or game-state read was used by the player.",
        "Human traversal benchmarks remain unmeasured.",
    ])
    (out / "live_vm_report.json").write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    md = [
        "# Live-VM qualification report",
        "",
        f"- Label: {report['label']}",
        f"- URL: {report['url']}",
        f"- Wall time s: {report.get('wall_time_s')}",
        f"- Beastmaster claimed: {report['beastmaster_live_claimed']}",
        f"- Error: {report.get('error')}",
        f"- go_to calls: {report.get('go_to_count')}",
        f"- Motor sample gaps: {report.get('motor_sample_gaps_ms')}",
        "",
        "## go_to results",
        "",
    ]
    for item in report.get("go_to_calls") or []:
        md.append(f"- call {item.get('call')}: label={item.get('label')} status={(item.get('result') or {}).get('status')}")
    md.extend([
        "",
        "## Limitations",
        "",
    ])
    for item in report["limitations"]:
        md.append(f"- {item}")
    (out / "live_vm_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in report if k != "places"}, indent=2, default=str)[:4000])


if __name__ == "__main__":
    main()
