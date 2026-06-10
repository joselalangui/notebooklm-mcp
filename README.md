# NotebookLM ↔ Claude Code bridge (MCP server)

Lets Claude Code ask questions to your Google NotebookLM notebooks. NotebookLM
answers grounded in your research sources (PDFs, papers, Google Drive docs,
URLs) and the answer — with cited passages — comes back to Claude.

```
Claude Code ←(MCP)→ server.py ←→ NotebookLM ←→ your Google sources
```

## Setup (one time)

```bash
cd notebooklm-mcp

# 1. Install dependencies (already done if .venv exists)
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium

# 2. Log in to your Google account (opens a browser window)
.venv/bin/notebooklm login
.venv/bin/notebooklm auth check --test

# 3. Register the server with Claude Code (use YOUR absolute path)
claude mcp add notebooklm -- \
  /path/to/notebooklm-mcp/.venv/bin/python \
  /path/to/notebooklm-mcp/server.py
```

## Use

Open Claude Code and just talk to it:

- *"List my NotebookLM notebooks"*
- *"Ask my thesis notebook: what methodologies do the papers use for X?"*
- *"Add this paper to my notebook: https://arxiv.org/abs/..."*
- *"Upload ~/Downloads/paper.pdf to my research notebook and then ask it
  how the results compare with García 2024"*

Claude decides when to query NotebookLM, sends the question, NotebookLM
reasons over your sources, and the cited answer returns to the conversation.

## Tools exposed to Claude

| Tool | What it does |
|---|---|
| `list_notebooks` | Lists notebooks with IDs and source counts |
| `ask_notebook` | Sends a question; returns the grounded answer + cited passages |
| `create_notebook` | Creates a new empty notebook |
| `add_source_url` | Adds a URL / Google Doc / Drive link as a source |
| `add_source_file` | Uploads a local file (PDF, txt, md…) as a source |

## Notes

- Auth: the Google session from `notebooklm login` is stored locally and
  reused by the server. If calls start failing with auth errors, re-run
  `notebooklm login`.
- This uses the unofficial [notebooklm-py](https://github.com/teng-lin/notebooklm-py)
  library (NotebookLM has no official consumer API; the official API is
  Enterprise-only via Google Cloud).
- Each `ask_notebook` call is independent — Claude phrases questions
  self-contained, so no conversation state is needed on the NotebookLM side.
