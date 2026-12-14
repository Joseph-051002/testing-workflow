# AI 测试工作流入口

此目录是一份通用的测试工作包。先读 `README.md` 的目录地图，再读 `方法论/01-测试工作章程.md`。按任务类型读取对应的 `方法论/` 文件和 `.agents/skills/` 技能；执行脚本前查 `工具/README.md`。

## 执行优先级

1. 用户当前指令、当前项目资料与授权范围。
2. 本入口的迁移规则与主章程的测试方法。
3. 专项章程、技能、模板和脚本。

保留文档中的历史示例数据、设备表现和命令仅用于说明方法，不代表当前设备、模型、服务或产品已经可用。遇到“本机已安装”“直接用现有配置”“已验证”等历史陈述，先检测当前环境、读取当前项目配置，再决定是否执行。`<...>` 为占位符，必须由当前项目提供，不能直接作为实参。

完整测试遵循主章程的 **4 个阶段（Plan → Execute → Report → Close）** 和 **CP-Start、CP-Execute、CP-Close** 三个检查点；检查点之间按当前授权连续推进并汇报。遇到不确定的进度或换新对话时，先运行 `python workflow.py next <项目目录>` 读取外置状态机指令。局部任务只执行对应范围。任何“通过”需要预期、实际和证据；没有执行的项目标记未执行或阻塞。

新建项目可用 `python workflow.py init <项目目录>` 一键生成模板骨架与 `state.json`。日常防失忆导航用 `python workflow.py next <项目目录>`；获用户确认后用 `python workflow.py checkpoint <项目目录> --pass {start|execute|close|closed}` 推进状态。用例统计一律用 `python workflow.py summary <项目目录> --strict --check-files` 复算，不要手写数字或用配置里的统计字段。出报告前必须确认缺口为零，然后用 `python workflow.py report <项目目录> --format both --check-files` 生成 `.docx` 与 `.html` 报告，否则报告生成器会以退出码 3 拒绝生成。统计口径只在 `工具/可运行示例/utils/evidence.py` 定义一处，不得在别处另算。

不得从此包以外的原工作区继承产品资料、账号、密钥、设备 ID 或历史结论。复制或分享当前项目证据前再做一次脱敏检查。

技能里的 `/read-docx`、`/read-xlsx` 等斜杠命令只在宿主已安装对应技能时使用；跨平台后可运行 `工具/可运行示例/utils/read_artifact.py`。缺少外部依赖或硬件时继续完成资料分析与用例设计，并把执行状态写为阻塞。
