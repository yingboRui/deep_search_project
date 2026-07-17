"""
会话工作目录管理。

命令行运行时为单会话场景，用一个模块级变量记录当前任务的工作目录即可，
工具（如文档生成、文件读取）在任意深层调用中都能通过 get_session_context() 拿到，
无需层层透传参数。
"""
from typing import Optional

# 当前任务的工作目录（每次运行一个任务时设置，任务结束后重置）
_session_dir: Optional[str] = None


def set_session_context(path: str) -> str:
    """设置当前任务的工作目录，通常在主智能体开始执行前调用。"""
    global _session_dir
    _session_dir = path
    return path


def get_session_context() -> Optional[str]:
    """获取当前任务的工作目录，可在任意工具函数中直接使用。"""
    return _session_dir


def reset_session_context() -> None:
    """任务结束后清理工作目录（通常在 finally 块中调用）。"""
    global _session_dir
    _session_dir = None
