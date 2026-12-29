"""Pixel OCR for on-screen prompts, dialogue, hints, and map text."""
from __future__ import annotations

import re
from typing import Any

import pytesseract
from PIL import Image, ImageEnhance, ImageOps, ImageStat

WORD = re.compile(r"[A-Za-z]{4,}")
LEXICON = frozenset({
    "down", "hill", "door", "servants", "manor", "sable", "street", "bottom",
    "stair", "stairs", "hall", "floor", "third", "front", "square", "side",
    "hold", "loose", "pike", "sinks", "robe", "weights", "teaches", "first",
    "years", "only", "means", "home", "somebody", "pages", "blank", "paper",
    "father", "uses", "real", "ones", "open", "enter", "read", "close",
    "press", "servants", "servants", "great", "then", "your", "uncle",
    "world", "turned", "cats", "back", "stop", "here", "map",
})


def _englishish(words: list[str]) -> list[str]:
    good = []
    for word in words:
        low = word.lower()
        if not any(v in low for v in "aeiou"):
            continue
        if len(set(low)) <= 2:
            continue
        good.append(word)
    return good


def _ocr(image: Image.Image) -> tuple[list[str], str]:
    gray = ImageOps.grayscale(image)
    gray = ImageEnhance.Contrast(gray).enhance(2.0)
    text = pytesseract.image_to_string(gray, config="--psm 6")
    words = _englishish(WORD.findall(text))
    return words, " ".join(text.split())


def detect_prompt_text(image: Image.Image) -> dict[str, Any]:
    """Read visible HUD/dialogue/map text. MAP/HINT chrome alone is not a prompt."""
    w, h = image.size
    top = image.crop((int(w * 0.18), int(h * 0.05), int(w * 0.82), int(h * 0.20)))
    top_mean = ImageStat.Stat(ImageOps.grayscale(top)).mean[0]
    words, raw = _ocr(top)
    lexicon_hits = sum(1 for w in words if w.lower() in LEXICON)
    present = len(words) >= 5 and top_mean < 80 and lexicon_hits >= 3
    kind = "hint_or_dialogue" if present else None
    center = image.crop((int(w * 0.08), int(h * 0.12), int(w * 0.92), int(h * 0.88)))
    center_mean = ImageStat.Stat(ImageOps.grayscale(center)).mean[0]
    if center_mean > 140:
        map_words, map_raw = _ocr(center)
        map_hits = sum(1 for w in map_words if w.lower() in LEXICON)
        if len(map_words) >= 8 and map_hits >= 3:
            present = True
            kind = "map_or_parchment"
            words = map_words
            raw = map_raw
    bottom = image.crop((int(w * 0.12), int(h * 0.78), int(w * 0.88), int(h * 0.98)))
    bottom_words, bottom_raw = _ocr(bottom)
    joined = " ".join(bottom_words).lower()
    if "[e]" in bottom_raw.lower() or "press e" in joined or any(tok in joined for tok in ("open", "enter", "read")):
        if len(bottom_words) >= 2:
            present = True
            kind = kind or "interact_prompt"
            words = words or bottom_words
            raw = raw or bottom_raw
    return {
        "present": present,
        "kind": kind,
        "words": words,
        "text": raw if present else "",
        "top_mean": top_mean,
        "center_mean": center_mean,
    }
