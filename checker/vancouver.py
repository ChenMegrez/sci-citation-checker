from __future__ import annotations
import re
from typing import List, Optional

from .base import BaseCitationChecker
from models.result import CitationResult, FieldError

# Vancouver 格式：Smith AB, Jones CD. Title sentence. J Abbrev. 2023;388(5):456-462.
_FULL = re.compile(
    r"^(?P<authors>.+?)\."          # 作者段，以第一个 . 结尾
    r"\s*(?P<title>.+?)\."          # 标题
    r"\s*(?P<journal>.+?)\."        # 期刊缩写
    r"\s*(?P<year>\d{4})"           # 年份
    r"\s*;(?P<vol>\d+)"             # ;卷号
    r"\s*(?:\((?P<issue>[^)]+)\))?" # (期号) 可选
    r"\s*:(?P<pages>[\w–\-]+)"      # :页码
    r"\s*\.\s*$",                   # 结尾句点
    re.DOTALL,
)
_AUTHOR_UNIT = re.compile(r"^[A-Z][a-z\-\']+\s+[A-Z]{1,3}$")
_YEAR = re.compile(r"^(?:19|20)\d{2}$")
_PAGES = re.compile(r"^\d+[\-–]\d+$|^\d+$")


class VancouverChecker(BaseCitationChecker):

    def _split_citations(self, text: str) -> List[str]:
        numbered = re.split(r"(?m)(?=^\d+\.\s+[A-Z])", text.strip())
        if len(numbered) > 1:
            return [b.strip() for b in numbered if b.strip()]
        return super()._split_citations(text)

    def check(self, text: str, index: int) -> CitationResult:
        errors: List[FieldError] = []
        warnings: List[FieldError] = []

        if self._has_cjk_punctuation(text) or self._has_fullwidth(text):
            errors.append(FieldError(
                field="punctuation",
                message="检测到中文标点或全角字符",
                suggestion="请将所有标点替换为英文半角标点",
            ))

        clean = re.sub(r"^\d+\.\s+", "", text.strip())
        # 替换中文标点为英文以便正则能继续匹配
        clean_ascii = (clean
            .replace("，", ",").replace("。", ".").replace("；", ";")
            .replace("：", ":").replace("（", "(").replace("）", ")")
            .replace("‘", "'").replace("’", "'")
            .replace("“", '"').replace("”", '"'))

        m = _FULL.match(clean_ascii)
        if not m:
            errors.append(FieldError(
                field="structure",
                message="整体结构不符合 Vancouver 格式",
                suggestion="期望格式：Smith AB, Jones CD. Title. J Abbrev. 2023;388(5):456-462.",
            ))
            return CitationResult(index, text, "Vancouver", False, errors, warnings)

        self._check_authors(m.group("authors"), errors, warnings)
        self._check_year(m.group("year"), errors)
        self._check_journal(m.group("journal"), warnings)
        self._check_pages(m.group("pages"), errors)

        passed = len(errors) == 0
        corrected = None if passed else self._correct(text)
        return CitationResult(index, text, "Vancouver", passed, errors, warnings, corrected)

    def _correct(self, raw_text: str) -> Optional[str]:
        text = re.sub(r"^\d+\.\s+", "", raw_text.strip())
        text = (text
            .replace("，", ",").replace("。", ".").replace("；", ";")
            .replace("：", ":").replace("（", "(").replace("）", ")")
            .replace(""", '"').replace(""", '"'))
        # 找 ". [Title Word]" 位置（标题起始），之前的是作者段
        title_start = re.search(r"\.\s+[A-Z][a-z]+\b", text)
        if title_start:
            author_part = text[:title_start.start()]
            rest = text[title_start.start():]
            # 1. 去掉姓后的逗号：Smith, AB → Smith AB
            author_part = re.sub(r"([A-Z][a-z\-\']+),\s*([A-Z])", r"\1 \2", author_part)
            # 2. 去掉名缩写里的句点：A.B. → AB, A. → A
            author_part = re.sub(r"\b([A-Z])\.(\s*)", lambda m: m.group(1), author_part)
            # 3. 压缩多余空格
            author_part = re.sub(r"\s+", " ", author_part).strip()
            text = author_part + rest
        return text.strip()

    def _fix_authors(self, author_str: str) -> str:
        has_etal = bool(re.search(r"et al\.?", author_str, re.I))
        clean = re.sub(r",?\s*et al\.?\s*$", "", author_str, flags=re.I).strip()

        fixed = []
        # 切分候选作者（按逗号，但要小心 "Smith, AB" 也含逗号）
        # 策略：如果逗号后紧跟大写字母+小写，认为是新作者
        parts = re.split(r",\s*(?=[A-Z][a-z])", clean)
        for part in parts:
            # 每个 part 可能是 "Smith AB" 或 "Smith, AB" 或 "Smith, A.B." 等
            part = part.strip().rstrip(",").strip()
            # 去掉姓后的逗号
            part = re.sub(r"^([A-Z][a-z\-\']+),\s*", r"\1 ", part)
            # 去掉名缩写里的句点
            part = re.sub(r"([A-Z])\.", r"\1", part)
            # 压缩多余空格
            part = re.sub(r"\s+", " ", part).strip()
            if part:
                fixed.append(part)

        result = ", ".join(fixed)
        if has_etal:
            result += " et al."
        return result

    def _check_authors(self, author_str: str, errors, warnings):
        cleaned = re.sub(r",?\s*et al\.?\s*$", "", author_str, flags=re.I).strip()
        # 直接检查原始格式，不预先规范化
        parts = re.split(r",\s*(?=[A-Z][a-z])", cleaned)
        bad = []
        for part in parts:
            part = part.strip().rstrip(",")
            if part and not _AUTHOR_UNIT.match(part):
                bad.append(part)
        if bad:
            errors.append(FieldError(
                field="author",
                message=f"作者格式错误：「{bad[0]}」等 {len(bad)} 处",
                suggestion="Vancouver 格式：Surname AB（姓全拼，名首字母缩写，无句点，无逗号）",
            ))

    def _check_year(self, year_str: str, errors):
        if not _YEAR.match(year_str.strip()):
            errors.append(FieldError(
                field="year",
                message=f"年份格式错误：「{year_str}」",
                suggestion="年份应为四位数字，如 2023",
            ))

    def _check_journal(self, journal: str, warnings):
        j = journal.strip()
        words = j.split()
        long_words = [w for w in words if len(w) > 5 and w[0].isupper() and w.lower() not in ("international", "journal")]
        if long_words:
            warnings.append(FieldError(
                field="journal",
                message=f"期刊名可能未使用 NLM 标准缩写：「{j}」",
                suggestion="请查阅 NLM Catalog (https://www.ncbi.nlm.nih.gov/nlmcatalog) 确认缩写",
            ))

    def _check_pages(self, pages: str, errors):
        p = pages.strip()
        if not _PAGES.match(p):
            errors.append(FieldError(
                field="pages",
                message=f"页码格式错误：「{p}」",
                suggestion="页码格式：起页-末页（如 456-462）或单页码（如 e12345）",
            ))
