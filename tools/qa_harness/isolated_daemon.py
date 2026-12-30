#!/usr/bin/env python3
"""Phase 1A Hard Player/Observer Capability-Isolated Controller for Templu.

Two separate local HTTP servers with distinct per-run bearer tokens and
file-permissioned output directories:
  - Player surface (default 127.0.0.1:19881): pixels + human-equivalent inputs ONLY.
  - Observer surface (default 127.0.0.1:19882): lifecycle + read-only telemetry ONLY.

Never binds to legacy port 19876 (active playtest daemon).
Supports --mode playwright (live browser) and --mode mock (in-process testing).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import queue
import subprocess
import sys
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import struct
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

LEGACY_BLOCKED_PORT = 19876
DEFAULT_PLAYER_PORT = 19881
DEFAULT_OBSERVER_PORT = 19882

ALLOWED_LORE_BACKGROUNDS = ("Begin", "Book One", "Both")
ALLOWED_PLAYER_OPS = frozenset({"health", "screenshot", "input", "motor"})
ALLOWED_PLAYER_INPUT_ACTIONS = frozenset({
    "key_down",
    "key_up",
    "press",
    "mouse_move",
    "mouse_down",
    "mouse_up",
    "click_xy",
    "drag",
    "hold_drag",
    "wheel",
    "touch_tap",
    "touch_drag",
    "wait_ms",
})
ALLOWED_OBSERVER_OPS = frozenset({
    "health",
    "new_session",
    "goto",
    "telemetry",
    "trace_log",
    "compliance",
    "suspend",
    "shutdown",
})
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,120}\.png$")


def _make_textured_png_bytes(width: int = 160, height: int = 100) -> bytes:
    """Deterministic textured PNG so mock landmark tracking has distinctive pixels."""
    from io import BytesIO
    from PIL import Image
    import random

    rng = random.Random(41)
    image = Image.frombytes("L", (width, height), bytes(rng.randrange(256) for _ in range(width * height)))
    buf = BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def _make_png_bytes(width: int = 32, height: int = 24, rgb: tuple[int, int, int] = (28, 36, 48)) -> bytes:
    """Create a valid minimal RGB PNG using Python stdlib only."""
    r, g, b = rgb
    row = b"\x00" + bytes([r, g, b]) * width
    raw = row * height

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, level=6))
        + chunk(b"IEND", b"")
    )


def compute_frame_stats(samples_ms: list[float], long_tasks: int = 0) -> dict[str, Any]:
    """Compute frame-time percentiles in ms and derived FPS (never FPS percentiles)."""
    if not samples_ms:
        return {
            "samples_count": 0,
            "p50_ms": 0.0,
            "p95_ms": 0.0,
            "p99_ms": 0.0,
            "missed_frames": 0,
            "derived_fps": 0.0,
            "long_tasks": long_tasks,
        }
    ordered = sorted(float(x) for x in samples_ms)
    n = len(ordered)

    def pct(p: float) -> float:
        idx = min(n - 1, max(0, int(round((p / 100.0) * (n - 1)))))
        return round(ordered[idx], 3)

    mean_ms = sum(ordered) / n
    missed = sum(1 for x in ordered if x > 20.0)
    return {
        "samples_count": n,
        "p50_ms": pct(50),
        "p95_ms": pct(95),
        "p99_ms": pct(99),
        "missed_frames": missed,
        "derived_fps": round(1000.0 / mean_ms, 2) if mean_ms > 0 else 0.0,
        "long_tasks": int(long_tasks),
    }


class PlaywrightOwnerThread:
    """Runs every Playwright sync-API call on ONE dedicated thread.

    Playwright's sync API is bound (via greenlets) to the thread that created it.
    ThreadingHTTPServer handles each request on a worker thread, so HTTP handlers
    must never touch Playwright directly. They submit callables here through a
    queue.Queue and block on a concurrent.futures.Future for the result.
    """

    _STOP = object()

    def __init__(self, name: str = "playwright-owner") -> None:
        self._queue: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._loop, name=name, daemon=True)
        self.thread_ident: int | None = None
        self._started = threading.Event()
        self._thread.start()
        self._started.wait(5)

    @property
    def ident(self) -> int | None:
        return self._thread.ident

    def _loop(self) -> None:
        self.thread_ident = threading.get_ident()
        self._started.set()
        while True:
            item = self._queue.get()
            if item is self._STOP:
                break
            fn, fut = item
            if not fut.set_running_or_notify_cancel():
                continue
            try:
                fut.set_result(fn())
            except BaseException as exc:  # propagate to caller thread
                fut.set_exception(exc)

    def on_owner_thread(self) -> bool:
        return threading.get_ident() == self._thread.ident

    def submit(self, fn) -> concurrent.futures.Future:
        fut: concurrent.futures.Future = concurrent.futures.Future()
        self._queue.put((fn, fut))
        return fut

    def call(self, fn, timeout: float | None = None):
        if self.on_owner_thread():
            return fn()
        return self.submit(fn).result(timeout=timeout)

    def stop(self, timeout: float = 10.0) -> None:
        if not self._thread.is_alive():
            return
        self._queue.put(self._STOP)
        if not self.on_owner_thread():
            self._thread.join(timeout)


def _gpu1_present() -> bool:
    """Best-effort detection of a second GPU (index 1) on this Linux host."""
    if not sys.platform.startswith("linux"):
        return False
    if Path("/dev/dri/card1").exists() or Path("/dev/dri/renderD129").exists():
        return True
    try:
        out = subprocess.run(
            ["nvidia-smi", "-L"], capture_output=True, text=True, timeout=5
        ).stdout
        return sum(1 for ln in out.splitlines() if ln.strip().startswith("GPU ")) >= 2
    except Exception:
        return False


def use_spare_gpu() -> bool:
    """TEMPLU_GPU=1 forces the spare GPU 1 (RTX 4060 Ti); TEMPLU_GPU=0 disables it.

    Unset: default to GPU 1 on Linux hosts that have a second GPU.
    """
    flag = os.environ.get("TEMPLU_GPU", "").strip().lower()
    if flag in ("1", "true", "yes", "on"):
        return True
    if flag in ("0", "false", "no", "off"):
        return False
    return _gpu1_present()


def build_launch_config(
    chrome_path: str | None = None, gpu_vendor_json: str | None = None
) -> dict[str, Any]:
    """Build Chromium launch kwargs + env for the selected GPU."""
    env = dict(os.environ)
    env.pop("DISPLAY", None)
    if gpu_vendor_json:
        env["__EGL_VENDOR_LIBRARY_FILENAMES"] = gpu_vendor_json
    spare = use_spare_gpu()
    if spare:
        env["DRI_PRIME"] = "1"
        env.setdefault("EGL_PLATFORM", "gbm")
        render_node = os.environ.get("TEMPLU_GPU1_RENDER_NODE", "/dev/dri/renderD129")
        gpu_args = [
            "--use-gl=angle",
            "--use-angle=gl-egl",
            f"--render-node-override={render_node}",
            "--enable-gpu-rasterization",
        ]
    else:
        gpu_args = [
            "--use-gl=angle",
            "--use-angle=gl-egl",
            "--enable-gpu-rasterization",
        ]
    launch_kwargs: dict[str, Any] = {
        "headless": False,
        "args": [
            "--headless=new",
            "--ignore-gpu-blocklist",
            *gpu_args,
            "--disable-gpu-vsync",
            "--no-sandbox",
        ],
        "env": env,
    }
    if chrome_path:
        launch_kwargs["executable_path"] = chrome_path
    return launch_kwargs


class MockBrowserBackend:
    """Deterministic in-process browser double for unit/adversarial tests."""

    def __init__(self) -> None:
        self.url = "about:blank"
        self.title = ""
        self.viewport = (1280, 800)
        self.local_storage: dict[str, str] = {}
        self.session_storage: dict[str, str] = {}
        self.console_events: list[dict[str, Any]] = []
        self.page_errors: list[dict[str, Any]] = []
        self.http_errors: list[dict[str, Any]] = []
        self.request_failed: list[dict[str, Any]] = []
        self.iframe_count = 1
        self.input_history: list[dict[str, Any]] = []
        self._base_frame_samples = [16.4, 16.6, 16.7, 16.8, 16.5, 16.9, 16.6, 16.7, 17.1, 16.6]

    def reset_context(
        self,
        width: int = 1280,
        height: int = 800,
        device_scale_factor: float = 1.0,
        is_mobile: bool = False,
        has_touch: bool = False,
        extra_css: str | None = None,
        storage_state_path: str | None = None,
    ) -> None:
        self.url = "about:blank"
        self.title = ""
        self.viewport = (int(width), int(height))
        self.local_storage = {}
        self.session_storage = {}
        if storage_state_path:
            state = json.loads(Path(storage_state_path).read_text(encoding="utf-8"))
            for origin in state.get("origins", []):
                for item in origin.get("localStorage", []):
                    if isinstance(item, dict) and "name" in item and "value" in item:
                        self.local_storage[str(item["name"])] = str(item["value"])
        self.console_events = []
        self.page_errors = []
        self.http_errors = []
        self.request_failed = []
        self.iframe_count = 1
        self.input_history = []

    def goto(self, url: str, wait: str = "networkidle", sleep_s: float = 0.0) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.url = url
        self.title = "Aard Voreath Templu"
        if "nyandor-game" not in self.local_storage:
            self.local_storage["nyandor-game"] = json.dumps({"now": {"place": "courtyard", "w": 1}})
        if sleep_s > 0:
            time.sleep(min(sleep_s, 0.05))
        return {"load_ms": round((time.perf_counter() - t0) * 1000.0, 3)}

    def screenshot(self, path: Path) -> dict[str, Any]:
        w, h = self.viewport
        data = _make_png_bytes(width=min(w, 64), height=min(h, 40))
        path.write_bytes(data)
        return {
            "width": w,
            "height": h,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": data,
            "game_render_ms": 16.67,
            "frame_times_ms": compute_frame_stats(self._base_frame_samples, long_tasks=0),
        }

    def perform_input(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.input_history.append({"action": action, "payload": payload})
        if action == "wait_ms":
            ms = min(max(int(payload.get("ms", 0)), 0), 250)
            if ms > 0:
                time.sleep(ms / 1000.0)
        dispatch_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return {
            "input_dispatch_ms": dispatch_ms,
            "game_render_ms": 16.67,
            "frame_times_ms": compute_frame_stats(self._base_frame_samples, long_tasks=0),
        }

    def motor_drive(self, command):
        # Mock uses an entirely static screen; useful for testing stall detection.
        try:
            from .visual_motor import drive
        except ImportError:
            from visual_motor import drive
        abort_check = getattr(self, "abort_check", None)
        frame = _make_textured_png_bytes(160, 100) if command.landmark else _make_png_bytes(160, 100)
        return drive(command, lambda: frame,
                     lambda key: self.input_history.append({"action": "key_down", "payload": {"key": key}}),
                     lambda key: self.input_history.append({"action": "key_up", "payload": {"key": key}}),
                     time.sleep,
                     abort_check=abort_check)

    def collect_telemetry(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "console": list(self.console_events),
            "pageerror": list(self.page_errors),
            "http_error": list(self.http_errors),
            "requestfailed": list(self.request_failed),
            "localStorage": dict(self.local_storage),
            "sessionStorage": dict(self.session_storage),
            "frame_times_ms": compute_frame_stats(self._base_frame_samples, long_tasks=0),
            "iframe_count": self.iframe_count,
        }

    def close(self) -> None:
        pass


class PlaywrightBrowserBackend:
    """Single-instance Playwright Chromium backend for live runs."""

    def __init__(self, chrome_path: str | None = None, gpu_vendor_json: str | None = None) -> None:
        # Playwright is created and used ONLY on the dedicated owner thread.
        self._owner = PlaywrightOwnerThread()
        self.pw = None
        self.browser = None
        self.spare_gpu = use_spare_gpu()
        self._launch_kwargs = build_launch_config(chrome_path, gpu_vendor_json)
        self._owner.call(self._start_on_owner)
        self.ctx = None
        self.page = None
        self._cdp = None
        self._latest_screencast_jpeg: bytes | None = None
        self._screencast_on = False
        self.viewport = (1280, 800)
        self.console_events: list[dict[str, Any]] = []
        self.page_errors: list[dict[str, Any]] = []
        self.http_errors: list[dict[str, Any]] = []
        self.request_failed: list[dict[str, Any]] = []
        self.call_thread_idents: set[int] = set()
        self._closed = False

    def _start_on_owner(self) -> None:
        from playwright.sync_api import sync_playwright

        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(**self._launch_kwargs)

    def _dispatch(self, fn):
        """Run fn on the Playwright owner thread and return its result."""
        def wrapped():
            self.call_thread_idents.add(threading.get_ident())
            return fn()
        return self._owner.call(wrapped)

    def reset_context(self, *args: Any, **kwargs: Any) -> None:
        return self._dispatch(lambda: self._impl_reset_context(*args, **kwargs))

    def goto(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        return self._dispatch(lambda: self._impl_goto(*args, **kwargs))

    def screenshot(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        return self._dispatch(lambda: self._impl_screenshot(*args, **kwargs))

    def perform_input(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        return self._dispatch(lambda: self._impl_perform_input(*args, **kwargs))

    def motor_drive(self, command):
        try:
            from .visual_motor import drive
        except ImportError:
            from visual_motor import drive

        # No _measure_frames(), page.evaluate(), DOM, URL, or storage on this path.
        # Capture and input remain on the existing Playwright owner thread.
        abort_check = getattr(self, "abort_check", None)

        def _evidence_png() -> bytes:
            # Motor bookends use the same rendered-pixel fast path as loop samples.
            # Playwright PNG waits on fonts/WebGL and timed out at 8 s on this VM.
            raw = self._fast_motor_sample()
            from io import BytesIO
            from PIL import Image
            buf = BytesIO()
            Image.open(BytesIO(raw)).convert("RGB").save(buf, format="PNG")
            return buf.getvalue()

        return self._dispatch(lambda: drive(
            command,
            _evidence_png,
            self.page.keyboard.down, self.page.keyboard.up,
            lambda seconds: self.page.wait_for_timeout(seconds * 1000),
            sample_capture=self._fast_motor_sample,
            abort_check=abort_check,
        ))

    def _start_screencast(self) -> None:
        if self._cdp is None:
            return
        self._latest_screencast_jpeg = None

        def _on_frame(params: dict[str, Any]) -> None:
            try:
                self._latest_screencast_jpeg = base64.b64decode(params.get("data") or "")
            except Exception:
                return
            try:
                self._cdp.send("Page.screencastFrameAck", {"sessionId": params.get("sessionId")})
            except Exception:
                pass

        try:
            self._cdp.on("Page.screencastFrame", _on_frame)
            self._cdp.send(
                "Page.startScreencast",
                {
                    "format": "jpeg",
                    "quality": 40,
                    "maxWidth": 640,
                    "maxHeight": 400,
                    "everyNthFrame": 1,
                },
            )
            self._screencast_on = True
        except Exception:
            self._screencast_on = False

    def _fast_motor_sample(self) -> bytes:
        # Fast rendered-viewport pixel read for internal motor loop samples.
        # Prefer the latest CDP screencast JPEG; fall back to a single JPEG capture.
        # No DOM, JS, storage, or telemetry access. Bookend evidence stays PNG.
        if self._latest_screencast_jpeg:
            return self._latest_screencast_jpeg
        if self._cdp is not None:
            try:
                res = self._cdp.send(
                    "Page.captureScreenshot",
                    {
                        "format": "jpeg",
                        "quality": 40,
                        "optimizeForSpeed": True,
                        "clip": {
                            "x": 0,
                            "y": 0,
                            "width": float(self.viewport[0]),
                            "height": float(self.viewport[1]),
                            "scale": 0.5,
                        },
                    },
                )
                return base64.b64decode(res["data"])
            except Exception:
                try:
                    res = self._cdp.send(
                        "Page.captureScreenshot",
                        {"format": "jpeg", "quality": 40, "optimizeForSpeed": True},
                    )
                    return base64.b64decode(res["data"])
                except Exception:
                    pass
        return self.page.screenshot(type="jpeg", quality=40, timeout=650, scale="css")

    def collect_telemetry(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        return self._dispatch(lambda: self._impl_collect_telemetry(*args, **kwargs))

    def _impl_reset_context(
        self,
        width: int = 1280,
        height: int = 800,
        device_scale_factor: float = 1.0,
        is_mobile: bool = False,
        has_touch: bool = False,
        extra_css: str | None = None,
        storage_state_path: str | None = None,
    ) -> None:
        if self.ctx:
            try:
                self.ctx.close()
            except Exception:
                pass
        self.viewport = (int(width), int(height))
        self.console_events = []
        self.page_errors = []
        self.http_errors = []
        self.request_failed = []
        ctx_kwargs: dict[str, Any] = {
            "viewport": {"width": int(width), "height": int(height)},
            "device_scale_factor": device_scale_factor,
            "is_mobile": is_mobile,
            "has_touch": has_touch,
        }
        if storage_state_path:
            ctx_kwargs["storage_state"] = storage_state_path
        self._cdp = None
        self._latest_screencast_jpeg = None
        self._screencast_on = False
        self.ctx = self.browser.new_context(**ctx_kwargs)
        self.page = self.ctx.new_page()
        try:
            self._cdp = self.ctx.new_cdp_session(self.page)
            self._start_screencast()
        except Exception:
            self._cdp = None
        self.page.on(
            "console",
            lambda m: self.console_events.append(
                {"ts": time.time(), "type": m.type, "text": m.text}
            ),
        )
        self.page.on(
            "pageerror",
            lambda e: self.page_errors.append({"ts": time.time(), "text": str(e)}),
        )
        self.page.on(
            "requestfailed",
            lambda r: self.request_failed.append(
                {"ts": time.time(), "method": r.method, "url": r.url, "failure": str(r.failure)}
            ),
        )
        self.page.on(
            "response",
            lambda r: self.http_errors.append(
                {"ts": time.time(), "status": r.status, "url": r.url}
            )
            if r.status >= 400
            else None,
        )
        if extra_css:
            self.page.add_init_script(
                f"window.addEventListener('DOMContentLoaded', () => {{"
                f"const s = document.createElement('style');"
                f"s.textContent = {json.dumps(extra_css)};"
                f"document.head.appendChild(s);"
                f"}});"
            )

    def _measure_frames(self, count: int = 8) -> dict[str, Any]:
        if not self.page:
            return compute_frame_stats([])
        res = self.page.evaluate(
            """(count) => new Promise(resolve => {
                const samples = [];
                let last = performance.now();
                let longTasks = 0;
                function tick(now) {
                    const dt = now - last;
                    last = now;
                    if (samples.length > 0 || dt > 0) {
                        samples.push(dt);
                        if (dt > 50) longTasks++;
                    }
                    if (samples.length >= count) resolve({ samples, longTasks });
                    else requestAnimationFrame(tick);
                }
                requestAnimationFrame(tick);
            })""",
            count,
        )
        return compute_frame_stats(res.get("samples", []), long_tasks=res.get("longTasks", 0))

    def _impl_goto(self, url: str, wait: str = "networkidle", sleep_s: float = 0.5) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.page.goto(url, wait_until=wait, timeout=30000)
        if sleep_s > 0:
            time.sleep(sleep_s)
        return {"load_ms": round((time.perf_counter() - t0) * 1000.0, 3)}

    def _impl_screenshot(self, path: Path) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            self.page.screenshot(path=str(path), timeout=8000)
            raw = path.read_bytes()
        except Exception:
            sample = self._fast_motor_sample()
            from io import BytesIO
            from PIL import Image
            buf = BytesIO()
            Image.open(BytesIO(sample)).convert("RGB").save(buf, format="PNG")
            raw = buf.getvalue()
            path.write_bytes(raw)
        render_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        try:
            frame_stats = self._measure_frames(count=6)
        except Exception:
            frame_stats = compute_frame_stats([])
        return {
            "width": self.viewport[0],
            "height": self.viewport[1],
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": raw,
            "game_render_ms": frame_stats["p50_ms"] or render_ms,
            "frame_times_ms": frame_stats,
        }

    def _impl_perform_input(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        if action == "key_down":
            self.page.keyboard.down(str(payload["key"]))
        elif action == "key_up":
            self.page.keyboard.up(str(payload["key"]))
        elif action == "press":
            key = str(payload["key"])
            hold_ms = int(payload.get("hold_ms", 0))
            if hold_ms > 0:
                self.page.keyboard.down(key)
                time.sleep(hold_ms / 1000.0)
                self.page.keyboard.up(key)
            else:
                self.page.keyboard.press(key)
        elif action == "mouse_move":
            self.page.mouse.move(float(payload["x"]), float(payload["y"]))
        elif action == "mouse_down":
            self.page.mouse.down(button=str(payload.get("button", "left")))
        elif action == "mouse_up":
            self.page.mouse.up(button=str(payload.get("button", "left")))
        elif action == "click_xy":
            self.page.mouse.click(float(payload["x"]), float(payload["y"]))
        elif action == "drag":
            self.page.mouse.move(float(payload["x1"]), float(payload["y1"]))
            self.page.mouse.down()
            self.page.mouse.move(
                float(payload["x2"]), float(payload["y2"]), steps=int(payload.get("steps", 15))
            )
            self.page.mouse.up()
        elif action == "hold_drag":
            key = str(payload["key"])
            self.page.keyboard.down(key)
            time.sleep(int(payload.get("pre_ms", 300)) / 1000.0)
            self.page.mouse.move(float(payload["x1"]), float(payload["y1"]))
            self.page.mouse.down()
            self.page.mouse.move(
                float(payload["x2"]), float(payload["y2"]), steps=int(payload.get("steps", 20))
            )
            time.sleep(int(payload.get("hold_end_ms", 200)) / 1000.0)
            self.page.mouse.up()
            self.page.keyboard.up(key)
        elif action == "wheel":
            self.page.mouse.wheel(float(payload.get("delta_x", 0)), float(payload.get("delta_y", 0)))
        elif action == "touch_tap":
            self.page.touchscreen.tap(float(payload["x"]), float(payload["y"]))
        elif action == "touch_drag":
            self.page.mouse.move(float(payload["x1"]), float(payload["y1"]))
            self.page.mouse.down()
            self.page.mouse.move(
                float(payload["x2"]), float(payload["y2"]), steps=int(payload.get("steps", 12))
            )
            self.page.mouse.up()
        elif action == "wait_ms":
            time.sleep(max(0, int(payload.get("ms", 0))) / 1000.0)
        dispatch_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        frame_stats = self._measure_frames(count=6)
        return {
            "input_dispatch_ms": dispatch_ms,
            "game_render_ms": frame_stats["p50_ms"],
            "frame_times_ms": frame_stats,
        }

    def _impl_collect_telemetry(self) -> dict[str, Any]:
        if not self.page:
            return {"error": "no active session"}
        storage = self.page.evaluate(
            "() => ({ ls: {...localStorage}, ss: {...sessionStorage}, iframes: document.querySelectorAll('iframe').length })"
        )
        frame_stats = self._measure_frames(count=10)
        try:
            gpu_renderer = self.page.evaluate(
                """() => {
                    try {
                        const c = document.createElement('canvas');
                        const gl = c.getContext('webgl2') || c.getContext('webgl');
                        if (!gl) return null;
                        const ext = gl.getExtension('WEBGL_debug_renderer_info');
                        return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
                    } catch (e) { return 'error: ' + e; }
                }"""
            )
        except Exception as exc:
            gpu_renderer = f"error: {exc}"
        return {
            "gpu_renderer": gpu_renderer,
            "spare_gpu_dri_prime": bool(self.spare_gpu),
            "url": self.page.url,
            "title": self.page.title(),
            "console": list(self.console_events[-100:]),
            "pageerror": list(self.page_errors[-50:]),
            "http_error": list(self.http_errors[-50:]),
            "requestfailed": list(self.request_failed[-50:]),
            "localStorage": storage.get("ls", {}),
            "sessionStorage": storage.get("ss", {}),
            "frame_times_ms": frame_stats,
            "iframe_count": int(storage.get("iframes", 0)),
        }

    def _impl_close(self) -> None:
        if self.ctx:
            try:
                self.ctx.close()
            except Exception:
                pass
            self._cdp = None
            self.ctx = None
            self.page = None
        try:
            if self.browser:
                self.browser.close()
        except Exception:
            pass
        try:
            if self.pw:
                self.pw.stop()
        except Exception:
            pass
        self.browser = None
        self.pw = None

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._dispatch(self._impl_close)
        finally:
            self._owner.stop()


class IsolatedPlaytestController:
    """Core state machine enforcing Player vs Observer capability isolation."""

    def __init__(
        self,
        backend: MockBrowserBackend | PlaywrightBrowserBackend,
        runs_dir: Path,
        player_token: str | None = None,
        observer_token: str | None = None,
    ) -> None:
        self.backend = backend
        self.runs_dir = Path(runs_dir)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.player_token = player_token or os.environ.get("TEMPLU_PLAYER_TOKEN") or secrets.token_urlsafe(32)
        self.observer_token = observer_token or os.environ.get("TEMPLU_OBSERVER_TOKEN") or secrets.token_urlsafe(32)
        if hmac.compare_digest(self.player_token, self.observer_token):
            raise ValueError("Player and Observer tokens must be distinct")

        self._lock = threading.Lock()
        self.run_id: str | None = None
        self.lore_background: str = "Begin"
        self.session_started_at: float = 0.0
        self.last_player_response_at: float = 0.0
        self.step_count: int = 0
        self.player_dir: Path | None = None
        self.observer_dir: Path | None = None
        self._last_local_storage: dict[str, str] = {}
        self.trace_entries: list[dict[str, Any]] = []
        self.security_audit: list[dict[str, Any]] = []
        self._last_place_fp: dict[str, Any] | None = None
        self._last_prompt_text = ""
        self.archived_runs: list[str] = []
        self._shutdown_callback = None
        self.session_suspended = False
        self.suspend_reason: str | None = None
        self._abort_motor = threading.Event()
        try:
            from .contract import load_contract
            from .enforcement import LocomotionEnforcer
            from .compliance import ComplianceLog
        except ImportError:
            from contract import load_contract
            from enforcement import LocomotionEnforcer
            from compliance import ComplianceLog
        self.contract = load_contract()
        self.enforcer = LocomotionEnforcer(self.contract)
        self.compliance: Any = None
        self._ComplianceLog = ComplianceLog
        self.backend.abort_check = self._abort_motor.is_set

    def _audit_deny(self, surface: str, path: str, reason: str, op: str | None = None) -> None:
        entry = {
            "ts": time.time(),
            "run_id": self.run_id,
            "surface": surface,
            "path": path,
            "op": op,
            "reason": reason,
        }
        self.security_audit.append(entry)
        if self.observer_dir:
            audit_file = self.observer_dir / "security_audit.jsonl"
            with audit_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")

    def _pixel_progress(self, raw: bytes, watch: Any = None) -> dict[str, Any]:
        """Observer-side place/prompt measurement from rendered pixels only."""
        empty = {
            "progress_kind": None,
            "new_place": False,
            "prompt": False,
            "prompt_text": "",
            "watch_is_prompt": False,
        }
        if not raw:
            return empty
        try:
            from io import BytesIO
            from PIL import Image
            try:
                from .player_runtime.ocr import detect_prompt_text
                from .player_runtime.places import fingerprint, same_place
            except ImportError:
                from player_runtime.ocr import detect_prompt_text
                from player_runtime.places import fingerprint, same_place
            image = Image.open(BytesIO(raw)).convert("RGB")
            prompt = detect_prompt_text(image)
            fp = fingerprint(image)
            new_place = True if self._last_place_fp is None else (not same_place(self._last_place_fp, fp))
            self._last_place_fp = fp
            prompt_text = str(prompt.get("text") or "")
            prompt_present = bool(prompt.get("present"))
            new_prompt = prompt_present and prompt_text and prompt_text != self._last_prompt_text
            if prompt_present:
                self._last_prompt_text = prompt_text
            watch_is_prompt = False
            if watch is not None and prompt_present:
                # Prompt/dialogue bands sit in the top hint strip or lower HUD.
                top = float(watch[1]) <= 0.22 or float(watch[3]) >= 0.75
                watch_is_prompt = bool(top)
            progress_kind = None
            if new_prompt:
                progress_kind = "prompt_text"
            elif new_place:
                progress_kind = "new_place"
            return {
                "progress_kind": progress_kind,
                "new_place": bool(new_place),
                "prompt": prompt_present,
                "prompt_text": prompt_text if prompt_present else "",
                "watch_is_prompt": watch_is_prompt,
            }
        except Exception:
            return empty

    def _append_trace(self, entry: dict[str, Any]) -> None:
        self.trace_entries.append(entry)
        if self.observer_dir:
            trace_file = self.observer_dir / "trace.jsonl"
            with trace_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")

    # ---- Observer operations (privileged telemetry + lifecycle, NO input) ----
    def observer_do(self, op: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if op == "suspend":
            # Abort an in-flight motor without waiting for the controller lock.
            self._abort_motor.set()
        with self._lock:
            if op not in ALLOWED_OBSERVER_OPS:
                self._audit_deny("observer", f"/observer/{op}", "disallowed_observer_op", op=op)
                return 403, {"error": f"Observer operation '{op}' is forbidden"}

            if op == "health":
                return 200, {
                    "ok": True,
                    "role": "observer",
                    "run_id": self.run_id,
                    "lore_background": self.lore_background if self.run_id else None,
                    "session_active": self.run_id is not None,
                    "archived_runs": list(self.archived_runs),
                    "session_suspended": self.session_suspended,
                    "suspend_reason": self.suspend_reason,
                }

            if op == "new_session":
                lore = str(payload.get("lore_background", "Begin"))
                if lore not in ALLOWED_LORE_BACKGROUNDS:
                    return 400, {
                        "error": f"lore_background must be one of {ALLOWED_LORE_BACKGROUNDS}"
                    }
                if self.run_id:
                    self.archived_runs.append(self.run_id)
                tag = re.sub(r"[^A-Za-z0-9_-]", "_", str(payload.get("run_tag", "run")))[:40]
                self.run_id = f"{tag}-{int(time.time())}-{secrets.token_hex(4)}"
                self.lore_background = lore
                self.session_started_at = time.perf_counter()
                self.last_player_response_at = self.session_started_at
                self.step_count = 0
                self._last_local_storage = {}
                self.trace_entries = []

                run_root = self.runs_dir / self.run_id
                self.player_dir = run_root / "player"
                self.observer_dir = run_root / "observer"
                self.player_dir.mkdir(parents=True, exist_ok=True)
                self.observer_dir.mkdir(parents=True, exist_ok=True)
                os.chmod(self.player_dir, 0o700)
                os.chmod(self.observer_dir, 0o700)
                self.session_suspended = False
                self.suspend_reason = None
                self._abort_motor.clear()
                self.enforcer = type(self.enforcer)(self.contract)
                self._last_place_fp = None
                self._last_prompt_text = ""
                self.compliance = self._ComplianceLog(self.observer_dir / "compliance.jsonl")
                self.compliance.append({
                    "event": "contract_loaded",
                    "sha256": __import__("hashlib").sha256(
                        __import__("pathlib").Path(__file__).resolve().parent.joinpath("contract.json").read_bytes()
                    ).hexdigest(),
                    "run_id": self.run_id,
                })

                storage_state_path = payload.get("storage_state_path")
                if storage_state_path is not None:
                    if not isinstance(storage_state_path, str) or not storage_state_path.strip():
                        return 400, {"error": "storage_state_path must be a non-empty string"}
                    ss_path = Path(storage_state_path)
                    if not ss_path.is_file():
                        return 400, {"error": f"storage_state_path not found: {storage_state_path}"}
                    storage_state_path = str(ss_path)
                self.backend.reset_context(
                    width=int(payload.get("width", 1280)),
                    height=int(payload.get("height", 800)),
                    device_scale_factor=float(payload.get("device_scale_factor", 1.0)),
                    is_mobile=bool(payload.get("is_mobile", False)),
                    has_touch=bool(payload.get("has_touch", False)),
                    extra_css=payload.get("extra_css"),
                    storage_state_path=storage_state_path,
                )
                meta = {
                    "run_id": self.run_id,
                    "lore_background": self.lore_background,
                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "viewport": [int(payload.get("width", 1280)), int(payload.get("height", 800))],
                    "storage_state_restored": bool(storage_state_path),
                }
                (self.observer_dir / "session_meta.json").write_text(
                    json.dumps(meta, indent=2) + "\n", encoding="utf-8"
                )
                self._append_trace({"event": "new_session", **meta})
                return 200, {
                    "ok": True,
                    "run_id": self.run_id,
                    "lore_background": self.lore_background,
                    "player_dir": str(self.player_dir),
                    "observer_dir": str(self.observer_dir),
                }

            if op == "goto":
                if not self.run_id:
                    return 400, {"error": "No active session; call new_session first"}
                url = str(payload.get("url", ""))
                if not url:
                    return 400, {"error": "url is required"}
                res = self.backend.goto(
                    url,
                    wait=str(payload.get("wait", "networkidle")),
                    sleep_s=float(payload.get("sleep", 0.0)),
                )
                self.last_player_response_at = time.perf_counter()
                self._append_trace({"event": "goto", "url": url, "load_ms": res["load_ms"]})
                return 200, {"ok": True, "url": url, "load_ms": res["load_ms"]}

            if op == "telemetry":
                if not self.run_id:
                    return 400, {"error": "No active session"}
                tel = self.backend.collect_telemetry()
                cur_ls = tel.get("localStorage", {})
                diff: dict[str, Any] = {}
                all_keys = set(self._last_local_storage.keys()) | set(cur_ls.keys())
                for k in sorted(all_keys):
                    old_v = self._last_local_storage.get(k)
                    new_v = cur_ls.get(k)
                    if old_v != new_v:
                        diff[k] = {"before": old_v, "after": new_v}
                self._last_local_storage = dict(cur_ls)
                tel["localStorage_diff"] = diff
                tel["run_id"] = self.run_id
                tel["step"] = self.step_count
                return 200, tel

            if op == "trace_log":
                return 200, {
                    "ok": True,
                    "run_id": self.run_id,
                    "step": self.step_count,
                    "traces": list(self.trace_entries),
                    "security_audit": list(self.security_audit),
                    "session_suspended": self.session_suspended,
                    "suspend_reason": self.suspend_reason,
                }

            if op == "compliance":
                records = self.compliance.read_all() if self.compliance else []
                return 200, {
                    "ok": True,
                    "run_id": self.run_id,
                    "session_suspended": self.session_suspended,
                    "suspend_reason": self.suspend_reason,
                    "violations": self.enforcer.violation_count,
                    "records": records,
                }

            if op == "suspend":
                reason = str(payload.get("reason") or "observer_suspend")
                self._suspend_session(reason, source=str(payload.get("source") or "observer"))
                return 200, {
                    "ok": True,
                    "suspended": True,
                    "reason": self.suspend_reason,
                    "run_id": self.run_id,
                }

            if op == "shutdown":
                self.backend.close()
                if self._shutdown_callback:
                    threading.Thread(target=self._shutdown_callback, daemon=True).start()
                return 200, {"ok": True, "shutdown": True}

            return 403, {"error": "Forbidden"}

    # ---- Player operations (pixels + human-equivalent inputs ONLY) ----
    def player_do(self, op: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        with self._lock:
            if op not in ALLOWED_PLAYER_OPS:
                self._audit_deny("player", f"/player/{op}", "disallowed_player_op", op=op)
                return 403, {"error": f"Player operation '{op}' is forbidden"}

            if op == "health":
                return 200, {
                    "ok": True,
                    "role": "player",
                    "run_id": self.run_id,
                    "lore_background": self.lore_background if self.run_id else None,
                    "step": self.step_count,
                }

            if not self.run_id or not self.player_dir:
                return 400, {"error": "No active session"}

            if self.session_suspended and op != "health":
                return 423, {"error": "Player session suspended", "reason": self.suspend_reason}

            now = time.perf_counter()
            measured_think_ms = round(max(0.0, (now - self.last_player_response_at) * 1000.0), 3)
            reported_think_ms = payload.get("inference_think_ms")
            inference_think_ms = (
                round(float(reported_think_ms), 3)
                if reported_think_ms is not None
                else measured_think_ms
            )

            if op == "motor":
                try:
                    try:
                        from .visual_motor import Drive
                    except ImportError:
                        from visual_motor import Drive
                    command = Drive.parse(payload)
                except ImportError:
                    return 503, {"error": "Motor dependency unavailable; install requirements-motor.txt"}
                except ValueError as exc:
                    return 400, {"error": str(exc)}
                decision = self.enforcer.check_motor(
                    command.duration_ms,
                    landmark=command.landmark,
                    steer=command.steer,
                    keys=command.keys,
                )
                if not decision.allowed:
                    return self._reject_violation(decision, op="motor", payload=payload)
                self.step_count += 1
                result = self.backend.motor_drive(command)
                evidence = {}
                final_bytes = b""
                for label in ("first", "final"):
                    raw = result.pop(f"{label}_raw")
                    if label == "final":
                        final_bytes = raw
                    out = self.player_dir / f"motor_{self.step_count:06d}_{label}.png"
                    # Exclusive creation, never overwrite an existing screenshot.
                    with out.open("xb") as f:
                        f.write(raw)
                    evidence[label] = {"path": str(out), "sha256": hashlib.sha256(raw).hexdigest()}
                    if label == "final" and payload.get("include_base64"):
                        evidence[label]["image_base64"] = base64.b64encode(raw).decode("ascii")
                self.last_player_response_at = time.perf_counter()
                progress = self._pixel_progress(final_bytes, watch=command.watch)
                self._append_trace({
                    "event": "player_motor", "step": self.step_count,
                    "keys": list(command.keys), "requested_ms": command.duration_ms,
                    "landmark": list(command.landmark) if command.landmark else None,
                    "steer": list(command.steer) if command.steer else None,
                    "watch": list(command.watch) if command.watch else None,
                    "evidence": {k: {i: j for i, j in v.items() if i != "image_base64"} for k, v in evidence.items()},
                    "motor": result,
                    "inference_think_ms": inference_think_ms,
                    "wall_elapsed_ms": round((self.last_player_response_at-self.session_started_at)*1000, 3),
                    **progress,
                })
                # Return only screen-derived feedback, not any observer telemetry.
                return 200, {"ok": True, "step": self.step_count, "reason": result["reason"],
                             "keys_released": result["keys_released"], "motion_ms": result["motion_ms"],
                             "wall_ms": result["wall_ms"], "sample_count": result["sample_count"],
                             "p95_sample_gap_ms": result["p95_sample_gap_ms"], "evidence": evidence}

            if op == "screenshot":
                raw_name = str(payload.get("name", f"step_{self.step_count:04d}.png"))
                if "/" in raw_name or "\\" in raw_name or ".." in raw_name or not SAFE_FILENAME_RE.match(raw_name):
                    self._audit_deny("player", "/player/screenshot", "invalid_screenshot_name", op=op)
                    return 403, {"error": "Invalid screenshot filename"}
                out_path = (self.player_dir / raw_name).resolve()
                if self.player_dir.resolve() not in out_path.parents:
                    self._audit_deny("player", "/player/screenshot", "path_traversal", op=op)
                    return 403, {"error": "Path traversal forbidden"}

                self.enforcer.note_screenshot()
                self.step_count += 1
                t0 = time.perf_counter()
                shot = self.backend.screenshot(out_path)
                dispatch_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                wall_elapsed_ms = round((time.perf_counter() - self.session_started_at) * 1000.0, 3)
                self.last_player_response_at = time.perf_counter()
                progress = self._pixel_progress(shot.get("bytes") or b"")

                self._append_trace({
                    "event": "player_screenshot",
                    "step": self.step_count,
                    "path": str(out_path),
                    "sha256": shot["sha256"],
                    **progress,
                    "timing": {
                        "input_dispatch_ms": dispatch_ms,
                        "game_render_ms": shot["game_render_ms"],
                        "frame_times_ms": shot["frame_times_ms"],
                        "inference_think_ms": inference_think_ms,
                        "wall_elapsed_ms": wall_elapsed_ms,
                    },
                })
                resp: dict[str, Any] = {
                    "ok": True,
                    "step": self.step_count,
                    "path": str(out_path),
                    "width": shot["width"],
                    "height": shot["height"],
                    "sha256": shot["sha256"],
                    "timing": {
                        "input_dispatch_ms": dispatch_ms,
                        "game_render_ms": shot["game_render_ms"],
                        "inference_think_ms": inference_think_ms,
                        "wall_elapsed_ms": wall_elapsed_ms,
                    },
                }
                if payload.get("include_base64"):
                    resp["image_base64"] = base64.b64encode(shot["bytes"]).decode("ascii")
                return 200, resp

            if op == "input":
                action = str(payload.get("action", ""))
                if action not in ALLOWED_PLAYER_INPUT_ACTIONS:
                    self._audit_deny("player", "/player/input", f"disallowed_input_action:{action}", op=op)
                    return 403, {"error": f"Input action '{action}' is forbidden"}

                decision = self.enforcer.check_input(action, payload)
                if not decision.allowed:
                    return self._reject_violation(decision, op="input", payload=payload)

                self.step_count += 1
                res = self.backend.perform_input(action, payload)
                wall_elapsed_ms = round((time.perf_counter() - self.session_started_at) * 1000.0, 3)
                self.last_player_response_at = time.perf_counter()

                timing = {
                    "input_dispatch_ms": res["input_dispatch_ms"],
                    "game_render_ms": res["game_render_ms"],
                    "frame_times_ms": res["frame_times_ms"],
                    "inference_think_ms": inference_think_ms,
                    "wall_elapsed_ms": wall_elapsed_ms,
                }
                self._append_trace({
                    "event": "player_input",
                    "step": self.step_count,
                    "action": action,
                    "key": payload.get("key"),
                    "hold_ms": payload.get("hold_ms"),
                    "timing": timing,
                })
                return 200, {
                    "ok": True,
                    "step": self.step_count,
                    "action": action,
                    "timing": {
                        "input_dispatch_ms": res["input_dispatch_ms"],
                        "game_render_ms": res["game_render_ms"],
                        "inference_think_ms": inference_think_ms,
                        "wall_elapsed_ms": wall_elapsed_ms,
                    },
                }

            return 403, {"error": "Forbidden"}

    def _reject_violation(self, decision, op: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        count = self.enforcer.record_violation()
        record = {
            "event": "violation",
            "run_id": self.run_id,
            "op": op,
            "violation": decision.violation,
            "reason": decision.reason,
            "count": count,
        }
        if self.compliance:
            self.compliance.append(record)
        self._append_trace({"event": "compliance_violation", **record})
        limit = int(self.contract["thresholds"]["violation_suspend_after"])
        if count >= limit:
            self._suspend_session(f"violation_threshold:{decision.violation}", source="daemon")
        return 409, {
            "error": decision.reason,
            "violation": decision.violation,
            "suspended": self.session_suspended,
        }

    def _suspend_session(self, reason: str, source: str) -> None:
        self.session_suspended = True
        self.suspend_reason = reason
        self._abort_motor.set()
        record = {
            "event": "session_suspended",
            "run_id": self.run_id,
            "reason": reason,
            "source": source,
        }
        if self.compliance:
            self.compliance.append(record)
        if self.observer_dir:
            try:
                from .compliance import write_remediation_record
            except ImportError:
                from compliance import write_remediation_record
            write_remediation_record(
                self.observer_dir,
                {
                    "run_id": self.run_id,
                    "reason": reason,
                    "source": source,
                    "action": "suspend_player_session",
                    "next_step": "Preserve evidence, identify root cause, assign a bounded engineering fix, verify, then resume.",
                },
            )
        self._append_trace(record)


def _make_handler(controller: IsolatedPlaytestController, surface: str):
    expected_token = controller.player_token if surface == "player" else controller.observer_token
    prefix = f"/{surface}/"

    class ScopedHandler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _check_auth(self) -> bool:
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                controller._audit_deny(surface, self.path, "missing_bearer_token")
                return False
            token = auth[len("Bearer "):].strip()
            if not hmac.compare_digest(token, expected_token):
                controller._audit_deny(surface, self.path, "invalid_bearer_token")
                return False
            return True

        def do_GET(self) -> None:
            controller._audit_deny(surface, self.path, "get_not_allowed")
            self._send(403, {"error": "GET forbidden; use authenticated POST"})

        def do_POST(self) -> None:
            if not self._check_auth():
                self._send(403, {"error": "Forbidden: invalid or missing bearer token"})
                return

            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
                if not isinstance(body, dict):
                    raise ValueError("JSON object required")
            except Exception as exc:
                self._send(400, {"error": f"Invalid JSON: {exc}"})
                return

            if self.path.startswith(prefix):
                op = self.path[len(prefix):].strip("/")
            elif self.path == f"/{surface}":
                op = str(body.get("op", ""))
            else:
                controller._audit_deny(surface, self.path, "unknown_route")
                self._send(403, {"error": f"Route '{self.path}' is forbidden on {surface} surface"})
                return

            if "/" in op or not op:
                controller._audit_deny(surface, self.path, "invalid_op_path", op=op)
                self._send(403, {"error": "Forbidden route"})
                return

            try:
                if surface == "player":
                    code, out = controller.player_do(op, body)
                else:
                    code, out = controller.observer_do(op, body)
            except Exception as exc:
                code = 500
                # Player surface never receives internal error details.
                out = {"error": "internal error"} if surface == "player" else {
                    "error": f"{type(exc).__name__}: {exc}"
                }
            self._send(code, out)

        def log_message(self, fmt: str, *args: Any) -> None:
            pass

    return ScopedHandler


class DualSurfaceDaemon:
    """Manages the two isolated HTTP servers (Player + Observer)."""

    def __init__(
        self,
        controller: IsolatedPlaytestController,
        player_port: int = DEFAULT_PLAYER_PORT,
        observer_port: int = DEFAULT_OBSERVER_PORT,
    ) -> None:
        if player_port == LEGACY_BLOCKED_PORT or observer_port == LEGACY_BLOCKED_PORT:
            raise ValueError(f"Port {LEGACY_BLOCKED_PORT} is reserved for the active legacy playtest")
        self.controller = controller
        self.player_server = ThreadingHTTPServer(
            ("127.0.0.1", player_port), _make_handler(controller, "player")
        )
        self.observer_server = ThreadingHTTPServer(
            ("127.0.0.1", observer_port), _make_handler(controller, "observer")
        )
        self.player_port = self.player_server.server_address[1]
        self.observer_port = self.observer_server.server_address[1]
        self.controller._shutdown_callback = self.stop
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        for srv, name in ((self.player_server, "player-http"), (self.observer_server, "observer-http")):
            t = threading.Thread(target=srv.serve_forever, name=name, daemon=True)
            t.start()
            self._threads.append(t)

    def stop(self) -> None:
        for srv in (self.player_server, self.observer_server):
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("mock", "playwright"), default="playwright")
    parser.add_argument("--player-port", type=int, default=DEFAULT_PLAYER_PORT)
    parser.add_argument("--observer-port", type=int, default=DEFAULT_OBSERVER_PORT)
    parser.add_argument("--runs-dir", type=Path, default=Path("/tmp/templu-phase1-runs"))
    parser.add_argument("--chrome-path", default=None)
    parser.add_argument("--gpu-vendor-json", default=None)
    args = parser.parse_args()

    try:
        from .contract import load_contract
    except ImportError:
        from contract import load_contract
    load_contract()

    if os.environ.get("TEMPLU_REQUIRE_TOKENS", "").strip() in {"1", "true", "yes"}:
        if not os.environ.get("TEMPLU_PLAYER_TOKEN") or not os.environ.get("TEMPLU_OBSERVER_TOKEN"):
            raise SystemExit("TEMPLU_PLAYER_TOKEN and TEMPLU_OBSERVER_TOKEN must be set")

    import socket
    for port in (args.player_port, args.observer_port):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            raise SystemExit(
                f"Port {port} is already in use. Refusing to start so an existing daemon is left undisturbed. "
                "Stop that process first if you intend to replace it."
            )
        finally:
            probe.close()

    backend = (
        MockBrowserBackend()
        if args.mode == "mock"
        else PlaywrightBrowserBackend(chrome_path=args.chrome_path, gpu_vendor_json=args.gpu_vendor_json)
    )
    ctrl = IsolatedPlaytestController(backend=backend, runs_dir=args.runs_dir)
    daemon = DualSurfaceDaemon(ctrl, player_port=args.player_port, observer_port=args.observer_port)
    stopped = threading.Event()
    _orig_stop = daemon.stop

    def _stop_and_signal() -> None:
        try:
            _orig_stop()
        finally:
            try:
                backend.close()
            except Exception:
                pass
            stopped.set()

    ctrl._shutdown_callback = _stop_and_signal
    daemon.start()
    print(
        json.dumps(
            {
                "status": "ready",
                "mode": args.mode,
                "player_url": f"http://127.0.0.1:{daemon.player_port}/player",
                "observer_url": f"http://127.0.0.1:{daemon.observer_port}/observer",
                "runs_dir": str(args.runs_dir),
            }
        ),
        flush=True,
    )
    try:
        while not stopped.wait(1.0):
            pass
    except KeyboardInterrupt:
        _stop_and_signal()


if __name__ == "__main__":
    main()
