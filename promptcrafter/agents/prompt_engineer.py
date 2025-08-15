from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, List

import os
import json
import fastapi_poe as fp

from promptcrafter.utils.logger import get_logger


def load_template(language: str) -> str:
    base = "promptcrafter/templates"
    if language == "zh":
        path = f"{base}/prompt_template_zh.md"
    else:
        path = f"{base}/prompt_template_en.md"
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@dataclass
class PromptOutput:
    prompt_xml: str
    references: List[str]


def craft_prompt(
    request: str,
    evidence: Dict,
    language: str,
    model: str,
    api_key: str,
    base_url: str,
    temperature: float,
    verbose: bool,
) -> PromptOutput:
    logger = get_logger("prompt_engineer", verbose)

    template = load_template(language)

    # Build system + user prompt for LLM
    system_msg = template

    # Prepare evidence section
    local_refs = [f"{h['file']}: {h['preview']}" for h in evidence.get("local_hits", [])]
    file_snippets = [f"[{s['file']}]:\n{s['snippet']}" for s in evidence.get("file_snippets", [])]
    links = evidence.get("web_links", [])

    user_msg = (
        f"需求：{request}\n\n"
        f"本地命中（文件:摘要）:\n- " + "\n- ".join(local_refs if local_refs else ["无"]) + "\n\n"
        f"文件片段:\n" + ("\n\n".join(file_snippets) if file_snippets else "无") + "\n\n"
        f"外部链接:\n- " + "\n- ".join(links if links else ["无"]) + "\n\n"
        "请基于上述证据，按模板产出结构化 Prompt。"
        "如果证据不足，请列出澄清问题，并在输出中保留占位符。"
        "现在请只输出 XML（不要任何解释文本），使用如下结构：\n"
        "<prompt>\n"
        "  <role/>\n"
        "  <objective/>\n"
        "  <background/>\n"
        "  <constraints>\n"
        "    <item/>\n"
        "  </constraints>\n"
        "  <tools>\n"
        "    <file path=\"relative/path\"/>\n"
        "    <link href=\"https://...\"/>\n"
        "  </tools>\n"
        "  <input_schema/>\n"
        "  <output_schema/>\n"
        "  <steps>\n"
        "    <step/>\n"
        "  </steps>\n"
        "  <examples>\n"
        "    <example>...示例...</example>\n"
        "  </examples>\n"
        "  <quality_checklist>\n"
        "    <item/>\n"
        "  </quality_checklist>\n"
        "  <clarification_questions>\n"
        "    <question/>\n"
        "  </clarification_questions>\n"
        "</prompt>\n"
    )

    # Use Poe API via fastapi_poe
    logger.info("开始生成结构化 Prompt（Poe API）")
    sys_msg = fp.ProtocolMessage(role="system", content=system_msg)
    user_proto = fp.ProtocolMessage(role="user", content=user_msg)

    collected_text = ""
    key_to_use = (api_key or os.getenv("POE_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()

    # 若未配置 API Key，则直接走离线降级，避免发送空 Bearer 头导致协议错误
    if not key_to_use:
        logger.warning("未检测到 Poe/OpenAI API Key，已启用离线降级模式。请设置 POE_API_KEY 或通过 --api_key 提供。")
        data = {
            "prompt": {
                "role": "",
                "objective": request,
                "constraints": [],
                "steps": [],
                "input_schema": {},
                "output_schema": {},
            },
            "quality_checklist": ["无证据不主张"],
            "clarification_questions": ["请提供更多上下文或示例。"],
            "references": links,
        }
    else:
        # 按 fastapi_poe 官方推荐：直接调用，不传 base_url（与 test.py 一致）
        try:
            iterator = fp.get_bot_response_sync(
                messages=[sys_msg, user_proto],
                bot_name=model,
                api_key=key_to_use,
            )
        except Exception as e:
            logger.error("Poe API 初始化失败：%s，已启用离线降级模式。", e)
            iterator = None

        if iterator is not None:
            try:
                for partial in iterator:
                    if getattr(partial, "text", None):
                        collected_text += partial.text
            except Exception as e:
                logger.error("调用 Poe 机器人失败：%s，已启用离线降级模式。", e)

        text = collected_text.strip()
        if not text:
            # 未拿到任何文本
            prompt_xml = (
                "<prompt>\n"
                f"  <objective>{request}</objective>\n"
                "  <quality_checklist><item>无证据不主张</item></quality_checklist>\n"
                "  <clarification_questions><question>请提供更多上下文或示例。</question></clarification_questions>\n"
                "</prompt>"
            )
        else:
            # 尝试抽取 <prompt>...</prompt>
            s = text.find("<prompt")
            e = text.rfind("</prompt>")
            if s != -1 and e != -1 and e > s:
                prompt_xml = text[s : e + len("</prompt>")]
            else:
                prompt_xml = (
                    "<prompt>\n"
                    f"  <objective>{request}</objective>\n"
                    "  <quality_checklist><item>无证据不主张</item></quality_checklist>\n"
                    "  <clarification_questions><question>请提供更多上下文或示例。</question></clarification_questions>\n"
                    "</prompt>"
                )

    return PromptOutput(
        prompt_xml=prompt_xml,
        references=links,
    )
