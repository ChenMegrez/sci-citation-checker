from __future__ import annotations
import re
from typing import List, Optional

from .base import BaseCitationChecker
from models.result import CitationResult, FieldError

# Nature: Smith, A. B., Jones, C. D. & Brown, E. F. Title sentence. Nat. Med. 29, 1234-1240 (2023).
_FULL = re.compile(
    r"^(?P<authors>.+?)\."
    r"\s*(?P<title>.+?)\."
    r"\s*(?P<journal>.+?)"
    r"\s*(?P<vol>\d+),\s*"
    r"(?P<pages>[\d\w–\- ]+?)"
    r"\s*\((?P<year>\d{4})\)"
    r"\s*\.?\s*$",
    re.DOTALL,
)
_YEAR = re.compile(r"^(?:19|20)\d{2}$")


class NatureChecker(BaseCitationChecker):

    def check(self, text: str, index: int) -> CitationResult:
        errors: List[FieldError] = []
        warnings: List[FieldError] = []

        if self._has_cjk_punctuation(text) or self._has_fullwidth(text):
            errors.append(FieldError(
                field="punctuation",
                message="检测到中文标点或全角字符",
                suggestion="请将所有标点替换为英文半角标点",
            ))

        clean_ascii = (text.strip()
            .replace("，", ",").replace("。", ".").replace("；", ";")
            .replace("：", ":").replace("（", "(").replace("）", ")")
            .replace("'", "'").replace("'", "'")
            .replace(""", '"').replace(""", '"'))

        m = _FULL.match(clean_ascii)
        if not m:
            errors.append(FieldError(
                field="structure",
                message="整体结构不符合 Nature 格式",
                suggestion="期望格式：Smith, A. B. & Jones, C. D. Title. Nat. Med. 29, 1234-1240 (2023).",
            ))
            return CitationResult(index, text, "Nature", False, errors, warnings)

        self._check_authors(m.group("authors"), errors, warnings)
        self._check_year(m.group("year"), errors)
        self._check_journal(m.group("journal"), warnings)

        passed = len(errors) == 0
        corrected = None if passed else self._correct(text.strip())
        return CitationResult(index, text, "Nature", passed, errors, warnings, corrected)

    def _correct(self, raw_text: str) -> str:
        text = (raw_text
            .replace("，", ",").replace("。", ".").replace("；", ";")
            .replace("：", ":").replace("（", "(").replace("）", ")"))
        # 找到 ". Title" 前的作者块，修正 & 连接符
        title_start = re.search(r"\.\s+[A-Z][a-z]+\b", text)
        if title_start:
            authors = text[:title_start.start()]
            rest    = text[title_start.start():]
            if re.search(r",\s*[A-Z][a-z]", authors) and "&" not in authors:
                authors = re.sub(
                    r",\s*([A-Z][a-z\-\']+,\s+[A-Z]\.[^,&]*)$",
                    r" & \1", authors
                )
            text = authors + rest
        return text.strip()

    def _fix_authors(self, author_str: str) -> str:
        has_etal = bool(re.search(r"et al\.", author_str, re.I))
        clean = re.sub(r",?\s*et al\.?\s*$", "", author_str, flags=re.I).strip()

        # 统一 & 连接符前后空格
        clean = re.sub(r"\s*&\s*", " & ", clean)

        # 如果有多个作者但没有 &，在最后一个作者前插入 &
        if re.search(r",\s*[A-Z][a-z]", clean) and "&" not in clean:
            # 找最后一个 ", Surname" 位置，替换为 " & Surname"
            clean = re.sub(r",\s*([A-Z][a-z\-\']+,\s+[A-Z]\.[^\,&]*)$", r" & \1", clean)

        if has_etal:
            clean += " et al."
        return clean

    def _check_authors(self, author_str: str, errors, warnings):
        has_etal = bool(re.search(r"et al\.", author_str, re.I))
        cleaned = re.sub(r",?\s*et al\.?\s*$", "", author_str, flags=re.I).strip()

        if "," in cleaned and "&" not in cleaned and not has_etal:
            errors.append(FieldError(
                field="author",
                message="Nature 格式多作者末位应使用 '&' 连接",
                suggestion="例：Smith, A. B., Jones, C. D. & Brown, E. F.",
            ))

        parts = re.split(r",\s*(?=[A-Z][a-z])", cleaned)
        for i in range(0, len(parts) - 1, 2):
            candidate = (parts[i] + ", " + parts[i + 1]).strip() if i + 1 < len(parts) else parts[i].strip()
            candidate = candidate.rstrip("&").strip()
            if candidate and not re.match(r"^[A-Z][a-z\-\']+,\s+[A-Z]", candidate):
                errors.append(FieldError(
                    field="author",
                    message=f"Nature 作者格式错误：「{candidate}」",
                    suggestion="Nature 格式：Surname, A. B.（姓全拼，逗号，名首字母带句点）",
                ))
                break

    def _check_year(self, year_str: str, errors):
        if not _YEAR.match(year_str.strip()):
            errors.append(FieldError(
                field="year",
                message=f"年份格式错误：「{year_str}」",
                suggestion="Nature 年份在括号内，如 (2023)",
            ))

    def _check_journal(self, journal: str, warnings):
        j = journal.strip()
        words = j.split()
        long_words = [w for w in words if len(w) > 6 and w[0].isupper() and "." not in w]
        if long_words:
            warnings.append(FieldError(
                field="journal",
                message=f"期刊名可能未使用缩写：「{j}」",
                suggestion="Nature 系列期刊使用缩写，如 'Nat. Med.' 或 'Nature' 等",
            ))
