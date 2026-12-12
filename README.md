# finance-polish-zh

**中文金融学术写作润色** · v1.0.0

用于中文金融研究生作业、财务分析、估值报告和实证论文。保留财务数据、公式、引文和原有判断，压缩重复解释。Word 默认另存副本，修改后逐段核对数字、结论和排版。

[完整使用说明](.agents/skills/finance-polish-zh/README.md) · [核心规则](.agents/skills/finance-polish-zh/SKILL.md) · [修改个人偏好](.agents/skills/finance-polish-zh/references/preferences.md) · [版本记录](.agents/skills/finance-polish-zh/CHANGELOG.md)

## 上手

在本地用 Codex 打开这个仓库，输入以下提示词。若要在其他课程项目中反复使用，请按[个人安装说明](.agents/skills/finance-polish-zh/README.md#如何让-codex-找到技能)复制技能目录到用户级路径。

> $finance-polish-zh 请润色这段公司估值分析。删去重复免责声明，保留关键假设、数字、表号和底稿引用，修改后对照原文检查结论。

> $finance-polish-zh 请把这份 Word 报告另存为润色稿。保留原文件格式与图表，核对所有改动段落的数据归属和结论，单列未能确认的地方。

## 维护

- 在 [preferences.md](.agents/skills/finance-polish-zh/references/preferences.md) 中追加自己认可的脱敏改写样例。
- [金融示例](.agents/skills/finance-polish-zh/references/finance.md) 说明如何区分同比与环比、百分比与百分点、预测与事实、关联与因果。
- [Word 说明](.agents/skills/finance-polish-zh/references/word.md) 介绍只读比较和局部替换。检查工具仅使用 Python 3.10 及以上标准库，不能代替语义复核或实际分页检查。
- 测试命令为 `python -B -m unittest discover -s .agents/skills/finance-polish-zh/tests -v`。保留反例，防止修改规则时把正确表达一并删掉。
- [上游来源及许可](.agents/skills/finance-polish-zh/THIRD_PARTY_NOTICES.md) 记录两套参考规则及其版本。

请只提交规则、工具及虚构样例。实际报告、底稿和替换计划留在本机。
