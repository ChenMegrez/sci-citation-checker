from __future__ import annotations
import re
from typing import List, Optional

from .base import BaseCitationChecker
from models.result import CitationResult, FieldError

# IEEE: [1] A. B. Smith and C. D. Jones, "Title," J. Name, vol. 70, no. 5, pp. 1234-1240, May 2023.
_QUOTE = '[“”"]'   # 中文左右引号 + 英文直引号
_NOT_QUOTE = '[^“”"]'

_FULL = re.compile(
    r"^\[(?P<num>\d+)\]\s+"
    r"(?P<authors>.+?),\s*"
    + _QUOTE + r"(?P<title>" + _NOT_QUOTE + r"+)" + _QUOTE + r",?\s*"
    r"(?P<journal>[^,]+),\s*"
    r"vol\.\s*(?P<vol>[\w\-]+),\s*"
    r"no\.\s*(?P<no>[\w\-]+),\s*"
    r"pp\.\s*(?P<pages>[\d\w–\-]+),\s*"
    r"(?:(?P<month>[A-Z][a-z]+\.?)\s+)?"
    r"(?P<year>\d{4})\.\s*$",
    re.IGNORECASE,
)
_AUTHOR_UNIT = re.compile(r"^[A-Z]\.\s*(?:[A-Z]\.\s*)?[A-Z][a-z\-\']+$")
_MONTH = re.compile(r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?$", re.I)
_YEAR = re.compile(r"^(?:19|20)\d{2}$")


class IEEEChecker(BaseCitationChecker):

    def _split_citations(self, text: str) -> List[str]:
        parts = re.split(r"(?=\[\d+\])", text.strip())
        result = [p.strip() for p in parts if p.strip()]
        if len(result) > 1:
            return result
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

        if not re.match(r"^\[\d+\]", text.strip()):
            errors.append(FieldError(
                field="structure",
                message="IEEE 格式要求以 [数字] 编号开头",
                suggestion='格式：[1] A. Author, "Title," J. Name, vol. x, no. x, pp. xx-xx, Month Year.',
            ))

        # 中文引号检查
        if "“" in text or "”" in text:
            errors.append(FieldError(
                field="title",
                message="检测到中文引号，应使用英文直引号",
                suggestion='请使用英文直引号 " "',
            ))
        elif '"' not in text:
            errors.append(FieldError(
                field="title",
                message="IEEE 格式要求标题用英文双引号括起",
                suggestion='正确格式："Title of the paper,"',
            ))

        m = _FULL.match(text.strip())
        if not m:
            if not errors:
                errors.append(FieldError(
                    field="structure",
                    message="整体结构不符合 IEEE 格式",
                    suggestion='期望格式：[1] A. B. Smith and C. D. Jones, "Title," J. Name, vol. 70, no. 5, pp. 1234-1240, May 2023.',
                ))
            return CitationResult(index, text, "IEEE", False, errors, warnings)

        self._check_authors(m.group("authors"), errors, warnings)
        self._check_month(m.group("month"), warnings)
        self._check_year(m.group("year"), errors)

        passed = len(errors) == 0
        corrected = None if passed else self._correct(text.strip())
        return CitationResult(index, text, "IEEE", passed, errors, warnings, corrected)

    def _correct(self, raw_text: str) -> str:
        text = raw_text.replace("“", '"').replace("”", '"')
        text = text.replace("，", ",").replace("。", ".")
        # 找到引号前的作者块，在最后一位作者前加 " and "
        quote_m = re.search(r',\s*"', text)
        if quote_m:
            authors_raw = text[:quote_m.start()].strip()
            rest = text[quote_m.start():]
            if "," in authors_raw and " and " not in authors_raw.lower():
                last_comma = authors_raw.rfind(",")
                # 若最后一个逗号前只有一个作者（无其他逗号），直接用 " and "
                before_last = authors_raw[:last_comma]
                if "," not in before_last:
                    authors_fixed = before_last + " and" + authors_raw[last_comma + 1:]
                else:
                    authors_fixed = authors_raw[:last_comma] + ", and" + authors_raw[last_comma + 1:]
                text = authors_fixed + rest
        return text.strip()

    def _fix_authors(self, author_str: str) -> str:
        parts = re.split(r"\s+and\s+", author_str.strip(), flags=re.I)
        all_authors = []
        for part in parts:
            sub = [s.strip().rstrip(",") for s in re.split(r",\s*(?=[A-Z]\.)", part)]
            all_authors.extend(sub)

        if len(all_authors) > 1:
            return ", ".join(all_authors[:-1]) + ", and " + all_authors[-1]
        return all_authors[0] if all_authors else author_str

    def _check_authors(self, author_str: str, errors, warnings):
        parts = re.split(r"\s+and\s+|,\s*(?=[A-Z]\.)", author_str.strip())
        bad = []
        for part in parts:
            part = part.strip().rstrip(",")
            if part and not _AUTHOR_UNIT.match(part):
                bad.append(part)
        if bad:
            errors.append(FieldError(
                field="author",
                message=f"IEEE 作者格式错误：{bad[0]}",
                suggestion="IEEE 格式：A. B. Surname（名缩写在前，带句点，姓在后）",
            ))

        if "," in author_str and " and " not in author_str.lower():
            errors.append(FieldError(
                field="author",
                message="IEEE 多作者末尾应使用 ' and ' 连接最后一位作者",
                suggestion="例：A. Smith, B. Jones, and C. Brown",
            ))

    def _check_month(self, month: Optional[str], warnings):
        if month and not _MONTH.match(month):
            warnings.append(FieldError(
                field="month",
                message=f"月份缩写格式可能有误：{month}",
                suggestion="IEEE 使用三字母缩写：Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct, Nov, Dec",
            ))

    def _check_year(self, year_str: str, errors):
        if not _YEAR.match(year_str.strip()):
            errors.append(FieldError(
                field="year",
                message=f"年份格式错误：{year_str}",
                suggestion="年份应为四位数字，如 2023",
            ))
