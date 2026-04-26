from __future__ import annotations
import re
from typing import List

from .vancouver import VancouverChecker
from .apa7 import APA7Checker
from .ieee import IEEEChecker
from .nature import NatureChecker

_DETECTORS = {
    "IEEE":      re.compile(r"^\[\d+\]", re.MULTILINE),
    "Vancouver": re.compile(r";\s*\d+\s*[\(:]"),
    "APA7":      re.compile(r"\(\d{4}[a-z]?\)\."),
    "Nature":    re.compile(r"\d+,\s*[\d\w–\-]+\s*\(\d{4}\)"),
}

_CHECKERS = {
    "Vancouver": VancouverChecker(),
    "APA7":      APA7Checker(),
    "IEEE":      IEEEChecker(),
    "Nature":    NatureChecker(),
}


def detect_format(text: str) -> str:
    sample = "\n".join(text.strip().splitlines()[:10])
    scores = {fmt: 0 for fmt in _DETECTORS}
    for fmt, pat in _DETECTORS.items():
        if pat.search(sample):
            scores[fmt] += 1
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "Vancouver"


def check(text: str, format_type: str = "auto") -> dict:
    detected = format_type
    if format_type == "auto":
        detected = detect_format(text)

    if detected not in _CHECKERS:
        return {"error": f"不支持的格式：{detected}"}

    checker = _CHECKERS[detected]
    results = checker.check_all(text)

    return {
        "detected_format": detected,
        "total": len(results),
        "passed": sum(1 for r in results if r.passed),
        "failed": sum(1 for r in results if not r.passed),
        "results": [r.to_dict() for r in results],
    }
