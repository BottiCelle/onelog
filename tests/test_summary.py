import os
import subprocess
import sys


def run_script(code):
    return subprocess.run(
        [sys.executable, "-c", "from onelog import get_logger\n" + code],
        env=dict(os.environ, TERM="dumb", NO_COLOR="1", COLUMNS="100"),
        capture_output=True,
        text=True,
    )


def test_summary_includes_zero_fatals_without_callback():
    result = run_script("get_logger(gen_log=False)")
    assert result.returncode == 0, result.stderr
    assert "FATAL: 0" in " ".join(result.stdout.split())


def test_latest_callback_runs_between_counts_and_file(tmp_path):
    path = tmp_path / "job.log"
    result = run_script(f"""
from onelog import set_summary_callback
set_summary_callback(lambda console: console.print("obsolete"))
log = get_logger(log_file={str(path)!r})
def summary(console):
    console.rule("Job Summary")
    console.print(status)
set_summary_callback(summary)
status = "finished"
log.info("running")
""")
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "obsolete" not in out
    assert out.count("Job Summary") == 1
    assert out.index("FATAL:") < out.index("Job Summary") < out.index("finished")
    assert out.index("finished") < out.index("Log File:")
    assert "finished" not in path.read_text()


def test_callback_failure_preserves_exit_code_and_footer(tmp_path):
    result = run_script(f"""
from onelog import set_summary_callback
get_logger(log_file={str(tmp_path / "job.log")!r})
def broken(console):
    raise ValueError("bad data")
set_summary_callback(broken)
raise SystemExit(7)
""")
    assert result.returncode == 7
    assert "WARNING: Summary callback failed: bad data" in result.stderr
    assert "Traceback" not in result.stderr
    assert "Log File:" in result.stdout


SETUP = """
from onelog import set_summary_callback, log_summary
set_summary_callback(lambda console: console.print("custom result"))
"""


def test_clear_callback():
    result = run_script(SETUP + """
get_logger(gen_log=False)
set_summary_callback(None)
""")
    assert result.returncode == 0, result.stderr
    assert "Log Summary" in result.stdout
    assert "custom result" not in result.stdout


def test_disabled_summary_skips_callback():
    result = run_script(SETUP + "get_logger(gen_log=False, show_summary=False)")
    assert result.returncode == 0, result.stderr
    assert not result.stdout


def test_manual_summary_with_automatic_summary_disabled():
    result = run_script(SETUP + """
get_logger(gen_log=False, show_summary=False)
log_summary()
""")
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("custom result") == 1


def test_fatal_runs_callback_once():
    result = run_script(SETUP + "get_logger(gen_log=False).fatal('stop')")
    assert result.returncode == 1, result.stderr
    assert "FATAL: 1" in " ".join(result.stdout.split())
    assert result.stdout.count("custom result") == 1
