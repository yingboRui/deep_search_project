"""
执行过程监控器。

将主智能体 / 子智能体 / 工具调用 / 最终结果等执行事件实时打印到控制台，
方便观察「主智能体调度 → 子智能体执行 → 工具调用 → 汇总产出」的完整链路。

设计为单例，可在任意工具中直接导入使用：
    from api.monitor import monitor
    monitor.report_tool("internet_search", {"query": "..."})
"""
import datetime
from typing import Any, Dict, Optional


class ToolMonitor:
    """工具/智能体执行监控（单例，控制台输出）。"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ToolMonitor, cls).__new__(cls)
        return cls._instance

    def _emit(self, event_type: str, message: str, data: Optional[Dict[str, Any]] = None):
        """统一的事件输出方法。"""
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{ts}] [{event_type}] {message}")
        if data:
            for key, value in data.items():
                if value is None:
                    continue
                text = str(value)
                if len(text) > 200:
                    text = text[:200] + "..."
                print(f"    - {key}: {text}")

    def report_tool(self, tool_name: str, args: Dict[str, Any] = None):
        """报告工具开始执行。"""
        self._emit("工具调用", f"{tool_name}", {"参数": args} if args else None)

    def report_assistant(self, assistant_name: str, args: Dict[str, Any] = None):
        """报告正在调用的子智能体。"""
        description = (args or {}).get("description", "")
        self._emit("子智能体", f"调度: {assistant_name}", {"任务": description} if description else None)

    def report_task_result(self, result: str):
        """报告任务最终结果。"""
        self._emit("最终结果", "任务执行完成")

    def report_session_dir(self, path: str):
        """报告任务工作目录。"""
        self._emit("工作目录", f"{path}")


# 全局单例实例
monitor = ToolMonitor()
