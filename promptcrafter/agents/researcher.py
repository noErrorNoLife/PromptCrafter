from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from promptcrafter.tools.local_code_search import search_local_code
from promptcrafter.tools.safe_read_file import safe_read_file
from promptcrafter.tools.web_search import web_search, DEFAULT_WEB_MODEL
from promptcrafter.utils.logger import get_logger


@dataclass
class ResearchEvidence:
    local_hits: List[dict]
    file_snippets: List[dict]
    web_links: List[str]
    notes: str


def run_research(
    request: str,
    project_path: str,
    model: str,
    temperature: float,
    max_files: int,
    max_read_bytes: int,
    verbose: bool,
    max_scan_files: int = 2000,
) -> ResearchEvidence:
    logger = get_logger("researcher", verbose)
    logger.info("开始研究：%s", request)

    # 1) heuristic keywords from request
    # Simple split by spaces/Chinese punctuation to extract top tokens
    keywords = []
    for token in [w.strip() for w in request.replace("，", ",").replace("。", ".").split() if w.strip()]:
        if len(token) >= 2:
            keywords.append(token)
    if not keywords:
        keywords = [request]

    # 2) local search
    all_hits = []
    for kw in keywords[:5]:
        hits = search_local_code(
            project_path,
            kw,
            max_files=max_files,
            max_scan_files=max_scan_files,
        )
        logger.info("search_local_code('%s') 命中 %d", kw, len(hits))
        for h in hits:
            all_hits.append({
                "keyword": kw,
                "file": h.file_path,
                "score": h.score,
                "preview": h.preview,
            })
    # de-duplicate by file
    seen = set()
    dedup_hits = []
    for h in sorted(all_hits, key=lambda x: (-x["score"], len(x["file"]))):
        key = (h["file"], h["keyword"])
        if key in seen:
            continue
        seen.add(key)
        dedup_hits.append(h)
    dedup_hits = dedup_hits[:max_files]

    # 3) optionally read top files
    file_snippets: List[dict] = []
    for h in dedup_hits:
        try:
            rr = safe_read_file(project_path, h["file"], max_bytes=max_read_bytes)
            snippet = rr.content[:2000]
            file_snippets.append({
                "file": rr.relative_path,
                "truncated": rr.truncated,
                "snippet": snippet,
            })
            logger.info("read_file('%s') 返回 %d chars%s", rr.relative_path, len(snippet), " (truncated)" if rr.truncated else "")
        except Exception as e:
            logger.warning("read_file 失败: %s", e)

    # 4) web search if no strong local evidence
    web_links: List[str] = []
    if not file_snippets:
        query = f"最佳实践 {request}"
        # Use Poe-powered web search by default
        web_links = web_search(query, max_results=5, model=DEFAULT_WEB_MODEL)
        logger.info("web_search('%s') 返回 %d 条链接", query, len(web_links))

    # 5) notes
    if not file_snippets and not web_links:
        notes = "证据不足：本地无命中且网络检索为空。"
    else:
        notes = "已收集到初步证据。"

    return ResearchEvidence(
        local_hits=dedup_hits,
        file_snippets=file_snippets,
        web_links=web_links,
        notes=notes,
    )
