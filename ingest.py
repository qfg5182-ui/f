"""Build a page-level SQLite FTS index from the Ministry of Education PDF."""
from __future__ import annotations
import os
import re
import sqlite3
from pathlib import Path
import fitz

PDF_PATH = Path(os.getenv("TEXTBOOK_PDF", "/data/textbook.pdf"))
DB_PATH = Path(os.getenv("TEXTBOOK_DB", "/data/textbook.sqlite"))

FOOTER_PATTERNS = [
    re.compile(r"Ministry\s+of\s+Education\s+([0-9]{1,3})", re.I),
    re.compile(r"Student\s+Module\s+([0-9]{1,3})", re.I),
]

def printed_page_number(text: str) -> int | None:
    """Return a printed page only when a recognizable footer supports it."""
    tail = text[-1800:]
    for pattern in FOOTER_PATTERNS:
        matches = list(pattern.finditer(tail))
        if matches:
            return int(matches[-1].group(1))
    # Some layouts place the page number alone after the footer text.
    lines = [line.strip() for line in tail.splitlines() if line.strip()]
    for line in reversed(lines[-8:]):
        if re.fullmatch(r"[0-9]{1,3}", line):
            value = int(line)
            if 1 <= value <= 500:
                return value
    return None

def build_index() -> int:
    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"Textbook PDF not found at {PDF_PATH}. Mount the official Grade 11 Student Module there."
        )
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(PDF_PATH)
    con = sqlite3.connect(DB_PATH)
    try:
        con.executescript("""
            DROP TABLE IF EXISTS textbook_pages;
            DROP TABLE IF EXISTS textbook_fts;
            CREATE TABLE textbook_pages (
                pdf_page INTEGER PRIMARY KEY,
                printed_page INTEGER,
                text TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE textbook_fts USING fts5(
                text, content='textbook_pages', content_rowid='pdf_page', tokenize='unicode61'
            );
        """)
        rows = []
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text", sort=True).strip()
            if not text:
                continue
            rows.append((index, printed_page_number(text), text))
        con.executemany(
            "INSERT INTO textbook_pages(pdf_page, printed_page, text) VALUES (?, ?, ?)", rows
        )
        con.execute("INSERT INTO textbook_fts(textbook_fts) VALUES ('rebuild')")
        con.commit()
        return len(rows)
    finally:
        con.close()
        doc.close()

if __name__ == "__main__":
    count = build_index()
    print(f"Indexed {count} text-bearing PDF pages into {DB_PATH}")
