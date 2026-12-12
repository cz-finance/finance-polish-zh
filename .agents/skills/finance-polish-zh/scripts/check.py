"""Read-only comparison for Chinese finance writing. Python 3.10+, stdlib only."""
from __future__ import annotations

import argparse
import copy
import hashlib
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MAIN = "word/document.xml"
BLOCKED = {W + tag for tag in (
    "tbl hyperlink fldSimple fldChar instrText footnoteReference endnoteReference "
    "drawing pict object altChunk sdt ins del moveFrom moveTo commentRangeStart "
    "commentReference bookmarkStart bookmarkEnd customXml txbxContent numPr "
    "lastRenderedPageBreak"
).split()} | {M + "oMath", M + "oMathPara"}

# Keep runs and their order. A digit inventory alone misses unit and sign changes.
SIGN = r"[+\-−–－±负]?"
NUM = SIGN + r"(?:\d{1,3}(?:[,，]\d{3})+|\d+)(?:\.\d+)?(?:[Ee][+\-]?\d+)?"
UNIT = (
    r"(?:\s*(?:个?百分点|个?基点|bp(?:s)?\b|[%％‰‱]|"
    r"(?:万亿|十亿|亿|百万|万|千万|十万|千)?(?:元/股|港元|美元|人民币|元|股|吨|件|支|倍|家|人|天|期|年|个月|月|日)|"
    r"万亿|千万|十万|亿|百万|万|千|[AQH][1-4]?(?![a-zA-Z0-9])|[EeAaFf](?![a-zA-Z])))?"
)
PATTERNS = {
    "数字或单位": re.compile(r"[（(]" + NUM + UNIT + r"[）)]|" + NUM + UNIT, re.I),
    "中文数量及简称": re.compile(
        r"(?:百分之|千分之|万分之)[零〇一二三四五六七八九十百千万亿两点]+"
        r"|[零〇一二三四五六七八九十百千万亿两点]+(?:个?百分点|个?基点|倍|亿元|万元|元|万股|亿股|成)"
        r"|(?:[A-Z]{1,6}|[甲乙丙丁戊己庚辛壬癸])(?:公司|集团|银行|证券|基金|品牌)"
    ),
    "引证或底稿": re.compile(
        r"https?://[^\s，。；、）】>]+|(?:图|表|附录|式|第)\s*[A-Z一二三四五六七八九十百\d]+(?:[.－\-–—]\d+)*(?:页|章|节|行|列)?"
        r"|[\[［【][^\]］】\n]{1,150}[\]］】]|[（(][^()（）\n]{0,60}(?:19|20)\d\d[a-z]?[）)]"
        r"|(?:底稿|工作表|Sheet)\s*[“「《‘'\"【]?[\w\u4e00-\u9fff.\-]+"
        r"|[\w\u4e00-\u9fff]+_[\w\u4e00-\u9fff]+"
        r"|(?:'[^'\n]+'!)?(?<![A-Za-z])\$?[A-Z]{1,3}\$?\d+(?:\s*[:：]\s*\$?[A-Z]{1,3}\$?\d+)?"
    ),
    "公式": re.compile(
        r"\\\[.*?\\\]|\\\(.*?\\\)|\$\$.*?\$\$|(?<!\\)\$(?!\d)[^$\n]+\$"
        r"|(?:[A-Za-z0-9_Δβ()+*/\-.%&]+\s*)?(?:=|＝|≤|≥|≈|≠|<|>)[^，。；\n]*"
        r"|(?:[A-Za-z0-9_Δβ.]+[ \t]*[÷×+*/^−][ \t]*)+[A-Za-z0-9_Δβ.]+", re.S
    ),
    "口径或期间": re.compile(
        r"同比|环比|年化|复合增长率|累计|单季|[一二三四]季度|上半年|下半年|期初|期末|年末|月末|"
        r"合并口径|个别报表|集团|母公司|主品牌|并表|主营业务收入|营业收入|扣非归母|归母|少数股东|"
        r"扣非|净利润|公允价值|账面价值|有息负债|在外股数|总股本|基准情景|乐观情景|悲观情景|"
        r"毛利率|净利率|销售费用率|经营活动现金流量净额|含税|不含税|亿元|万元|万股|美元|港元|"
        r"(?<![A-Za-z])(?:WACC|RONIC|ROIC|DCF|FCFF|FCFE|EBITDA|EBIT|NOPLAT|NOPAT|NPV|IRR|EPS|ROE|ROA|P/E|P/B|PE|PB|Beta|GMV)(?![A-Za-z])", re.I
    ),
}
SIGNALS = re.compile(
    r"未显著|不显著|显著|相关|因果|导致|证明|假设|预计|可能|有望|估计|预测|"
    r"不支持|支持|不能|不一定|未能|不再|未|无|下降|下滑|收窄|减少|降低|低于|"
    r"上升|上调|下调|上涨|下跌|回升|回落|上行|下行|升至|降至|增至|减至|增长|增加|扩大|高于|转正|转负|改善|恶化|亏损|盈利"
)


def diff_text(before: str, after: str, label: str):
    errors, attention = [], []
    for name, regex in PATTERNS.items():
        a, b = [regex.findall(x) for x in (before, after)]
        if a != b:
            idx = next((i for i, pair in enumerate(zip(a, b)) if pair[0] != pair[1]), min(len(a), len(b)))
            left = a[idx] if idx < len(a) else "∅"
            right = b[idx] if idx < len(b) else "∅"
            errors.append(f"{label} {name}第{idx+1}项 {left[:80]!r} → {right[:80]!r}")
    if SIGNALS.findall(before) != SIGNALS.findall(after):
        attention.append(f"{label} 比较方向、条件或语气有变化，请逐句复核")
    if before.strip() and not after.strip():
        attention.append(f"{label} 内容被删除，请核对信息是否完整")
    return errors, attention


def load_doc(path: Path):
    with ZipFile(path) as z:
        names = z.namelist()
        if len(set(names)) != len(names) or MAIN not in names:
            raise ValueError("DOCX 缺少正文或存在重名部件")
        main = z.read(MAIN)
        others = {k: hashlib.sha256(z.read(k)).digest() for k in names if k != MAIN}
    if b"<!DOCTYPE" in main.upper():
        raise ValueError("不处理包含 DTD 的正文")
    root = ET.fromstring(main)
    if root.tag != W+"document" or root.find(W+"body") is None:
        raise ValueError("仅支持常规 WordprocessingML DOCX")
    return root, others, main


def paragraph_text(p):
    return "".join(n.text or "" for n in p.iter(W+"t"))


def editable(root):
    """Only plain, direct body paragraphs. All other objects remain frozen."""
    refs = False
    for i, p in enumerate(root.find(W+"body").findall(W+"p"), 1):
        line = paragraph_text(p).strip()
        if re.fullmatch(r"(?:[一二三四五六七八九十、.\d ]*)?(?:参考文献|参考资料|References|Bibliography)\s*[：:]?", line, re.I):
            refs = True
        style = p.find(f"{W}pPr/{W}pStyle")
        name = style.get(W+"val", "") if style is not None else ""
        if refs or not line or re.search("heading|title|caption|bibliography|脚注|题注|目录|表题|标题|资料注|文献", name, re.I):
            continue
        if re.match(r"^(?:图|表|附表|附图)\s*[A-Z一二三四五六七八九十\d]|^(?:资料来源|数据来源|来源[：:]|底稿|注[：:]|[\[［]\d+)", line):
            continue
        if any(n.tag in BLOCKED for n in p.iter()):
            continue
        yield i, p


def skeleton(root):
    view = copy.deepcopy(root)
    for _, p in editable(view):
        for n in p.iter(W+"t"):
            n.text = ""
    return ET.tostring(view, encoding="utf-8")


def compare(before: Path, after: Path):
    ext = before.suffix.lower()
    if ext != after.suffix.lower() or ext not in (".txt", ".md", ".docx"):
        raise ValueError("仅接受同格式 .txt、.md 或 .docx 文件")
    errors, attention, changes = [], [], []
    if ext == ".docx":
        x, a, _ = load_doc(before)
        y, b, _ = load_doc(after)
        for name in sorted(set(a) | set(b)):
            if a.get(name) != b.get(name):
                errors.append("非正文部件有差异，需核对 " + name)
        if skeleton(x) != skeleton(y):
            errors.append("正文结构、样式或受保护内容发生变化，请检查表格、公式、域和引用")
        blocks = [{i: paragraph_text(p) for i, p in editable(root)} for root in (x, y)]
        unit = "正文段"
    else:
        blocks = [dict(enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1)) for f in (before, after)]
        unit = "行"
    old, new = blocks
    for i in sorted(set(old) | set(new)):
        u, v = old.get(i, ""), new.get(i, "")
        if u == v:
            continue
        label = f"{unit}{i}"
        changes.append(label)
        e, h = diff_text(u, v, label)
        errors.extend(e)
        attention.extend(h)
    return errors, attention, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        errors, hints, changes = compare(args.before, args.after)
    except (OSError, ValueError, BadZipFile, ET.ParseError, RuntimeError) as exc:
        print("无法检查", exc, file=sys.stderr)
        return 2
    print("可比较文字的变更位置", "、".join(changes) or "无")
    for e in errors:
        print("差异", e)
    for hint in hints:
        print("关注", hint)
    print(f"需核实差异 {len(errors)} 项，语义提醒 {len(hints)} 项。请另核对数据归属、结论及实际分页。")
    return 1 if errors or hints else 0


if __name__ == "__main__":
    sys.exit(main())
