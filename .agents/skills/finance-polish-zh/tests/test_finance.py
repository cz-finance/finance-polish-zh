"""Offline checks using invented content. Run from the skill directory."""
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from check import MAIN, compare, diff_text
from word_patch import edit

PREFIX = """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><w:body>"""
BODY = """<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>从结果来看，营业收入同比增长3.2%[7]。</w:t></w:r></w:p>
<w:tbl><w:tr><w:tc><w:p><w:r><w:t>不改动</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
<w:p><m:oMath><m:r><m:t>R=x+y</m:t></m:r></m:oMath></w:p>
<w:p><w:r><w:t>需要</w:t></w:r><w:r><w:t>指出，样本有限。</w:t></w:r></w:p>
<w:p><w:hyperlink><w:r><w:t>见原文</w:t></w:r></w:hyperlink></w:p>
<w:p><w:r><w:t>参考文献</w:t></w:r></w:p><w:p><w:r><w:t>某研究，2023年。</w:t></w:r></w:p>"""
END = "</w:body></w:document>"


def fixture(path, body=BODY, style="宋体"):
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.writestr(MAIN, PREFIX + body + END)
        z.writestr("word/styles.xml", style)
        z.writestr("word/media/image.png", b"test bytes")


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = [Path(tmp.name)/x for x in ("a.docx", "b.docx")]
        fixture(self.a)

    def test_fact_guards(self):
        for x, y in [
            ("1,300.00万元", "1,300.00亿元"), ("−5.1%", "5.1%"),
            ("(50)", "50"), ("5.0%", "5%"), ("3%", "3个百分点"),
            ("0.42", "0.43"), ("同比", "环比"), ("营业收入", "主营业务收入"),
            ("归母净利润", "扣非归母净利润"), ("图2", "图3"), ("表5", "表6"),
            ("参考[8–10]", "参考[8–11]"), ("底稿“利润表”C12", "底稿“现金流”C12"),
            ("D7:E9", "D7:F9"), ("FCFF=EBIT-T", "FCFF=EBIT+T"),
            ("1.0、2.0", "2.0、1.0"), ("2025年第四季度", "2025年第三季度"),
            ("30bp", "30%"), ("10亿", "10万"), ("2025Q2","2025Q3"),
            ("三个百分点", "五个百分点"), ("A公司", "B公司"), ("百分之十", "百分之九"), ("见图一", "见图二"),
        ]:
            with self.subTest(x=x):
                self.assertTrue(diff_text(x, y, "例")[0])

    def test_meaning_flags(self):
        for x, y in [("可能相关", "导致"), ("未显著", "显著"), ("收入下降", "收入增长"), ("预计盈利", "盈利"), ("收入上涨", "收入下跌")]:
            self.assertTrue(diff_text(x, y, "例")[1])

    def test_docx_patch(self):
        before = self.a.read_bytes()
        edits, hints = edit(self.a, self.b, [{"paragraph":1, "old":"从结果来看，营业收入", "new":"营业收入"}])
        self.assertEqual((edits,hints), (["正文段1"], []))
        self.assertEqual(before, self.a.read_bytes())
        self.assertEqual(compare(self.a, self.b)[:2], ([], []))
        with ZipFile(self.b) as z:
            self.assertEqual(z.read(MAIN).decode(), PREFIX+BODY.replace("从结果来看，","")+END)
            self.assertEqual(z.read("word/media/image.png"), b"test bytes")

    def test_rejected_edits(self):
        for i, old, new in [(1, "3.2%", "3.3%"), (1, "同比", "环比"), (2, "x", "z"), (3, "需要指出", "提示"), (4, "原文", "图"), (6, "某研究", "其他研究")]:
            with self.assertRaises(ValueError):
                edit(self.a, self.b, [{"paragraph":i,"old":old,"new":new}])
            self.assertFalse(self.b.exists())

    def test_layout_and_objects(self):
        for x, y in [("不改动", "改动"), ("R=x+y", "R=y+x"), ("w:b/", "w:i/"), ("见原文","见索引"), ("某研究", "研究")]:
            fixture(self.b, BODY.replace(x,y))
            self.assertTrue(compare(self.a,self.b)[0])
        fixture(self.b, style="其他字体")
        self.assertTrue(compare(self.a,self.b)[0])

    def test_no_overwrite(self):
        fixture(self.b)
        content = self.b.read_bytes()
        with self.assertRaises(ValueError):
            edit(self.a, self.b, [{"paragraph":1,"old":"从结果来看，营业收入","new":"营业收入"}])
        self.assertEqual(self.b.read_bytes(), content)

    def test_text(self):
        for ext in [".txt",".md"]:
            a,b = self.a.with_suffix(ext), self.b.with_suffix(ext)
            a.write_text("净利润约5亿元。", encoding="utf-8")
            b.write_text("净利润约5万元。", encoding="utf-8")
            self.assertTrue(compare(a,b)[0])


if __name__ == "__main__":
    unittest.main()
