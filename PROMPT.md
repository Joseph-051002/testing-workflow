# 通用 AI 启动提示

请读取本目录 `AGENTS.md`、`方法论/01-测试工作章程.md` 和与当前任务相关的专项章程、技能。按主章程的 4 阶段（Plan → Execute → Report → Close）及三个检查点执行完整测试；局部任务只做对应部分。先检测当前环境，所有 `<...>` 占位符都从当前任务取得。每个结论附预期、实际、证据与未覆盖范围。

新建项目可用 `python workflow.py init <项目目录>`；每步推进前可运行 `python workflow.py next <项目目录>` 获取唯一明确的下一步；复算统计与证据文件用 `python workflow.py summary <项目目录> --strict --check-files`；确认检查点用 `python workflow.py checkpoint <项目目录> --pass {start|execute|close|closed}`；生成报告用 `python workflow.py report <项目目录> --format both --check-files`。

