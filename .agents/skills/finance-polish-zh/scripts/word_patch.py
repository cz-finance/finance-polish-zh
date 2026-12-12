"""Apply reviewed, literal one-run replacements to a NEW Word file."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZipFile, BadZipFile
from check import MAIN, W, compare, editable, load_doc, paragraph_text

PLAIN_NODE = re.compile(rb"<w:t(?:\s[^<>]*?)?(?<!/)>([^<]*)</w:t>")


def build(src: Path, plan: list):
    root, other, raw = load_doc(src)
    if any(k.startswith("_xmlsignatures/") or k.endswith("vbaProject.bin") for k in other):
        raise ValueError("签名或宏文件请另行处理")
    nodes = list(root.iter(W+"t"))
    entries = list(PLAIN_NODE.finditer(raw))
    if not isinstance(plan, list) or not plan:
        raise ValueError("请提供非空 JSON 数组")
    if len(nodes) != len(entries) or raw.decode("utf-8").encode("utf-8") != raw:
        raise ValueError("无法一一对应原始文本节点，停止写入")
    positions = dict(zip(nodes, entries))
    eligible = dict(editable(root))
    changed = {}
    for item in plan:
        if not isinstance(item, dict) or set(item) != {"paragraph", "old", "new"}:
            raise ValueError("每条替换需且仅需 paragraph、old、new")
        idx, old, new = item["paragraph"], item["old"], item["new"]
        if type(idx) is not int or idx not in eligible:
            raise ValueError(f"段落 {idx} 受保护或不存在")
        if not all(isinstance(t, str) and t.strip() and "\n" not in t and "\r" not in t and "\t" not in t for t in (old, new)) or old == new:
            raise ValueError(f"段落 {idx} 需提供不同的单行非空文本")
        p = eligible[idx]
        hits = [n for n in p.iter(W+"t") if old in (n.text or "")]
        if paragraph_text(p).count(old) != 1 or len(hits) != 1:
            raise ValueError(f"段落 {idx} 原句不唯一、跨文本节点或没有匹配")
        node = hits[0]
        if node in changed:
            raise ValueError(f"段落 {idx} 同一节点请合并为一次替换")
        value = node.text.replace(old, new, 1)
        if (value != value.strip()) and node.get("{http://www.w3.org/XML/1998/namespace}space") != "preserve":
            raise ValueError("不能引入可能被 Word 删除的首尾空白")
        changed[node] = value

    for node, value in sorted(changed.items(), key=lambda pair: positions[pair[0]].start(), reverse=True):
        start, end = positions[node].span(1)
        raw = raw[:start] + escape(value).encode("utf-8") + raw[end:]
        node.text = value
    if ET.tostring(ET.fromstring(raw)) != ET.tostring(root):
        raise ValueError("正文与预期改动不一致")
    return raw


def edit(src: Path, dst: Path, plan: list):
    if src.suffix.lower() != ".docx" or dst.suffix.lower() != ".docx" or dst.exists():
        raise ValueError("请指定 .docx 源文件和不存在的 .docx 输出路径")
    raw = build(src, plan)
    with tempfile.TemporaryDirectory(dir=dst.parent) as folder:
        tmp = Path(folder)/"candidate.docx"
        with ZipFile(src) as original, ZipFile(tmp, "w") as out:
            out.comment = original.comment
            for item in original.infolist():
                out.writestr(item, raw if item.filename == MAIN else original.read(item))
        errors, hints, changes = compare(src, tmp)
        if errors or not changes:
            raise ValueError("禁止写出有保护项差异或无改动的文件\n" + "\n".join(errors))
        data = tmp.read_bytes()
        with dst.open("xb") as result:
            result.write(data)
    return changes, hints


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--list", action="store_true", help="列出可定位的段落号与开头，仅在本地查看")
    p.add_argument("--plan", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    try:
        if a.list:
            for i, para in editable(load_doc(a.source)[0]):
                print(i, paragraph_text(para)[:72])
            return 0
        if not (a.plan and a.out):
            p.error("请同时指定 --plan 和 --out，或仅用 --list")
        plan = json.loads(a.plan.read_text(encoding="utf-8-sig"))
        changes, hints = edit(a.source, a.out, plan)
        print("已另存候选稿", a.out, "、".join(changes))
        for msg in hints:
            print("关注", msg)
        print("请回读所有改动并检查实际分页。")
        return 1 if hints else 0
    except (OSError, BadZipFile, ValueError, ET.ParseError, RuntimeError) as exc:
        print("操作中止", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
