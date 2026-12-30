#!/usr/bin/env python3
"""Measure where live capture time goes: encode, base64, decode, thumbnail."""
from __future__ import annotations

import base64
import io
import json
import os
import time
from pathlib import Path

from PIL import Image


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000.0, 3)


def profile_chromium(url: str, out: Path) -> dict:
    from playwright.sync_api import sync_playwright

    chrome = os.environ.get("TEMPLU_TEST_CHROMIUM", "auto")
    launch = {"headless": True, "args": ["--no-sandbox", "--headless=new"]}
    if chrome not in ("", "auto"):
        launch["executable_path"] = chrome
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(1500)
        cdp = page.context.new_cdp_session(page)
        latest = {"jpeg": None}

        def on_frame(params):
            latest["jpeg"] = base64.b64decode(params.get("data") or "")
            try:
                cdp.send("Page.screencastFrameAck", {"sessionId": params.get("sessionId")})
            except Exception:
                pass

        cdp.on("Page.screencastFrame", on_frame)
        try:
            cdp.send("Page.startScreencast", {
                "format": "jpeg", "quality": 40, "maxWidth": 640, "maxHeight": 400, "everyNthFrame": 1,
            })
        except Exception as exc:
            rows.append({"screencast_start_error": str(exc)})
        page.wait_for_timeout(400)

        for i in range(8):
            sample = {}
            t0 = time.perf_counter()
            png = page.screenshot(type="png", timeout=8000)
            sample["playwright_png_ms"] = _ms(t0)

            t0 = time.perf_counter()
            res = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 40, "optimizeForSpeed": True})
            sample["cdp_jpeg_capture_ms"] = _ms(t0)
            t0 = time.perf_counter()
            jpeg = base64.b64decode(res["data"])
            sample["cdp_base64_decode_ms"] = _ms(t0)
            t0 = time.perf_counter()
            Image.open(io.BytesIO(jpeg)).convert("RGB")
            sample["jpeg_pil_decode_ms"] = _ms(t0)
            t0 = time.perf_counter()
            Image.open(io.BytesIO(jpeg)).convert("L").resize((160, 100))
            sample["jpeg_thumbnail_ms"] = _ms(t0)
            sample["cdp_jpeg_bytes"] = len(jpeg)
            sample["png_bytes"] = len(png)

            t0 = time.perf_counter()
            frame = latest["jpeg"]
            sample["screencast_latest_available"] = frame is not None
            if frame:
                Image.open(io.BytesIO(frame)).convert("L").resize((160, 100))
            sample["screencast_read_decode_ms"] = _ms(t0)
            page.wait_for_timeout(125)
            rows.append(sample)
        try:
            cdp.send("Page.stopScreencast")
        except Exception:
            pass
        browser.close()

    def avg(key):
        vals = [r[key] for r in rows if key in r]
        return round(sum(vals) / len(vals), 3) if vals else None

    report = {
        "url": url,
        "samples": rows,
        "mean_ms": {
            "playwright_png": avg("playwright_png_ms"),
            "cdp_jpeg_capture": avg("cdp_jpeg_capture_ms"),
            "cdp_base64_decode": avg("cdp_base64_decode_ms"),
            "jpeg_pil_decode": avg("jpeg_pil_decode_ms"),
            "jpeg_thumbnail": avg("jpeg_thumbnail_ms"),
            "screencast_read_decode": avg("screencast_read_decode_ms"),
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    out = Path("playtests/qualification/live-vm/capture_overhead.json")
    url = os.environ.get("TEMPLU_CAPTURE_PROFILE_URL", "https://pbchrist.github.io/templu/?v=919d88d")
    report = profile_chromium(url, out)
    print(json.dumps(report["mean_ms"], indent=2))


if __name__ == "__main__":
    main()
