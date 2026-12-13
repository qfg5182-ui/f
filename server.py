"""Read-only MCP retrieval server for Fetataw's Grade 11 textbook."""
from __future__ import annotations
import os
import re
import sqlite3
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from ingest import build_index, DB_PATH

mcp = FastMCP("Fetataw Grade 11 Textbook Retrieval")


def db() -> sqlite3.Connection:
    if not DB_PATH.exists():
        build_index()
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def safe_fts_query(query: str) -> str:
    terms = re.findall(r"[\w-]+", query, flags=re.UNICODE)
    if not terms:
        return ""
    # Prefix matching helps students find partial textbook terms without accepting raw FTS syntax.
    return " AND ".join('"' + term.replace('"', '""') + '"*' for term in terms[:12])


@mcp.tool()
def search_textbook(query: str, limit: int = 5, printed_page_start: int | None = None,
                    printed_page_end: int | None = None) -> dict:
    """Search the official Grade 11 Student Module and return short, page-labelled excerpts.

    Use the student's topic or textbook phrase as query. Optional printed page bounds
    narrow retrieval to a unit. Returned excerpts are evidence, not a substitute for
    reading the full relevant passage.
    """
    q = safe_fts_query(query)
    if not q:
        return {"matches": [], "message": "Enter a topic or phrase to search."}
    limit = max(1, min(int(limit), 10))
    clauses = ["textbook_fts MATCH ?"]
    params: list[object] = [q]
    if printed_page_start is not None:
        clauses.append("p.printed_page >= ?")
        params.append(int(printed_page_start))
    if printed_page_end is not None:
        clauses.append("p.printed_page <= ?")
        params.append(int(printed_page_end))
    params.append(limit)
    sql = f"""
      SELECT p.pdf_page, p.printed_page,
             snippet(textbook_fts, 0, '⟦', '⟧', ' … ', 26) AS excerpt
      FROM textbook_fts JOIN textbook_pages p ON p.pdf_page = textbook_fts.rowid
      WHERE {' AND '.join(clauses)}
      ORDER BY bm25(textbook_fts)
      LIMIT ?
    """
    with db() as con:
        rows = con.execute(sql, params).fetchall()
    return {
        "matches": [
            {
                "excerpt": row["excerpt"],
                "pdf_page": row["pdf_page"],
                "printed_page": row["printed_page"],
                "citation": (f"Grade 11 Student Module, printed p. {row['printed_page']}"
                             if row["printed_page"] is not None
                             else f"Grade 11 Student Module, PDF page {row['pdf_page']} (printed page unverified)"),
            } for row in rows
        ],
        "count": len(rows),
        "note": "Verify the full passage with get_textbook_pages before composing a textbook-specific answer."
    }


@mcp.tool()
def get_textbook_pages(pdf_page_start: int, pdf_page_end: int | None = None) -> dict:
    """Retrieve complete text for a small contiguous PDF page range with page labels.

    PDF page numbers are 1-based viewer pages. Keep ranges to at most 4 pages per call.
    Printed page numbers are included only when detected in the page footer.
    """
    start = max(1, int(pdf_page_start))
    end = max(start, int(pdf_page_end if pdf_page_end is not None else start))
    if end - start > 3:
        return {"error": "Retrieve at most four PDF pages per call."}
    with db() as con:
        rows = con.execute(
            "SELECT pdf_page, printed_page, text FROM textbook_pages WHERE pdf_page BETWEEN ? AND ? ORDER BY pdf_page",
            (start, end),
        ).fetchall()
    return {
        "pages": [
            {
                "pdf_page": row["pdf_page"],
                "printed_page": row["printed_page"],
                "text": row["text"][:12000],
                "citation": (f"Grade 11 Student Module, printed p. {row['printed_page']}"
                             if row["printed_page"] is not None
                             else f"Grade 11 Student Module, PDF page {row['pdf_page']} (printed page unverified)"),
            } for row in rows
        ],
        "count": len(rows),
    }


@mcp.tool()
def textbook_index_status() -> dict:
    """Return basic index status without exposing the full textbook."""
    if not DB_PATH.exists():
        return {"indexed": False, "message": "No index found. Mount the official PDF and restart the server."}
    with db() as con:
        count = con.execute("SELECT COUNT(*) FROM textbook_pages").fetchone()[0]
        pages = con.execute("SELECT MIN(printed_page), MAX(printed_page) FROM textbook_pages WHERE printed_page IS NOT NULL").fetchone()
    return {"indexed": True, "indexed_pdf_pages": count,
            "printed_page_range_detected": [pages[0], pages[1]]}


if __name__ == "__main__":
    # Streamable HTTP MCP endpoint; expose behind HTTPS in production.
    mcp.run(transport="streamable-http")
