from __future__ import annotations

from pathlib import Path
from typing import List
import fnmatch

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("mission-tools")

REPO_ROOT = Path(__file__).resolve().parents[1]

def _safe_path(rel_path: str) -> Path:
    p = (REPO_ROOT / rel_path).resolve()
    if not str(p).startswith(str(REPO_ROOT.resolve())):
        raise ValueError("Path escapes repo root.")
    return p

@mcp.tool()
def list_files(pattern: str = "**/*") -> List[str]:
    """List repo files matching a glob-style pattern (default **/*)."""
    out: List[str] = []
    for p in REPO_ROOT.rglob("*"):
        if p.is_file():
            rel = str(p.relative_to(REPO_ROOT))
            if fnmatch.fnmatch(rel, pattern):
                out.append(rel)
    return sorted(out)

@mcp.tool()
def read_file(path: str) -> str:
    """Read a UTF-8 text file from the repo."""
    p = _safe_path(path)
    return p.read_text(encoding="utf-8")

@mcp.tool()
def search_text(query: str, pattern: str = "**/*") -> List[str]:
    """Search for a string in repo text files; returns matching file paths."""
    matches: List[str] = []
    for rel in list_files(pattern):
        try:
            if query in read_file(rel):
                matches.append(rel)
        except Exception:
            continue
    return matches

if __name__ == "__main__":
    mcp.run()
