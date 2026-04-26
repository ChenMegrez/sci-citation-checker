from __future__ import annotations
import re
from abc import ABC, abstractmethod
from typing import List

from models.result import CitationResult


class BaseCitationChecker(ABC):

    def check_all(self, raw_input: str) -> List[CitationResult]:
        citations = self._split_citations(raw_input)
        return [self.check(c, i + 1) for i, c in enumerate(citations)]

    def _split_citations(self, text: str) -> List[str]:
        blocks = re.split(r"\n{2,}", text.strip())
        return [b.strip().replace("\n", " ") for b in blocks if b.strip()]

    @abstractmethod
    def check(self, text: str, index: int) -> CitationResult: ...

    @staticmethod
    def _has_cjk_punctuation(text: str) -> bool:
        cjk_puncts = "，。；：""''（）【】、！？·…—"
        return any(ch in text for ch in cjk_puncts)

    @staticmethod
    def _has_fullwidth(text: str) -> bool:
        return any("！" <= ch <= "～" for ch in text)
