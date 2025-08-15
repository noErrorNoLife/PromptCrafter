from __future__ import annotations

import os
import re
import os
import re
import time
from dataclasses import dataclass
from typing import Iterable, List, Tuple


@dataclass
class SearchResult:
    file_path: str
    score: int
    preview: str


def _looks_text(file_path: str) -> bool:
    """Heuristic: treat file as text if small first chunk decodes as UTF-8."""
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(4096)
        if b"\0" in chunk:
            return False
        try:
            chunk.decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    except Exception:
        return False


DEFAULT_IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "dist", "build", "out", "target",
    "__pycache__", ".venv", "venv", "env", ".idea", ".vscode", ".cache", ".pytest_cache",
}

DEFAULT_ALLOWED_EXTENSIONS = {
    ".py", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg",
    ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".scala", ".rb", ".php",
    ".sh", ".bat", ".ps1", ".sql", ".csv",
}


def search_local_code(
    directory: str,
    keyword: str,
    max_files: int = 5,
    max_scan_files: int = 2000,
    max_seconds: float | None = 5.0,
    allowed_extensions: Iterable[str] | None = None,
    max_file_size_bytes: int = 2_000_000,
) -> List[SearchResult]:
    pattern = re.compile(re.escape(keyword), re.IGNORECASE)
    results: List[SearchResult] = []
    scanned = 0
    allowed_ext_set = set(allowed_extensions or DEFAULT_ALLOWED_EXTENSIONS)
    start_time = time.time()

    for root, dirs, files in os.walk(directory):
        # Prune ignored directories in-place for efficiency
        dirs[:] = [d for d in dirs if d not in DEFAULT_IGNORED_DIRS and not d.startswith('.')]
        for name in files:
            if name.startswith('.'):
                continue
            # Extension filter
            _, ext = os.path.splitext(name)
            if allowed_ext_set and ext and ext.lower() not in allowed_ext_set:
                continue

            path = os.path.join(root, name)
            rel = os.path.relpath(path, directory)

            try:
                # Quick size check
                try:
                    if os.path.getsize(path) > max_file_size_bytes:
                        continue
                except OSError:
                    continue

                if not _looks_text(path):
                    continue

                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(100_000)  # cap for performance
                scanned += 1

                if pattern.search(content):
                    # naive score: count occurrences
                    score = len(pattern.findall(content))
                    # preview first match line
                    preview = ""
                    for line in content.splitlines()[:200]:
                        if pattern.search(line):
                            preview = line.strip()
                            break
                    results.append(SearchResult(file_path=rel, score=score, preview=preview))

                # Early stop when enough results
                if len(results) >= max_files:
                    break

                # Global scan budget
                if scanned >= max_scan_files:
                    break

                # Time budget
                if max_seconds is not None and (time.time() - start_time) >= max_seconds:
                    break
            except Exception:
                continue

        # Break outer loop if limits reached
        if (
            len(results) >= max_files
            or scanned >= max_scan_files
            or (max_seconds is not None and (time.time() - start_time) >= max_seconds)
        ):
            break

    # Sort by score desc then path length asc
    results.sort(key=lambda r: (-r.score, len(r.file_path)))
    return results[:max_files]
