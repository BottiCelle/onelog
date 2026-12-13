# onelog 📝

**[中文](README.md) | English**

A lightweight Python logging module built on [Rich](https://github.com/textualize/rich).

## Features

- 🎨 Matching label and message colors (NOTE green, WARNING yellow, ERROR red, FATAL purple)
- 📁 Optional file logging (plain text)
- Each terminal entry shows a timestamp by default, even within the same second. Set `show_time=False` to hide it.
- 📍 File path & line number display (toggleable)
- 📊 Auto log summary on script exit
- 💀 `log.fatal()` — print and exit
- 🔧 Multi-module support — top-level config overrides sub-modules

## Requirements

- Python 3.8+
- `rich` (only dependency)

```bash
python3 -m pip install onelogg
```

You can also install a tagged release directly from GitHub:

```bash
python3 -m pip install "git+https://github.com/BottiCelle/onelog.git@v0.1.5"
```

The current version is `0.1.5`. Install `onelogg` and import `onelog`.

## Usage

`log.note()` is available starting with 0.1.3.
`NOTE` (25) sits between INFO and WARNING. Pass `level="NOTE"` on the first
`get_logger()` call to hide DEBUG and INFO. WARNING also hides NOTE.
Log files remain plain text.

```python
from onelog import get_logger

log = get_logger(__name__, level="DEBUG", show_loc=True, log_file="app.log")

log.debug("debug message")
log.info("info message")
log.note("completed step %d", 2)
log.warning("warning message")
log.error("error message")
log.fatal("fatal error, script exits here")
```

See [`examples/multi/`](examples/multi/) for the complete runnable multi-module
example:

```bash
python examples/multi/main.py
```

## Type checking

Starting with `onelogg` 0.1.2, the wheel ships PEP 561 inline types. Type
checkers such as Pyright and mypy discover the `onelog` types automatically,
so consumers no longer need to maintain a local `.pyi` file.

## Log summary

The summary prints automatically when the script exits:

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

### Custom summary (0.1.5)

The callback receives the same Rich Console after all six counts (including
zero FATALs) and before the optional log path. It can read the final result:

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

Registration replaces the previous process-wide callback. Pass `None` to clear it.
Console output bypasses the log file and counters. Both normal exit and
`log.fatal()` trigger the summary. Set `show_summary=False` on the first
`get_logger()` call to disable automatic summaries. Manual calls to
`onelog.log_summary()` still work. Ordinary callback exceptions produce a
warning on stderr without changing the exit code.

## License

MIT
