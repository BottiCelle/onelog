import os
import subprocess
import sys

from rich.text import Text


def run_logger(code):
    env = dict(os.environ, FORCE_COLOR="1", TERM="xterm", COLUMNS="120")
    env.pop("NO_COLOR", None)
    return subprocess.run(
        [sys.executable, "-c", "from onelog import get_logger\n" + code],
        capture_output=True, text=True, env=env,
    )


def test_note_threshold_and_plain_file(tmp_path):
    path = tmp_path / "run.log"
    result = run_logger(f"""
log = get_logger(level="NOTE", log_file={str(path)!r}, show_summary=False)
assert log.level == 25
log.info("hidden")
log.note("step %d", 2)
log.setLevel("WARNING")
log.note("hidden")
""")
    assert result.returncode == 0, result.stderr
    assert "hidden" not in result.stdout
    record = path.read_text(encoding="utf-8")
    assert record.count("\n") == 1
    assert "NOTE" in record and "<string>:6 | step 2" in record
    assert "\x1b" not in record


def test_terminal_colors_cover_labels_and_entire_messages():
    result = run_logger("""
log = get_logger("demo", show_summary=False, gen_log=False, show_time=False)
log.note("step 42")
log.warning("retry 42")
log.error("failed 42")
log.fatal("stop 42")
""")
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert len(lines) == 4
    for line, (label, message, color) in zip(lines, [
        ("NOTE", "step 42", 2),
        ("WARNING", "retry 42", 3),
        ("ERROR", "failed 42", 1),
        ("FATAL", "stop 42", 5),
    ]):
        rendered = Text.from_ansi(line)
        assert rendered.plain.split() == [label, *message.split()]
        for i, char in enumerate(rendered.plain):
            if not char.isspace():
                assert any(
                    span.start <= i < span.end and span.style.color
                    and span.style.color.number == color
                    for span in rendered.spans
                ), line


def test_default_terminal_repeats_timestamp_for_same_second():
    result = run_logger("""
import logging
from onelog import NOTE

log = get_logger("demo", gen_log=False, show_summary=False)
for message in ("first", "second"):
    record = logging.LogRecord("demo", NOTE, "example.py", 1, message, (), None)
    record.created = 1700000000
    log.handle(record)
""")
    assert result.returncode == 0, result.stderr
    first, second = Text.from_ansi(result.stdout).plain.splitlines()
    timestamp = first.split()[0]
    assert timestamp.startswith("[") and timestamp.endswith("]")
    assert second.split() == [timestamp, "NOTE", "second"]


def test_summary_counts_only_visible_notes():
    result = run_logger("""
log = get_logger("demo", gen_log=False)
log.note("first")
log.note("second")
log.setLevel("WARNING")
log.note("hidden")
""")
    assert result.returncode == 0
    assert "NOTE: 2" in " ".join(Text.from_ansi(result.stdout).plain.split())
