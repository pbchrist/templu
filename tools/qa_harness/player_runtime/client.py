"""Player-surface HTTP client. Holds only the player token."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


class PlayerClient:
    def __init__(self, base_url: str, token: str, timeout_s: float = 20.0) -> None:
        if os.environ.get("TEMPLU_OBSERVER_TOKEN"):
            raise RuntimeError("Runtime Player process must not receive TEMPLU_OBSERVER_TOKEN")
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout_s = timeout_s

    def post(self, op: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        payload = json.dumps(body or {}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/player/{op}",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"error": raw}
            return err.code, parsed

    def screenshot(self, name: str, include_base64: bool = True) -> dict[str, Any]:
        code, body = self.post("screenshot", {"name": name, "include_base64": include_base64})
        if code != 200:
            raise RuntimeError(f"screenshot failed: {code} {body}")
        return body

    def motor(self, body: dict[str, Any]) -> dict[str, Any]:
        code, resp = self.post("motor", body)
        if code != 200:
            raise RuntimeError(f"motor failed: {code} {resp}")
        return resp

    def input(self, body: dict[str, Any]) -> dict[str, Any]:
        code, resp = self.post("input", body)
        if code != 200:
            raise RuntimeError(f"input failed: {code} {resp}")
        return resp
