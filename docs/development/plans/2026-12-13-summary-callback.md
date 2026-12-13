# 0.1.5 摘要回调

依据[设计](../designs/2026-12-13-summary-callback-design.md)，用真实子进程
调用 get_logger、set_summary_callback 和 log_summary。逐项验证计数、顺序、
替换清除、关闭自动摘要、fatal 和回调失败时的退出码。同步版本、双语示例，
运行全部 pytest、Pyright 并验证构建的 wheel。仅本地修改 onelog。
