"""Visual place recognition from pixels only."""
from __future__ import annotations

from typing import Any

import cv2
import numpy as np
from PIL import Image

from .tracker import pil_to_bgr


def dhash(image: Image.Image, size: int = 16) -> str:
    gray = image.convert("L").resize((size + 1, size))
    pixels = np.asarray(gray, dtype=np.int16)
    bits = pixels[:, 1:] > pixels[:, :-1]
    return "".join("1" if b else "0" for b in bits.flatten())


def hamming(a: str, b: str) -> int:
    n = min(len(a), len(b))
    return sum(x != y for x, y in zip(a[:n], b[:n])) + abs(len(a) - len(b))


def orb_signature(image: Image.Image) -> list[int] | None:
    gray = cv2.cvtColor(pil_to_bgr(image), cv2.COLOR_BGR2GRAY)
    orb = cv2.ORB_create(300)
    _, des = orb.detectAndCompute(gray, None)
    if des is None:
        return None
    # Compact bag: mean descriptor bytes.
    return [int(x) for x in des.mean(axis=0).tolist()]


def same_place(a: dict[str, Any], b: dict[str, Any], hash_tol: int = 28) -> bool:
    # dHash is the place key. Mean ORB descriptors were too coarse and matched
    # unrelated rooms, so they are stored for inspection only.
    return hamming(a["dhash"], b["dhash"]) <= hash_tol


def fingerprint(image: Image.Image) -> dict[str, Any]:
    return {"dhash": dhash(image), "orb": orb_signature(image)}
