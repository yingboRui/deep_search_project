"""
多智能体深度搜索系统 · 命令行入口

用法：
    # 单次提问
    python main.py "帮我调研某类商品近期的市场情况并生成一份报告"

    # 交互模式（连续提问，输入 exit / quit / q 退出）
    python main.py

运行前请先复制 .env.example 为 .env 并填入自己的配置。
"""
import asyncio
import sys

from agent.main_agent import run_deep_agent


def _run(query: str) -> None:
    query = query.strip()
    if not query:
        return
    asyncio.run(run_deep_agent(query))


def main() -> None:
    if len(sys.argv) > 1:
        # 命令行参数模式：python main.py "你的问题"
        _run(" ".join(sys.argv[1:]))
        return

    # 交互模式
    print("多智能体深度搜索系统（输入 exit / quit / q 退出）")
    while True:
        try:
            query = input("\n请输入你的问题 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break
        if query.lower() in {"exit", "quit", "q"}:
            print("再见！")
            break
        _run(query)


if __name__ == "__main__":
    main()
