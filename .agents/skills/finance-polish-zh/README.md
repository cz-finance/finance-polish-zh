# 中文金融学术写作润色 · finance-polish-zh

给中文金融课程作业、公司研究、估值报告和实证论文做小范围文字修改。优先保住数据、财务口径、公式、证据与作者判断。全文已经通顺时允许不改。

## 直接使用

在已加载技能的 Codex 会话中输入以下任一请求。把文件名换成自己的，或直接粘贴要改的段落。

**只审阅**

> $finance-polish-zh 只审阅第三节。找出重复免责声明、空泛总结和过度限定。列表给出原句、修改建议和理由，不改文件。

**直接改写**

> $finance-polish-zh 润色下面的金融论文段落。保留原有专业表达、数据与引文，不加新论点。只给可以替换的正文。

**保留 Word 版式**

> $finance-polish-zh 将原稿.docx 另存为润色稿.docx，保留表格、公式、题号、引用、字体和页面设置。逐段比对改前改后的数字和结论，说明未能验证的内容。底稿仅供核对，不能改动。

**只做核对**

> $finance-polish-zh 比对原稿和润色稿，只列改变了数据归属、财务口径、证据强度、引文或排版的地方，保留两个文件不变。

## 如何让 Codex 找到技能

从 ZIP 解压后，可直接把整个文件夹放到个人技能目录或项目技能目录。也可在独立 GitHub 仓库根目录维护这套文件，再把仓库克隆到相应的技能目录。

目录名保持为 `finance-polish-zh`，根文件为 [SKILL.md](SKILL.md)。按 [OpenAI 的 Skill 目录说明](https://learn.chatgpt.com/docs/build-skills)，有两种使用位置。

- 项目内使用时，保持在仓库的 `.agents/skills/finance-polish-zh/` 下。在本地打开该仓库或其子目录，输入 `$finance-polish-zh`。
- 跨课程使用时，从本地仓库根目录、解压后包含此文件夹的上级目录或技能本身的目录运行下面的 PowerShell 命令，把整个目录复制到个人技能目录。首次安装时若同名目录已存在，命令会停止。更新前先比较本地偏好，避免覆盖自己的修改。云端提交不会自动更新另一份本地副本。

```powershell
$source = Join-Path (Get-Location) '.agents/skills/finance-polish-zh'
if (Test-Path -LiteralPath './finance-polish-zh/SKILL.md') { $source = Join-Path (Get-Location) 'finance-polish-zh' }
if (Test-Path -LiteralPath './SKILL.md') { $source = (Get-Location).Path }
$base = Join-Path $HOME '.agents/skills'
$dest = Join-Path $base 'finance-polish-zh'
$entry = Join-Path $source 'SKILL.md'
if (-not (Test-Path -LiteralPath $entry -PathType Leaf) -or -not (Select-String -LiteralPath $entry -Pattern '^name: finance-polish-zh$' -Quiet)) { throw '当前目录未找到 finance-polish-zh' }
if (Test-Path -LiteralPath $dest) { throw '已存在同名技能，请先比较版本' }
New-Item -ItemType Directory -Path $base -Force | Out-Null
New-Item -ItemType Directory -Path $dest | Out-Null
foreach ($item in @('SKILL.md','agents','references','scripts','tests','README.md','CHANGELOG.md','THIRD_PARTY_NOTICES.md')) {
    Copy-Item -LiteralPath (Join-Path $source $item) -Destination $dest -Recurse -ErrorAction Stop
}
```

首次使用可在新会话中查看技能列表。若两个目录都安装了同名技能，维护时请明确使用哪一份。

## 哪些事情可以自动检查

- [只读校验工具](scripts/check.py) 按段或按行比较数字、符号、单位、常见财务口径、公式、图表及引用标记，并提示部分方向和语气变化。
- [Word 小范围替换](scripts/word_patch.py) 使用已确认的 JSON 清单，仅处理可安全定位的普通正文节点，拒绝覆盖原件。它不会自行调用大模型或联网。具体操作见 [Word 说明](references/word.md)。
- 编辑者逐段复核数据归属、证据与结论，再检查真实分页。脚本无法单独验证因果、事实真伪或 Word 视觉效果。此技能不承诺任何 AI 检测分数。

## 怎样持续改进

| 想改什么 | 入口 |
|---|---|
| 教师要求、个人用词、篇章习惯、喜欢的句式 | [个人偏好](references/preferences.md) |
| 财务科目、估值、实证回归、易改错的案例 | [金融示例](references/finance.md) |
| 全部任务都要遵守的顺序与检查 | [主规则](SKILL.md) |
| 某个错误应该自动发现 | [回归用例](tests/test_finance.py) 和 [检查逻辑](scripts/check.py) |
| 记录变更与上游来源 | [版本记录](CHANGELOG.md) 和 [参考许可](THIRD_PARTY_NOTICES.md) |

更新习惯时可直接说“把我认可的这对句子脱敏后写进个人偏好，只调整结论段风格，保留原有检查”。每个新规则尽量配一条应修改的例子和一条应原样保留的例子。不要将真实作业、未发表材料、替换清单和个人路径提交到仓库。

在技能目录下，使用 Python 3.10 或更高版本运行离线测试。脚本只用标准库。

```powershell
python -B -m unittest discover -s tests -v
python -B scripts/check.py "原稿.docx" "润色稿.docx"
```
