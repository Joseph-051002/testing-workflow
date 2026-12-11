# Claude 测试工作流入口

先读取 `AGENTS.md`，再按其中顺序读取 `方法论/01-测试工作章程.md`、专项章程和需要的 `.agents/skills/` 技能。当前用户指令和当前项目资料优先；占位符与历史示例均需在当前环境核对。

新建项目可用 `python workflow.py init <项目目录>`，复算统计与校验文件用 `python workflow.py summary <项目目录> --strict --check-files`，生成报告用 `python workflow.py report <项目目录> --check-files`；不要手写数字，出报告前确认无证据缺口。

