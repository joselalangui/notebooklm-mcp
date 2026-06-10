"""MCP server that connects Claude Code to Google NotebookLM.

Claude Code calls these tools; the server forwards questions to a NotebookLM
notebook (grounded in your Google sources) and returns the answer to Claude.

Setup (run once):
    pip install "notebooklm-py[browser]" "mcp[cli]"
    playwright install chromium
    notebooklm login          # opens Google sign-in in a browser
    claude mcp add notebooklm -- python /absolute/path/to/server.py
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from mcp.server.fastmcp import Context, FastMCP
from notebooklm import NotebookLMClient


@dataclass
class AppContext:
    client: NotebookLMClient


@asynccontextmanager
async def lifespan(_server: FastMCP) -> AsyncIterator[AppContext]:
    # Reuses the Google session saved by `notebooklm login`
    async with NotebookLMClient.from_storage() as client:
        yield AppContext(client=client)


mcp = FastMCP("notebooklm", lifespan=lifespan)


def _client(ctx: Context) -> NotebookLMClient:
    return ctx.request_context.lifespan_context.client


@mcp.tool()
async def list_notebooks(ctx: Context) -> str:
    """List your NotebookLM notebooks with their IDs.

    Call this first to find the notebook ID for the research project
    you want to query.
    """
    notebooks = await _client(ctx).notebooks.list()
    if not notebooks:
        return "No notebooks found in this Google account."
    return "\n".join(
        f"- {nb.title} (id: {nb.id}, {nb.sources_count} sources)" for nb in notebooks
    )


@mcp.tool()
async def ask_notebook(ctx: Context, notebook_id: str, question: str) -> str:
    """Ask a question to a NotebookLM notebook and get an answer grounded
    in the notebook's sources (papers, Drive docs, URLs).

    Call this whenever the user asks something that should be answered from
    their research sources rather than from general knowledge. NotebookLM
    reasons over the sources and returns a cited answer.

    Args:
        notebook_id: ID from list_notebooks.
        question: The research question, phrased fully and self-contained
            (NotebookLM does not see this conversation's history).
    """
    result = await _client(ctx).chat.ask(notebook_id, question)
    parts = [result.answer]
    citations = [
        f"[{ref.citation_number}] {ref.cited_text.strip()}"
        for ref in result.references
        if ref.cited_text
    ]
    if citations:
        parts.append("\n--- Cited source passages ---")
        parts.extend(citations)
    return "\n".join(parts)


@mcp.tool()
async def create_notebook(ctx: Context, name: str) -> str:
    """Create a new (empty) NotebookLM notebook. Add sources to it
    afterwards with add_source_url or add_source_file."""
    nb = await _client(ctx).notebooks.create(name)
    return f"Created notebook '{name}' (id: {nb.id})"


@mcp.tool()
async def add_source_url(ctx: Context, notebook_id: str, url: str) -> str:
    """Add a web page, article, or Google Doc/Drive URL as a source to a
    notebook, so NotebookLM can use it when answering questions.

    Call this when the user wants new material (a paper URL, documentation,
    a Drive document) included in their research notebook.
    """
    await _client(ctx).sources.add_url(notebook_id, url, wait=True)
    return f"Added source {url} to notebook {notebook_id}"


@mcp.tool()
async def add_source_file(ctx: Context, notebook_id: str, file_path: str) -> str:
    """Upload a local file (PDF, txt, markdown, etc.) as a source to a
    notebook, so NotebookLM can use it when answering questions.

    Args:
        notebook_id: ID from list_notebooks.
        file_path: Absolute path to the file on this machine.
    """
    await _client(ctx).sources.add_file(notebook_id, file_path)
    return f"Uploaded {file_path} to notebook {notebook_id}"


if __name__ == "__main__":
    mcp.run()  # stdio transport — what `claude mcp add` expects
