from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class ReadResult:
    relative_path: str
    content: str
    truncated: bool


def safe_read_file(root_directory: str, relative_path: str, max_bytes: int = 120_000) -> ReadResult:
    # prevent path traversal
    normalized = os.path.normpath(os.path.join(root_directory, relative_path))
    root_abs = os.path.abspath(root_directory)
    if not normalized.startswith(root_abs):
        raise ValueError("Path outside allowed root")
    if not os.path.isfile(normalized):
        raise FileNotFoundError(relative_path)

    with open(normalized, 'rb') as f:
        content = f.read(max_bytes + 1)
    truncated = len(content) > max_bytes
    if truncated:
        content = content[:max_bytes]
    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError:
        text = content.decode('utf-8', errors='ignore')
    rel_again = os.path.relpath(normalized, root_abs)
    return ReadResult(relative_path=rel_again, content=text, truncated=truncated)
