# Fetataw Textbook Retrieval MCP Server

A small, read-only retrieval backend for the Ethiopian Ministry of Education Grade 11 *Marketing and Sales Management Student Module*.

## What it provides

- `search_textbook(query, limit, printed_page_start, printed_page_end)`: full-text search over page-level text with short matching excerpts and page metadata.
- `get_textbook_pages(pdf_page_start, pdf_page_end)`: retrieve up to four contiguous PDF pages for verification.
- `textbook_index_status()`: report whether the index is built and which printed page range was detected.

The server does not ship or redistribute the textbook. Supply the PDF you are authorized to use at runtime.

## Run locally

1. Create a `data/` folder.
2. Place the official PDF at `data/textbook.pdf`.
3. Build and run:

```bash
docker build -t fetataw-textbook-retrieval .
docker run --rm -p 8000:8000 -v "$PWD/data:/data" fetataw-textbook-retrieval
```

The MCP endpoint is exposed by the Streamable HTTP transport on port 8000 (normally `/mcp`). Put it behind HTTPS before connecting it to ChatGPT. Persist `/data` so the SQLite index survives restarts.

## Deploy and connect

Deploy this container to a host that supports persistent storage and HTTPS. After deployment, verify the public MCP URL and the three tools. Then add that verified URL to Fetataw's `mcp.json` using Streamable HTTP. Do not add a placeholder URL: the plugin cannot call this server until it is deployed and reachable.

## Page citation behavior

The index stores both 1-based PDF viewer page numbers and a printed page number only when a recognizable footer is detected. If a printed page number cannot be verified, the tools explicitly label the PDF page and mark the printed page as unverified. Always use `get_textbook_pages` to inspect full context after search, and cite the printed page only when verified.

## Scope and safety

The backend is read-only. It returns search excerpts and limited page windows rather than an endpoint for exporting the entire book. It does not use external web search or add outside marketing content to textbook results. Secure the endpoint with your chosen hosting provider's authentication/network controls before public use; this starter does not implement user accounts or API-key authentication.
