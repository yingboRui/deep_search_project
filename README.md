#  DeepSearch Agent · 多智能体深度搜索系统

> 基于 **DeepAgents** 框架构建的「1 主 + N 专」多智能体协同深度搜索系统，模拟人类研究员 **「搜索 → 阅读 → 反思 → 再搜索」** 的迭代思维过程：由主智能体统筹规划与调度，协调 **网络搜索 / 数据库查询 / 私有知识库检索** 三类专家子智能体协作，完成复杂问题的深度信息挖掘，并自动汇总输出为结构化研究报告（Markdown / PDF /Word）。

---

## 项目亮点

- **多智能体协同架构**：基于 DeepAgents `create_deep_agent` 构建「1 主 + 3 专」架构，主智能体负责任务理解、规划拆解与子智能体调度，三个专家子智能体各司其职，实现复杂任务的**分治与协同**。
- **迭代式深度检索**：主智能体在获取初步结果后可**由浅入深发起多轮检索**，模拟研究员「搜索-反思-再搜索」的迭代过程，而非一次性检索。
- **分层 Prompt 设计**：主 / 子 Agent 采用双层 Prompt 并做 YAML 化配置管理，通过**职责边界划分**与**执行顺序约束（先取数、后生成）**降低 Agent 间冲突、重复执行与幻觉风险。
- **多工具集成（Function Calling）**：为三类子 Agent 分别封装网络搜索、数据库查询、知识库检索工具，支持大模型根据问题**自主选择合适的子 Agent 与工具**。
- **结构化报告产出**：支持将检索结果自动汇总生成 Markdown / PDF / Word 多格式报告，并支持上传文件（PDF / Word / Excel / Markdown）解析。
- **异步流式执行**：基于 `astream` 全过程异步流式执行，实时在控制台打印「子智能体调度 → 工具调用轨迹 → 汇总产出」的完整执行链路，便于观察与调试。

---

## 系统架构

```mermaid
flowchart TD
    User([用户请求 · CLI]) --> Main

    subgraph Orchestration["主智能体 Main Agent · DeepAgents"]
        Main["🧠 主智能体<br/>任务理解 · 规划拆解 · 调度汇总"]
    end

    Main -->|task 分发| Net["🌐 网络搜索助手"]
    Main -->|task 分发| DB["🗄️ 数据库查询助手"]
    Main -->|task 分发| KB["📚 RAGFlow 知识库助手"]

    Net --> T1["Tavily internet_search"]
    DB --> T2["list_sql_tables<br/>get_table_data<br/>execute_sql_query"]
    KB --> T3["get_assistant_list<br/>create_ask_delete"]

    Net -.结果回传.-> Main
    DB -.结果回传.-> Main
    KB -.结果回传.-> Main

    Main -->|汇总生成| Doc["📄 文档生成<br/>Markdown / PDF / Word"]
    Main -. 执行事件 .-> Monitor["📡 控制台监控<br/>子智能体 / 工具调用轨迹"]
```

<details>
<summary>📐 架构文字版（不支持 Mermaid 时查看）</summary>

```
                        ┌─────────────────────────────┐
   用户请求(CLI)  ──▶   │        主智能体 Main Agent   │
                        │  任务理解 · 规划拆解 · 调度 · 汇总│
                        └───────┬─────────┬─────────┬─────┘
                        task 分发│        │         │
                 ┌─────────────┘          │         └─────────────┐
                 ▼                        ▼                       ▼
        ┌────────────────┐     ┌────────────────┐     ┌────────────────┐
        │  网络搜索助手    │    │  数据库查询助手  │    │ RAGFlow 知识库助手 │
        │  (Tavily)       │    │  (MySQL)        │    │  (RAGFlow)      │
        └───────┬────────┘     └─────── ┬────────┘     └───────┬────────┘
                │ internet_search       │ list/preview/sql      │ list/ask
                └───────────────────────┴───────────────────────┘
                                  结果回传主智能体
                                        │
                                        ▼
                          汇总生成 Markdown / PDF / Word 报告
```
### 设计要点

| 层次 | 职责 | 说明 |
| --- | --- | --- |
| **主智能体（Main Agent）** | 规划与调度中枢 | 理解用户意图、拆解任务、按需分发给子智能体、汇总结果并生成报告 |
| **专家子智能体（Sub Agents）** | 领域执行单元 | 每个子 Agent 拥有**独立的 Prompt 与专属工具集**，只负责自己领域的检索 |
| **工具层（Tools）** | 能力封装 | 通过 Function Calling 暴露给对应子 Agent，由大模型自主调用 |

> **为什么用多 Agent 而非单 Agent 挂全部工具？**
> 单一 Agent 挂载过多工具会导致工具选择混乱、上下文污染。拆分为「1 主 + N 专」后，各子 Agent 职责与上下文相互隔离，主 Agent 只做规划调度，既提升了任务处理的稳定性，也便于横向扩展新的专家 Agent。

---

## 子智能体与工具一览

| 子智能体 | 适用场景 | 封装工具 | 工具说明 |
| --- | --- | --- | --- |
| **网络搜索助手** | 公开的外部背景知识 | `internet_search` | 基于 Tavily 进行多角度网络检索（单次任务最多 5 次） |
| **数据库查询助手** | 企业内部结构化业务数据 | `list_sql_tables` / `get_table_data` / `execute_sql_query` | **三段式安全查询**：先列表确认表名 → 预览表结构 → 再执行自定义 SQL，降低乱查风险 |
| **RAGFlow 知识库助手** | 企业内部私有非结构化知识 | `get_assistant_list` / `create_ask_delete` | 先发现可用助手 → 创建单次会话提问 → 提问后自动销毁会话 |

**主智能体自有工具**：`generate_markdown`（生成 Markdown）、`convert_md_to_pdf`（Markdown → PDF）、`read_file_content`（解析上传的 PDF/Word/Excel/Markdown 文件）。

---

## 技术栈

| 类别 | 技术 |
| --- | --- |
| Agent 框架 | DeepAgents、LangGraph、LangChain |
| 大模型 | Qwen-Max（通过 OpenAI 兼容接口 / 阿里云 DashScope 接入，可切换 Qwen 系列） |
| 网络搜索 | Tavily |
| 知识库检索 | RAGFlow（`ragflow-sdk`） |
| 结构化数据 | MySQL（`mysql-connector-python`） |
| 运行方式 | 命令行（CLI），异步流式执行 + 控制台实时监控 |
| 文档生成 | python-docx / Markdown（Markdown → PDF 调用本机 Word） |

---

## 目录结构

```
deep_search_pro/
├── main.py                      # 命令行入口（单次提问 / 交互模式）
├── agent/
│   ├── main_agent.py            # 主智能体：创建 + 异步流式执行编排
│   ├── llm.py                   # 大模型初始化（OpenAI 兼容接口）
│   ├── prompts.py               # 加载 YAML Prompt 配置
│   └── subagents/               # 三个专家子智能体定义
│       ├── network_search_agent.py
│       ├── database_query_agent.py
│       └── knowledge_base_agent.py
├── tools/                       # 工具层（Function Calling）
│   ├── tavily_tool.py           # 网络搜索工具
│   ├── db_tools.py              # 数据库查询工具（三段式）
│   ├── ragflow_tools.py         # RAGFlow 知识库工具
│   ├── markdown_tools.py        # Markdown 生成
│   ├── pdf_tools.py             # Markdown → PDF
│   └── upload_file_read_tool.py # 上传文件解析（PDF/Word/Excel/MD）
├── prompt/
│   └── prompts.yml              # 主 / 子 Agent 分层 Prompt 配置
├── api/
│   ├── monitor.py               # 执行事件监控（控制台实时打印）
│   └── context.py               # 会话工作目录管理
├── utils/                       # 路径处理、Word 转换等工具
├── output/                      # 各会话生成的报告产物
├── requirements.txt
└── .env.example                 # 环境变量模板（请勿提交真实 .env）
```

---

## 快速开始

### 1. 环境准备

```bash
# 建议使用 Python 3.13 + 虚拟环境
python -m venv .venv

.venv\Scripts\activate

pip install -r requirements.txt
```

### 2. 配置环境变量

`.env` 填入你自己的配置：

```ini
# ===== 大模型（OpenAI 兼容接口，示例为阿里云 DashScope）=====
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_API_KEY=your_api_key_here
LLM_QWEN_MAX=qwen-max

# ===== 网络搜索 =====
TAVILY_API_KEY=your_tavily_key_here

# ===== RAGFlow 知识库 =====
RAGFLOW_API_URL=http://your_ragflow_host
RAGFLOW_API_KEY=your_ragflow_key_here

# ===== MySQL 业务数据库 =====
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=your_db_user
MYSQL_PASSWORD=your_db_password
MYSQL_DATABASE=your_db_name
```

```bash
# 单次提问
python main.py "帮我调研某类商品近期的市场情况并生成一份报告"

# 交互模式（连续提问，输入 exit / quit / q 退出）
python main.py
```

主智能体会异步流式执行，控制台实时打印「子智能体调度 → 工具调用 → 汇总产出」的执行过程；生成的报告位于 `output/session_{id}/` 目录下。

## 执行流程

1. 用户通过命令行提交问题，程序为本次任务生成独立会话目录并触发主智能体。
2. 主智能体理解意图、拆解任务，按问题类型通过 **task 分发机制**调度对应的专家子智能体。
3. 子智能体调用各自工具完成检索，将结果回传主智能体；主智能体可基于信息缺口**发起多轮迭代检索**。
4. 主智能体汇总全部信息，调用文档工具生成 Markdown / PDF / Word 报告。
5. 全过程基于 `astream` 流式执行，`monitor` 实时在控制台打印工具调用轨迹与进度。

---

## 示例产出

`examples/` 目录下提供了一份由系统**真实运行生成**的研究报告示例：

- `运行 `python main.py "介绍一下机器人的定义、分类与应用领域"自动汇总生成的结构化报告。

运行过程中，控制台会实时打印**主智能体调度子智能体、子智能体调用工具**的完整轨迹

> 详见 [`examples/README.md`](examples/README.md)（含复现命令与控制台输出示例）。

---

## 后续规划（Roadmap）

> 本项目当前聚焦于**多智能体编排与工具调用**的核心链路，以下为计划中的增强方向：

- [ ] 前端交互界面：可视化展示 Agent 执行过程与实时进度
- [ ] 更多专家子智能体：如代码执行、数据可视化等
- [ ] 引入可观测性（如 LangSmith / Langfuse）进行链路追踪与成本统计
- [ ] 增加检索质量与回答准确率的评估集
- [ ] 容器化部署（Docker）与生产环境健壮性增强

---

## 说明

本项目为个人学习与实践项目，用于探索 DeepAgents / 多智能体协同架构的设计与落地。示例数据库仅用于功能演示。
