#!/usr/bin/env python3
"""
onelog.py — 统一日志配置模块

功能：
1. RichHandler 终端彩色输出
2. FileHandler 文件记录
3. 支持显示文件名+行号（可开关）
4. 支持显示时间（可开关）
5. 多模块调用时，顶层配置覆盖子模块
6. get_logger() 本身支持配置参数，子模块可独立运行调试
7. log_summary() 打印各级别日志数量统计（可开关）

调用方式见文件底部示例
"""

import atexit
import logging
import os
import sys
from typing import TYPE_CHECKING, Any, Callable, Dict, List, NoReturn, Optional, TypedDict, Union, cast

from rich.console import Console, ConsoleRenderable
from rich.logging import RichHandler
from rich.text import Text
from rich.traceback import install

__all__ = [
    "NOTE", "FATAL", "FatalError", "__version__", "get_logger", "log_summary",
    "set_summary_callback",
]
__version__ = "0.1.5"

# 全局安装 Rich traceback
install(show_locals=True)


class _Config(TypedDict):
    level: Union[int, str]
    show_loc: bool
    show_time: bool
    show_summary: bool
    gen_log: bool
    log_file: Optional[str]
    log_format: str
    date_format: str


# 默认配置
_DEFAULT_CONFIG: _Config = {
    "level": logging.INFO,
    "show_loc": False,
    "show_time": True,
    "show_summary": True,
    "gen_log": True,
    "log_file": "app.log",
    "log_format": (
        "%(asctime)s | %(levelname)-8s | %(pathname)s:%(lineno)d | %(message)s"
    ),
    "date_format": "[%H:%M:%S]",
}

NOTE = 25
FATAL = logging.FATAL


# 运行时仍返回标准 logger（包括 root），类型检查器需要知道动态注册的方法。
if TYPE_CHECKING:
    class _Logger(logging.Logger):
        def note(self, msg: object, *args: object, **kwargs: Any) -> None: ...
else:
    _Logger = logging.Logger


class FatalError(Exception):
    """FATAL 日志触发的异常"""

    pass


# 全局配置（首次 get_logger 调用后锁定）
_global_config: Optional[_Config] = None
_configured: bool = False

# 日志计数器
_log_counter: Dict[str, int] = {
    "DEBUG": 0,
    "INFO": 0,
    "NOTE": 0,
    "WARNING": 0,
    "ERROR": 0,
    "FATAL": 0,
}


_LEVEL_STYLES = {
    "NOTE": "green",
    "WARNING": "yellow",
    "ERROR": "bold red",
    "FATAL": "bold magenta",
}


class _ConsoleHandler(RichHandler):
    def render_message(self, record: logging.LogRecord, message: str) -> ConsoleRenderable:
        style = _LEVEL_STYLES.get(record.levelname)
        if style:
            # 避免 Rich 的数字、路径等高亮覆盖等级颜色。
            return Text(message, style=style)
        return super().render_message(record, message)


class _CountingFilter(logging.Filter):
    """过滤器：统计各级别日志数量"""

    def filter(self, record: logging.LogRecord) -> bool:
        level_name = record.levelname
        if level_name in _log_counter:
            _log_counter[level_name] += 1
        return True


_summary_callback: Optional[Callable[[Console], None]] = None


def set_summary_callback(callback: Optional[Callable[[Console], None]]) -> None:
    """注册或替换进程级摘要回调，传入 None 清除。回调使用传入的 Rich Console 输出。"""
    global _summary_callback
    _summary_callback = callback


def log_summary() -> None:
    """打印日志统计摘要"""
    from rich.rule import Rule

    console = Console()
    console.print()
    console.print(Rule("[bold]📊 Log Summary[/bold]", style="cyan"))
    console.print(f"  DEBUG:   {_log_counter['DEBUG']}")
    console.print(f"  INFO:    {_log_counter['INFO']}")
    console.print(f"  NOTE:    {_log_counter['NOTE']}", style="green", highlight=False)
    console.print(f"  WARNING: {_log_counter['WARNING']}", style="yellow")
    console.print(f"  ERROR:   {_log_counter['ERROR']}", style="bold red")
    console.print(f"  FATAL:   {_log_counter['FATAL']}", style="bold magenta")
    console.print()
    callback = _summary_callback
    if callback is not None:
        try:
            callback(console)
        except Exception as exc:
            print(f"WARNING: Summary callback failed: {exc}", file=sys.stderr)

    config = _global_config
    if config is not None and config["log_file"] is not None:
        log_path = os.path.abspath(config["log_file"])
        console.print(f"  Log File: {log_path}")
    console.print(Rule(style="cyan"))
    console.print()


def get_logger(
    name: Optional[str] = None,
    level: Optional[Union[int, str]] = None,
    show_loc: Optional[bool] = None,
    show_time: Optional[bool] = None,
    show_summary: Optional[bool] = None,
    gen_log: Optional[bool] = None,
    log_file: Optional[str] = None,
) -> _Logger:
    """
    获取 logger 实例。

    - 如果全局已配置（顶层模块调用过），直接返回 logger，参数被忽略
    - 如果全局未配置，用传入的参数（缺失则用默认值）完成配置

    Args:
        name:        logger 名称，传 __name__
        level:       日志级别 (DEBUG/INFO/NOTE/WARNING/ERROR/FATAL)
        show_loc:    终端是否显示 文件:行号，默认 False
        show_time:   终端是否显示时间，默认 True
        show_summary:脚本退出时是否打印 summary，默认 True
        gen_log:     是否生成日志文件，默认 True
        log_file:    日志文件路径（默认 "app.log"）

    Returns:
        logging.Logger 实例
    """
    global _global_config, _configured

    if not _configured:
        # 首次调用：用传入参数（或默认值）完成全局配置
        _global_config = _DEFAULT_CONFIG.copy()
        if level is not None:
            _global_config["level"] = level
        if show_loc is not None:
            _global_config["show_loc"] = show_loc
        if show_time is not None:
            _global_config["show_time"] = show_time
        if show_summary is not None:
            _global_config["show_summary"] = show_summary
        if gen_log is not None:
            _global_config["gen_log"] = gen_log
        if log_file is not None:
            _global_config["log_file"] = log_file
        # gen_log=False 时清除 log_file
        if _global_config["gen_log"] is False:
            _global_config["log_file"] = None
        _apply_config()
        _configured = True

    return cast(_Logger, logging.getLogger(name))


def _apply_config() -> None:
    """应用当前 _global_config 到 root logger"""
    config = _global_config
    if config is None:
        raise RuntimeError("onelog configuration has not been initialized")

    logging.addLevelName(NOTE, "NOTE")
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(config["level"])

    # RichHandler — 终端彩色输出
    from rich.theme import Theme

    custom_theme = Theme(
        {f"logging.level.{name.lower()}": style for name, style in _LEVEL_STYLES.items()}
    )
    console = Console(theme=custom_theme)

    rich_handler = _ConsoleHandler(
        console=console,
        rich_tracebacks=True,
        show_path=config["show_loc"],
        show_level=True,
        show_time=config["show_time"],
        omit_repeated_times=False,
        log_time_format=config["date_format"],
        markup=False,
    )
    rich_handler.setLevel(config["level"])
    rich_handler.addFilter(_CountingFilter())

    handlers: List[logging.Handler] = [rich_handler]

    # FileHandler — 文件记录
    if config["log_file"] is not None:
        file_handler = logging.FileHandler(config["log_file"], encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter(
                config["log_format"],
                datefmt=config["date_format"],
            )
        )
        file_handler.setLevel(config["level"])
        handlers.append(file_handler)

    logging.basicConfig(
        level=config["level"],
        format="%(message)s",
        handlers=handlers,
        force=True,
    )

    _patch_logger_methods()

    # 注册退出时自动打印 summary（根据配置决定）
    if config["show_summary"]:
        atexit.register(log_summary)


def _patch_logger_methods() -> None:
    """为标准 Logger 注册 note() 和 fatal()。"""

    def note(self: logging.Logger, msg: object, *args: object, **kwargs: Any) -> None:
        kwargs.setdefault("stacklevel", 2)
        self.log(NOTE, msg, *args, **kwargs)

    def fatal(
        self: logging.Logger, msg: object, *args: object, **kwargs: Any
    ) -> NoReturn:
        # stacklevel=2 让行号指向调用者而非这里
        kwargs.setdefault("stacklevel", 2)
        self.log(FATAL, msg, *args, **kwargs)
        sys.exit(1)

    setattr(logging.Logger, "note", note)
    setattr(logging.Logger, "fatal", fatal)
    logging.addLevelName(FATAL, "FATAL")


# ============================================================
# 示例
# ============================================================
if __name__ == "__main__":
    log = get_logger(
        __name__, level=logging.DEBUG, show_loc=True, show_time=True, log_file="app.log"
    )

    log.debug("调试信息")
    log.info("处理完成")
    log.info("又一条 info")
    log.warning("注意")
    log.warning("又一个 warning")
    log.error("出错了")
    log.error("又一个 error")
    log.error("第三个 error")
    # show_summary=True，脚本退出时自动打印
