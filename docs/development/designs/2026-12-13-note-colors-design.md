# NOTE 与终端配色

新增 NOTE（25），介于 INFO 和 WARNING 之间。支持 log.note()、level="NOTE"
和整数阈值；使用标准日志参数格式化，保留调用者位置，汇总单列 NOTE。
终端等级标签和消息正文同时着色：NOTE 绿、WARNING 黄、ERROR 红、FATAL 紫，时间和位置不变。
文件日志保持纯文本，FATAL 仍退出并返回 1。仅修改 onelog 源码，不发布或升级下游。
