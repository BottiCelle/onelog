# onelog 📝

**中文 | [English](README_en.md)**

基于 [Rich](https://github.com/textualize/rich) 的轻量级 Python 日志模块。

## 功能特性

- 🎨 终端等级标签和消息正文同色（NOTE 绿色、WARNING 黄色、ERROR 红色、FATAL 紫色）
- 📁 可选文件日志（纯文本）
- 默认每条终端日志都显示时间戳，即使在同一秒内。可用 `show_time=False` 关闭。
- 📍 显示文件名和行号（可开关）
- 📊 脚本退出时自动打印日志统计
- 💀 `log.fatal()` — 打印日志后立即退出脚本
- 🔧 多模块支持 — 顶层配置自动覆盖子模块

## 环境要求

- Python 3.8+
- 仅依赖 `rich`

```bash
python3 -m pip install onelogg
```

也可以直接从 GitHub 安装已标记的版本：

```bash
python3 -m pip install "git+https://github.com/BottiCelle/onelog.git@v0.1.5"
```

当前版本为 `0.1.5`，发行名为 `onelogg`，导入名为 `onelog`。

## 使用方法

从 0.1.3 起可使用 `log.note()`。
`NOTE`（25）介于 INFO 和 WARNING 之间。首次调用 `get_logger(level="NOTE")`
可隐藏 DEBUG 和 INFO；设为 WARNING 时也会隐藏 NOTE。日志文件不含颜色控制码。

```python
from onelog import get_logger

# 顶层模块配置（第一个调用 get_logger 的决定全局配置）
log = get_logger(__name__, level="DEBUG", show_loc=True, log_file="app.log")

log.debug("调试信息")
log.info("正常信息")
log.note("已完成第 %d 步", 2)
log.warning("警告信息")
log.error("错误信息")
log.fatal("致命错误，脚本将退出")
```

子模块不需要配置，直接用就行（自动继承顶层配置）：

```python
# finder.py
from onelog import get_logger

log = get_logger(__name__)

def find_data(query):
    log.debug(f"搜索: {query}")
    return []
```

可运行的完整版本见 [`examples/multi/`](examples/multi/)：

```bash
python examples/multi/main.py
```

## 类型检查

`onelogg` 0.1.2 起按照 PEP 561 发布 inline types。Pyright、mypy 等类型检查器
安装 wheel 后会自动识别 `onelog` 的类型，不再需要项目内维护额外的 `.pyi`
文件。

## 日志统计

脚本退出时自动打印统计信息，无需手动调用：

```
──────────────────────────────── 📊 Log Summary ────────────────────────────────
  DEBUG:   1
  INFO:    1
  NOTE:    1
  WARNING: 1
  ERROR:   1
  FATAL:   1

  Log File: /path/to/app.log
────────────────────────────────────────────────────────────────────────────────
```

### 自定义统计（0.1.5）

在六级计数（含零次的 FATAL）之后、日志文件路径之前插入自定义内容。
回调收到同一个 Rich Console，可在退出时读取最终结果：

```python
from onelog import get_logger, set_summary_callback

log = get_logger(__name__, gen_log=False)
result = "NOT_RUN"

def simulation_summary(console):
    console.rule("Simulation Summary")
    console.print(f"  Result : {result}")

set_summary_callback(simulation_summary)
log.note("Simulation finished")
result = "PASS"
```

进程内只保留最后注册的回调，传入 `None` 清除。用 `console.print()`
输出不会写入日志文件或改变计数。正常退出和 `log.fatal()` 退出都会触发统计。
首次调用 `get_logger(show_summary=False)` 可关闭自动统计，仍可手动调用
`onelog.log_summary()`。回调抛出普通异常时会向 stderr 输出警告，保留原退出码。

## License

MIT
