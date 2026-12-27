"""Dates and labels for posts by page language: English, or Russian for <html lang="ru">."""
from datetime import datetime
import re

RU_MONTHS = ("января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа",
             "сентября", "октября", "ноября", "декабря")
LABELS = {
    "en": {"contents": "Contents", "related": "Related posts", "previous": "Previous", "next": "Next",
           "more": "More posts", "tags": "Tags", "minutes": "min read"},
    "ru": {"contents": "Содержание", "related": "Похожие статьи", "previous": "Назад", "next": "Дальше",
           "more": "Другие статьи", "tags": "Темы", "minutes": "мин чтения"},
}


def page_language(html: str) -> str:
    """Return "ru" or "en" from the lang attribute of <html>."""
    m = re.search(r'<html[^>]*\blang="([a-z]+)"', html)
    lang = m.group(1) if m else "en"
    if lang not in LABELS:
        raise SystemExit(f"no labels for page language {lang!r}")
    return lang


def parse_date(value: str) -> datetime:
    """Read a visible post date: "Dec 27, 2026" or "27 декабря 2026"."""
    m = re.fullmatch(r"(\d{1,2}) ([а-я]+) (\d{4})", value.strip())
    if m and m.group(2) in RU_MONTHS:
        return datetime(int(m.group(3)), RU_MONTHS.index(m.group(2)) + 1, int(m.group(1)))
    return datetime.strptime(value.strip(), "%b %d, %Y")
