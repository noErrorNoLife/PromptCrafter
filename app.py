import argparse
import json
import os
from dataclasses import dataclass
from dotenv import load_dotenv

from promptcrafter.pipeline.run import run_promptcrafter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PromptCrafter - 小而美的信息收集→Prompt 生成智能体"
    )
    parser.add_argument("--request", required=True, help="用户需求描述")
    parser.add_argument("--project_path", required=True, help="本地工程根路径")
    parser.add_argument("--max_files", type=int, default=5, help="本地检索最大命中文件数")
    parser.add_argument(
        "--max_scan_files", type=int, default=2000, help="本地检索全局扫描文件上限（防止卡死）"
    )
    parser.add_argument(
        "--max_read_bytes", type=int, default=120_000, help="read_file 最大读取字节数"
    )
    parser.add_argument(
        "--model", default="Gemini-2.5-Flash-Lite-Preview", help="Poe 机器人名称（默认 Gemini-2.5-Flash-Lite-Preview）"
    )
    parser.add_argument(
        "--api_key", default=None, help="Poe API Key（或环境变量 POE_API_KEY/OPENAI_API_KEY）"
    )
    parser.add_argument(
        "--base_url", default=None, help="Poe Base URL（默认：https://api.poe.com/v1）"
    )
    parser.add_argument(
        "--temperature", type=float, default=0.2, help="采样温度"
    )
    parser.add_argument(
        "--language", default="zh", choices=["zh", "en"], help="输出语言"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="打印更详细的工具调用日志"
    )
    return parser.parse_args()


@dataclass
class RunConfig:
    request: str
    project_path: str
    max_files: int
    max_scan_files: int
    max_read_bytes: int
    model: str
    api_key: str
    base_url: str
    temperature: float
    language: str
    verbose: bool


if __name__ == "__main__":
    load_dotenv()
    # 如果未检测到 POE_API_KEY，尝试从 .env.example 加载（不覆盖已有变量）
    if not os.getenv("POE_API_KEY") and os.path.exists(".env.example"):
        load_dotenv(dotenv_path=".env.example", override=False)
    args = parse_args()

    config = RunConfig(
        request=args.request,
        project_path=os.path.abspath(args.project_path),
        max_files=args.max_files,
        max_scan_files=args.max_scan_files,
        max_read_bytes=args.max_read_bytes,
        model=args.model,
        api_key=(
            args.api_key
            or os.getenv("POE_API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or ""
        ),
        base_url=(
            args.base_url
            or os.getenv("POE_BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
            or "https://api.poe.com/v1"
        ),
        temperature=args.temperature,
        language=args.language,
        verbose=args.verbose,
    )

    result = run_promptcrafter(config)

    prompt_xml = result.get("prompt_xml", "")
    print("== Structured Prompt (XML) ==")
    print(prompt_xml)
    if links := result.get("references", []):
        print("\n== References ==")
        for url in links:
            print(url)
    if saved := result.get("saved_path"):
        print(f"\nSaved to: {saved}")
