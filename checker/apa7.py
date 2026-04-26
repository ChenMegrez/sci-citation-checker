from __future__ import annotations
import re
from typing import List, Optional

from .base import BaseCitationChecker
from models.result import CitationResult, FieldError

# APA 7th: Smith, A. B., & Jones, C. D. (2023). Title. Journal Name, 388(5), 456-462. https://doi.org/...
_FULL = re.compile(
    r"^(?P<authors>.+?)\."
    r"\s*\((?P<year>\d{4}[a-z]?)\)\."
    r"\s*(?P<title>.+?)\."
    r"\s*(?P<journal>.+?)"
    r",\s*(?P<vol>\d+)"
    r"(?:\((?P<issue>[^)]+)\))?"
    r",\s*(?P<pages>[\w–\- ]+?)"
    r"(?:\.\s*(?P<doi>https?://doi\.org/\S+))?"
    r"\s*\.?\s*$",
    re.DOTALL,
)
_AUTHOR_UNIT = re.compile(r"^[A-Z][a-z\-\'\.]+,\s+[A-Z]\.\s*(?:[A-Z]\.\s*)?$")
_YEAR = re.compile(r"^(?:19|20)\d{2}[a-z]?$")
_DOI = re.compile(r"10\.\d{4,}/\S+")


class APA7Checker(BaseCitationChecker):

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
            .replace("’", "'").replace("‘", "'")
            .replace("“", '"').replace("”", '"'))

        m = _FULL.match(clean_ascii)
        if not m:
            errors.append(FieldError(
                field="structure",
                message="整体结构不符合 APA 7th 格式",
                suggestion="期望格式：Smith, A. B., & Jones, C. D. (2023). Title. Journal Name, 388(5), 456-462. https://doi.org/...",
            ))
            return CitationResult(index, text, "APA7", False, errors, warnings)

        self._check_authors(m.group("authors"), errors, warnings)
        self._check_journal(m.group("journal"), warnings)
        self._check_doi(m.group("doi"), warnings)

        passed = len(errors) == 0
        corrected = None if passed else self._correct(text.strip())
        return CitationResult(index, text, "APA7", passed, errors, warnings, corrected)

    def _correct(self, raw_text: str) -> str:
        text = (raw_text
            .replace("，", ",").replace("。", ".").replace("；", ";")
            .replace("：", ":").replace("（", "(").replace("）", ")"))
        # 找 (Year) 位置，其前为作者块
        year_m = re.search(r"\(\d{4}[a-z]?\)\.", text)
        if year_m:
            authors = text[:year_m.start()].rstrip(". ")
            rest    = text[year_m.start():]
            if re.search(r",\s*[A-Z][a-z]", authors) and "&" not in authors:
                authors = re.sub(
                    r",\s*([A-Z][a-z\-\']+,\s+[A-Z]\.[^,&]*)$",
                    r", & \1", authors
                )
            text = authors + ". " + rest
        return text.strip()

    def _fix_authors(self, author_str: str) -> str:
        # 统一 & 号前的逗号，去掉多余空格
        clean = re.sub(r"\s*&\s*", " & ", author_str.strip())
        # 保证最后一个作者前有 & （如果多于一个作者且无 &）
        if re.search(r",\s*[A-Z][a-z]", clean) and "&" not in clean:
            # 找到最后一个逗号+作者，插入 &
            clean = re.sub(r",\s*([A-Z][a-z\-\']+,\s+[A-Z]\.)(\s*$)", r", & \1\2", clean)
        return clean

    def _check_authors(self, author_str: str, errors, warnings):
        if "et al." in author_str:
            warnings.append(FieldError(
                field="author",
                message="APA 7th 参考文献列表不使用 'et al.'",
                suggestion="超过 20 位作者时格式：前19位, ..., 最后一位",
            ))
            return

        if re.search(r",\s*[A-Z]", author_str) and "&" not in author_str:
            errors.append(FieldError(
                field="author",
                message="多作者时最后一位作者前应使用 '&'",
                suggestion="例：Smith, A. B., Jones, C. D., & Brown, E. F.",
            ))

        clean = re.sub(r",?\s*&\s*", ", ", author_str)
        parts = re.split(r",\s*(?=[A-Z][a-z])", clean)
        bad = []
        for i in range(0, len(parts) - 1, 2):
            candidate = (parts[i] + ", " + parts[i + 1]).strip() if i + 1 < len(parts) else parts[i].strip()
            if candidate and not re.match(r"^[A-Z][a-z\-\']+,\s+[A-Z]", candidate):
                bad.append(candidate)
        if bad:
            errors.append(FieldError(
                field="author",
                message=f"作者格式可能有误：「{bad[0]}」",
                suggestion="APA 7th 格式：Surname, A. B.（姓全拼，逗号，名首字母带句点）",
            ))

    def _check_journal(self, journal: str, warnings):
        j = journal.strip()
        abbrev_words = [w for w in j.split() if re.match(r"^[A-Z]{1,3}\.?$", w)]
        if abbrev_words:
            warnings.append(FieldError(
                field="journal",
                message=f"APA 7th 期刊名应使用全称，疑似缩写：「{j}」",
                suggestion="APA 格式要求期刊名全称，如 'New England Journal of Medicine'",
            ))

    def _check_doi(self, doi: Optional[str], warnings):
        if doi is None:
            warnings.append(FieldError(
                field="doi",
                message="建议添加 DOI",
                suggestion="APA 7th 推荐格式：https://doi.org/10.xxxx/xxxxx",
            ))
        elif not _DOI.search(doi):
            warnings.append(FieldError(
                field="doi",
                message=f"DOI 格式可能有误：「{doi}」",
                suggestion="正确格式：https://doi.org/10.xxxx/xxxxx",
            ))
