from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class FieldError:
    field: str
    message: str
    suggestion: str = ""

    def to_dict(self) -> dict:
        d = {"field": self.field, "message": self.message}
        if self.suggestion:
            d["suggestion"] = self.suggestion
        return d


@dataclass
class CitationResult:
    index: int
    raw_text: str
    format_type: str
    passed: bool
    errors: List[FieldError] = field(default_factory=list)
    warnings: List[FieldError] = field(default_factory=list)
    corrected: Optional[str] = None  # 自动修正后的引用文本

    def to_dict(self) -> dict:
        d = {
            "index": self.index,
            "raw_text": self.raw_text,
            "format_type": self.format_type,
            "passed": self.passed,
            "errors": [e.to_dict() for e in self.errors],
            "warnings": [w.to_dict() for w in self.warnings],
        }
        if self.corrected:
            d["corrected"] = self.corrected
        return d
