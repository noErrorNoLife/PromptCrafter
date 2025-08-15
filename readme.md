一、产品概述

- 产品名：PromptCrafter（小而美的信息收集→Prompt 生成智能体）
- 一句话价值主张：把“找资料+看代码+写提示词”的重复工作自动化，保证输出结构化、高质量、可直接复用。
- 目标用户：
  - 需要快速沉淀工程/产品/运营工作流提示词的人（工程师、PM、数据分析师、技术写作者）
  - 需要基于项目代码环境生成定制化 Prompt 的团队
- 使用场景：
  - 从本地代码库中提取实现细节，生成约束完善、示例完备的工程类 Prompt
  - 基于外部最佳实践补全知识缺口，生成任务 SOP Prompt
- 成功指标（MVP）：
  - 1 次交互内产出结构化 Prompt（包含角色、目标、约束、步骤、输入/输出模式、示例）
  - 能在“未提供足够上下文”时自动调用本地代码搜索工具≥1次
  - 端到端用时 ≤ 60 秒（中小型项目：<10k 文件）
  - 产出 Prompt 可复用率（主观评估）≥ 80%

——

二、范围与非目标

- 范围（MVP）
  - 两个专精 Agent：代码研究员（负责收集），提示词工程师（负责产出）
  - 本地代码检索工具 + DuckDuckGo 网络搜索工具
  - 顺序流程（保证上下文传递）
  - CLI 快速启动与参数化
- 非目标（后续版本）
  - 持久化记忆库与语义检索/向量数据库
  - 多轮人机澄清对话
  - 复杂 GUI

——

三、流程设计（端到端）

1) 用户输入需求与本地工程路径
2) 研究员 Agent 解析需求 → 判断知识缺口
3) 自动调用工具：
   - 优先 search_local_code(directory, keyword)
   - 若未命中或需要外部最佳实践 → web_search
   - 如需更大代码上下文 → read_file(directory, path)
4) 汇总收集结果 → 传递给提示词工程师 Agent
5) 提示词工程师按统一模板产出结构化 Prompt
6) 输出结果并打印质量检查清单；若信息仍不足，附自动澄清问题列表

——

四、技术选型与原因

- 框架：CrewAI（轻量、结构化抽象，支持顺序上下文传递）
- LLM：OpenAI GPT-4o（工具调用能力强，指令遵循稳定）
- 工具：自定义本地代码搜索 + DuckDuckGoSearchTool（补充外部最佳实践）
- 依赖：crewai, crewai_tools, langchain_openai, python-dotenv

——

五、快速开始

1) 安装依赖
- Python 3.10+
- 终端执行：
  - pip install crewai crewai_tools langchain_openai python-dotenv duckduckgo-search

2) 配置环境变量
- 在项目根目录创建 .env
- 内容：
  - OPENAI_API_KEY=你的APIKey

3) 运行
- python app.py --request "我需要一个Prompt来分析Python函数并生成对应的PySpark代码" --project_path "/your/project/path"

4) 预期行为
- 控制台显示工具调用日志（含 search_local_code / web_search）
- 输出最终结构化 Prompt 与质量检查清单

——


六、验收与测试用例

- 基本用例
  - 命令：
    - python app.py --request "需要一个Prompt：输入任意Python函数，分析其逻辑并输出等价的PySpark代码与解释" --project_path "/your/project"
  - 预期：
    - logs 中能看到 search_local_code 被调用（如关键词“spark”“pyspark”“dataframe”“udf”等）
    - 若本地无相关代码，调用 web_search 并在输出中出现链接
    - 最终输出包含 10 部分的结构化 Prompt 与质量检查清单

- 代码深度用例
  - 在项目里实际存在 modules/spark_utils.py；搜索命中并引用片段与相对路径
  - 如需完整上下文，看到 read_file 调用，返回前 120KB 内容

- 失败与兜底用例
  - 提供一个空目录；
  - 研究报告明确“证据不足”，并产出“澄清问题列表”；最终 Prompt 附工具调用策略与占位符

——
七、风险与缓解

- 大仓库性能：限制命中文件数（默认5）、返回长度（默认4k）；必要时改用 ripgrep/索引方案
- 上下文泄漏：read_file 做路径越权校验；仅输出相对路径；避免敏感文件（可在工具中加黑名单）
- 幻觉与断言：强制引用证据；在质量检查清单中加入“无证据不主张”
- 网络不稳定：本地检索优先；网络搜索仅作补充
