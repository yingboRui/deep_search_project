from agent.subagents.knowledge_base_agent import knowledge_base_agent
from agent.subagents.database_query_agent import database_query_agent
from agent.subagents.network_search_agent import network_search_agent
from langgraph.checkpoint.memory import InMemorySaver

# 主智能体自有工具
from tools.markdown_tools import generate_markdown
from tools.pdf_tools import convert_md_to_pdf
from tools.upload_file_read_tool import read_file_content

from deepagents import create_deep_agent

from agent.llm import model
from agent.prompts import main_agent_content

from api.monitor import monitor
from api.context import set_session_context, reset_session_context

import uuid
from pathlib import Path

# ============================================================================
# 创建主智能体（1 主 + 3 专）
#   - 主智能体：负责任务理解、规划拆解、调度子智能体、汇总生成报告
#   - 子智能体：网络搜索 / 数据库查询 / 知识库检索，各自拥有独立 Prompt 与专属工具
# ============================================================================
main_agent = create_deep_agent(
    model=model,
    system_prompt=main_agent_content['system_prompt'],
    tools=[generate_markdown, convert_md_to_pdf, read_file_content],
    checkpointer=InMemorySaver(),
    subagents=[
        database_query_agent,
        network_search_agent,
        knowledge_base_agent,
    ],
)

project_root_path = Path(__file__).parents[1].resolve()


async def run_deep_agent(task_query: str, session_id: str = None) -> None:
    """
    异步流式执行主智能体。

    执行过程中通过 monitor 实时打印：工作目录 → 子智能体调度 → 工具调用 → 最终结果。

    Args:
        task_query: 用户提出的问题
        session_id: 会话标识，用于隔离每次任务生成的文件目录（默认自动生成）
    """
    session_id = session_id or uuid.uuid4().hex[:8]
    print(f"\n===== 开始执行任务（会话 {session_id}）=====")

    # 为本次任务创建独立的产物目录：output/session_xxx
    session_dir = project_root_path / "output" / f"session_{session_id}"
    session_dir.mkdir(parents=True, exist_ok=True)
    session_dir_str = str(session_dir).replace("\\", "/")
    relative_session_dir_str = str(session_dir.relative_to(project_root_path)).replace("\\", "/")

    # 记录工作目录，供文档生成 / 文件读取等工具在深层调用中获取
    set_session_context(session_dir_str)
    monitor.report_session_dir(session_dir_str)

    config = {"configurable": {"thread_id": session_id}}

    # 约束大模型的文件读写行为，统一落到会话目录内
    path_instruction = f"""
    【工作环境指令】
    工作目录: {relative_session_dir_str}

    规则：
    1. 新生成文件必须保存到工作目录：'{relative_session_dir_str}/filename'
    2. 使用相对路径，禁止使用绝对路径
    """

    try:
        async for chunk in main_agent.astream(
            {"messages": [{"role": "user", "content": task_query + path_instruction}]},
            config=config,
        ):
            # chunk 结构：{"model" | "tools": {"messages": [...]}}
            for node_name, state in chunk.items():
                if not state or "messages" not in state:
                    continue
                messages = state["messages"]
                if not (messages and isinstance(messages, list)):
                    continue

                last_msg = messages[-1]
                if node_name == 'model':
                    if getattr(last_msg, "tool_calls", None):
                        # 主智能体决定调用工具或调度子智能体
                        for tool_call in last_msg.tool_calls:
                            # name == 'task' 表示调度某个专家子智能体
                            if tool_call['name'] == 'task':
                                monitor.report_assistant(
                                    tool_call['args']['subagent_type'],
                                    {'description': tool_call['args'].get('description', '')},
                                )
                    elif last_msg.content:
                        # 主智能体给出最终结果
                        monitor.report_task_result(last_msg.content)
                        print("\n===== 最终结果 =====\n")
                        print(last_msg.content)
    except Exception as e:
        monitor._emit("错误", f"主智能体执行异常: {e}")
    finally:
        reset_session_context()
