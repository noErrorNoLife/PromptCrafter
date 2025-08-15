from __future__ import annotations

from dataclasses import asdict
from typing import Dict
import os
from datetime import datetime

from promptcrafter.agents.researcher import run_research
from promptcrafter.agents.prompt_engineer import craft_prompt


class RunError(Exception):
    pass


def run_promptcrafter(config) -> Dict:
    # Researcher collects evidence
    evidence = run_research(
        request=config.request,
        project_path=config.project_path,
        model=config.model,
        temperature=config.temperature,
        max_files=config.max_files,
        max_scan_files=getattr(config, "max_scan_files", 2000),
        max_read_bytes=config.max_read_bytes,
        verbose=config.verbose,
    )

    # Prompt Engineer crafts structured prompt
    output = craft_prompt(
        request=config.request,
        evidence=asdict(evidence),
        language=config.language,
        model=config.model,
        api_key=getattr(config, "api_key", ""),
        base_url=config.base_url,
        temperature=config.temperature,
        verbose=config.verbose,
    )

    # Persist XML to project path
    try:
        prompts_dir = os.path.join(config.project_path, "prompts")
        os.makedirs(prompts_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"prompt_{ts}.xml"
        file_path = os.path.join(prompts_dir, file_name)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(output.prompt_xml)
        saved_path = file_path
    except Exception:
        saved_path = ""

    return {
        "prompt_xml": output.prompt_xml,
        "references": output.references,
        "evidence": asdict(evidence),
        "saved_path": saved_path,
    }
