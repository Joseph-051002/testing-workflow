# 通用辅助工具

下表命令在 `工具/可运行示例/` 目录运行。这些脚本只处理调用时明确给出的文件或地址，不内置公司、产品、账号或设备信息。AI 先按工作区根目录 `AGENTS.md` 与 `方法论/01-测试工作章程.md` 判断是否需要，再调用。

| 能力 | 命令 |
|---|---|
| URL 连通性 | `python utils/health_check.py <URL> [--status 200]` |
| 日志摘要 | `python utils/log_summary.py <日志路径> [--top 10]` |
| Word/Excel/CSV 读取 | `python utils/read_artifact.py <文件> [--sheet 工作表] [--max-rows 200]` |
| 截图 OCR | `python utils/ocr_image.py <图片或目录> [--output 文本文件]` |
| 测试数据 | `python utils/test_data.py [--seed 1]` |
| 测试图片 | `python utils/image_factory.py <输出目录> [--sizes 1x1,100x100,1920x1080]` |
| Markdown 转 Word | `python utils/md_to_docx.py <输入.md> <输出.docx>` |
| 结构化 Word 报告 | `python utils/report_docx.py --config <项目>/report_config.json --cases <项目>/02-测试用例.csv --output <项目>/报告.docx` |
| 交互式 HTML 报告 | `python utils/report_html.py --config <项目>/report_config.json --cases <项目>/02-测试用例.csv --output <项目>/报告.html` |
| 状态机导航 | `python ../../workflow.py next <项目目录>` |
| Markdown 断链检查 | `python utils/check_links.py` |
| 目录版本对比 | `python utils/diff_tree.py <旧目录> <新目录>` |
| APK 结构线索 | `python utils/apk_inspect.py <已授权的安装包.apk> [--output 线索.json]` |

`report_docx.py`、`report_html.py` 与 `workflow.py report` 共用同一套证据闸：通过和失败须填写预期结果、实际结果及证据路径，阻塞和跳过须填写预期结果和实际原因；加上 `--check-files` 后还会校验证据文件在本地真实存在。按状态应填的字段有缺口或文件缺失时，默认以退出码 3 拒绝生成报告。统计口径（通过率、五态分布、证据缺口）只在 `evidence.py` 定义一处，`workflow.py` 与双格式报告生成器都从它取值，不要另算。状态机流转规则定义在 `state.py`。

Word 读写需要基础依赖中的 `python-docx`。Excel、OCR 和图片生成使用 `requirements-optional.txt` 中的对应依赖。OCR 结果是辅助线索，关键文字需回看原图。图片生成的尺寸只作为素材，不代表产品的验收边界。
APK 脚本只读 ZIP 结构和小型清单文件，不提取接口域名、源代码或密钥；输出只是静态候选。

`tests/unit/` 是这些工具自己的单元测试（`evidence.py` 口径 + 报告证据闸），不需要设备或 demo server，可直接运行：`python -m pytest tests/unit -q`。
