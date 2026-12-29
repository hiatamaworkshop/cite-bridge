# -*- coding: utf-8 -*-
"""抽出の頭書きと抽出の診断（設計 §4.6）の試験。一時フォルダに PDF と抽出テキストを作って動かす。

実行:  python -m pytest -q tests/test_extraction.py
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path
from unittest import mock

import test_bridge as tb

sys.path.insert(0, str(tb.BRIDGE.parent))
from cite_bridge.source import Source  # noqa: E402
from cite_bridge.util import find_file  # noqa: E402

try:
    import pymupdf
except ImportError:  # PDF を作れない環境では試験を飛ばす
    pymupdf = None

BIB = """Doe, J. (2020). A study of things. *Journal of Things*, 1(1), 1–3.
key: paper2020
（PDF: `paper2020.pdf`）
"""
SENTENCE = "Participants completed the task in twelve seconds and the results of the study were clear to all of us."
PAGE1 = SENTENCE + " The results of the study and the data in the paper are the basis of the claim."
PAGE2_HIDDEN = "Hidden OCR text: the scan of the page and the words of the study are recognized here."
PAGE3 = "The conclusion of the study is that the grids are faster than the lists of the users."
EXCERPT = f"""# paper2020

## e1
逐語: {SENTENCE}
強さ: 観察
要約: 課題は平均12秒で終わった。
言っていないこと: 雑音の中では測っていない。
記入: test
"""
CITATIONS = "# 引用\n対象: manuscript.md\n"
MANUSCRIPT = "Doe らの研究では、結果が示された（Doe, 2020）。\n"


def make_pdf(path, pages):
    """pages は (種類, 文字) の並び。種類 ocr は頁全体の画像の上に見えない文字（OCR の結果）を置く。"""
    d = pymupdf.open()
    for kind, body in pages:
        pg = d.new_page()
        if kind == "ocr":
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 200), False)
            pix.clear_with(255)
            pg.insert_image(pg.rect, pixmap=pix, keep_proportion=False)  # 頁の全体を覆う（版によって縦横比を保つ既定が違うため）
            pg.insert_text((72, 100), body, render_mode=3)
        else:
            pg.insert_text((72, 72), body)
    d.save(path)
    d.close()


PAGES = [("text", PAGE1), ("ocr", PAGE2_HIDDEN), ("text", PAGE3)]


@unittest.skipIf(pymupdf is None, "pymupdf が無い")
class ExtractionHeaderTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.write("bridge/bridge.toml", tb.CONFIG)
        self.write("bib.md", BIB)
        self.write("bridge/excerpts/paper2020.md", EXCERPT)
        (self.dir / "refs").mkdir()
        self.pdf = self.dir / "refs" / "paper2020.pdf"
        make_pdf(self.pdf, PAGES)
        self.txt = self.dir / "refs" / "_txt" / "paper2020.txt"

    def tearDown(self):
        def writable(func, path, _exc):
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(self.dir, onerror=writable)

    @staticmethod
    def clean_env():
        return tb.BridgeTest.clean_env()

    def run_bridge(self, *args):
        r = subprocess.run([sys.executable, "-X", "utf8", str(tb.BRIDGE), *args], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        return r.returncode, r.stdout + r.stderr

    def write(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")

    def read(self, name):
        return (self.dir / name).read_text(encoding="utf-8")

    def write_body(self, body):
        """頭書きの無い抽出テキスト（道具の以前の版が作った形）を置く。"""
        self.write("refs/_txt/paper2020.txt", body)

    @staticmethod
    def header_of(text):
        return text.split("-->", 1)[0]

    # ---- 頭書き（§4.1、§4.2、§4.6 の 1）

    def test_extract_writes_header_with_ocr_pages(self):
        code, out = self.run_bridge("extract", "paper2020")
        self.assertEqual(code, 0, out)
        text = self.txt.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("<!-- extract\n"))
        head = self.header_of(text)
        self.assertIn("\npdf: paper2020.pdf\n", head)
        self.assertIn(f"\nsha256: {hashlib.sha256(self.pdf.read_bytes()).hexdigest()}\n", head)
        self.assertIn("\npages: 3\n", head)
        self.assertIn("\nocr_pages: 2\n", head)
        body = text.split("-->\n", 1)[1]
        self.assertIn(f"\nbody_sha256: {hashlib.sha256(body.encode('utf-8')).hexdigest()}\n", head)
        self.assertIn(f"\nextractor: pymupdf {pymupdf.__version__}\n", head)
        self.assertIn(f"\nextracted: {datetime.date.today().isoformat()}\n", head)
        self.assertTrue(text.split("-->\n", 1)[1].startswith(SENTENCE))  # 頭書きの後に本文

    def test_no_ocr_pages_line_without_ocr(self):
        make_pdf(self.pdf, [("text", PAGE1), ("text", PAGE3)])
        self.assertEqual(self.run_bridge("extract", "paper2020")[0], 0)
        head = self.header_of(self.txt.read_text(encoding="utf-8"))
        self.assertIn("\npages: 2\n", head)
        self.assertNotIn("ocr_pages", head)

    def test_ocr_layer_pages_and_grade(self):
        self.run_bridge("extract", "paper2020")
        code, out = self.run_bridge("grade")
        self.assertEqual(code, 0, out)
        self.assertIn("PDF所持（OCR の文字の層）: 1  paper2020", out)
        self.assertIn("機械で照合できるもの 0 件", out)  # OCR の文字の層は数えない（§4.4）

    def test_ocr_pages_are_read_as_set(self):
        self.run_bridge("extract", "paper2020")
        self.assertEqual(Source(self.txt).ocr_pages(), {2})
        self.write_body("a\fb\f")
        self.assertEqual(Source(self.txt).ocr_pages(), set())  # 頭書きの無いものは空

    # ---- --header-only（§4.3、§4.6 の 2）

    def test_header_only_adds_header_and_keeps_body(self):
        body = f"{PAGE1}\f{PAGE2_HIDDEN}\f{PAGE3}\n"
        self.write_body(body)
        code, out = self.run_bridge("check")
        self.assertIn("頭書きが無い（extract --header-only で足す）", out)
        code, out = self.run_bridge("extract", "paper2020", "--header-only")
        self.assertEqual(code, 0, out)
        text = self.txt.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("<!-- extract\n"))
        self.assertEqual(text.split("-->\n", 1)[1], body)  # 本文は一字も変わらない
        head = self.header_of(text)
        self.assertIn("\nextractor: 不明（頭書きは後から足した）\n", head)
        self.assertIn(f"\nannotated: {datetime.date.today().isoformat()}\n", head)
        self.assertIn("\nocr_pages: 2\n", head)
        code, out = self.run_bridge("extract", "paper2020", "--header-only")  # 二度目は飛ばす
        self.assertEqual(code, 0, out)
        self.assertIn("既に頭書きがある", out)
        self.assertEqual(self.txt.read_text(encoding="utf-8"), text)

    def test_header_only_skips_text_that_is_not_utf8_and_goes_on(self):
        # 道具の外で作った抽出テキスト（Shift_JIS）は、止まらずに飛ばす。同じ実行で、UTF-8 の次の文献には頭書きが足される
        self.write("bib.md", BIB + "\nSmith, K. (2021). Another study. *Journal*, 2(1), 1–2.\nkey: paper2021\n（PDF: `paper2021.pdf`）\n")
        make_pdf(self.dir / "refs" / "paper2021.pdf", PAGES)
        sjis = "音声の研究の結果は、利用者に分かりやすい形で示された。\n".encode("shift_jis")
        with self.assertRaises(UnicodeDecodeError):
            sjis.decode("utf-8")  # 試験の前提: この字は UTF-8 として読めない
        (self.dir / "refs" / "_txt").mkdir(parents=True)
        (self.dir / "refs" / "_txt" / "paper2020.txt").write_bytes(sjis)
        self.write("refs/_txt/paper2021.txt", PAGE1 + "\n")
        code, out = self.run_bridge("extract", "--header-only")
        self.assertEqual(code, 0, out)
        self.assertIn("skip paper2020: refs/_txt/paper2020.txt は UTF-8 で読めない（頭書きを足さなかった）", out)
        self.assertEqual((self.dir / "refs" / "_txt" / "paper2020.txt").read_bytes(), sjis)  # バイトは変わらない
        self.assertIn("ok   paper2021:", out)
        self.assertTrue(self.read("refs/_txt/paper2021.txt").startswith("<!-- extract\n"))
        self.assertEqual(self.read("refs/_txt/paper2021.txt").split("-->\n", 1)[1], PAGE1 + "\n")

    def test_header_only_refuses_force(self):
        self.write_body(PAGE1)
        code, out = self.run_bridge("extract", "paper2020", "--header-only", "--force")
        self.assertNotEqual(code, 0)
        self.assertIn("一緒に使えない", out)
        self.assertEqual(self.txt.read_text(encoding="utf-8"), PAGE1)

    # ---- 照合から外す（§4.4、§4.6 の 3・4）

    def test_header_text_is_not_matched(self):
        self.run_bridge("extract", "paper2020")
        self.write("bridge/excerpts/paper2020.md", EXCERPT.replace(SENTENCE, "extractor: pymupdf"))
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertIn("@照合: 不一致", self.read("bridge/excerpts/paper2020.md"))

    def test_trailing_empty_page_is_not_counted(self):
        self.write_body("first page text\f")
        self.assertEqual(Source(self.txt).pages(), 1)
        self.write_body("first page text\fsecond page text\f\n")
        self.assertEqual(Source(self.txt).pages(), 2)
        self.write_body("first page text\f\fthird page text")
        self.assertEqual(Source(self.txt).pages(), 3)  # 途中の空の頁は数える

    # ---- 抽出の診断（§4.4、§4.5、§4.6 の 5〜7）

    def test_page_count_mismatch_is_note(self):
        self.run_bridge("extract", "paper2020")
        self.write_body(self.txt.read_text(encoding="utf-8").replace("\f", " "))  # 頭書きは残し、頁の区切りを消す
        self.assertEqual(self.run_bridge("derive")[0], 0)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("NOTE  bridge/excerpts/paper2020.md: 抽出の診断: 頁の区切りが PDF と合わない（PDF 3 頁、テキスト 1 頁", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)

    def test_replaced_pdf_is_note(self):
        self.run_bridge("extract", "paper2020")
        self.assertEqual(self.run_bridge("derive")[0], 0)
        make_pdf(self.pdf, [("text", "A different document with other words of the study and the paper.")])
        self.assertEqual(self.run_bridge("derive")[0], 0)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("NOTE  bridge/excerpts/paper2020.md: 抽出の診断: 抽出の後に PDF が替わった", out)

    # ---- 本文の指紋と、PDF との比べ直し（C89）

    EDITED = SENTENCE.replace("twelve seconds", "three seconds")

    def edit_body(self):
        """抽出した後に、抽出テキストと逐語の数を書き換える（C87 の D5）。"""
        self.assertEqual(self.run_bridge("extract", "paper2020")[0], 0)
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.write_body(self.txt.read_text(encoding="utf-8").replace(SENTENCE, self.EDITED))

    def test_edited_body_is_note_and_stops_strict(self):
        self.edit_body()
        self.write("bridge/excerpts/paper2020.md", self.read("bridge/excerpts/paper2020.md").replace(SENTENCE, self.EDITED))
        self.assertEqual(self.run_bridge("derive")[0], 0)
        text = self.read("bridge/excerpts/paper2020.md")
        self.assertIn("@照合: 一致", text)  # 照合だけでは気づかない
        self.assertNotIn("@抽出の診断", text)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)  # ふだんの check とコミットは止めない
        self.assertIn("NOTE  bridge/excerpts/paper2020.md: 抽出の診断: 本文が、抽出したときから変わっている", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.assertNotEqual(self.run_bridge("checkpoint")[0], 0)

    def test_edit_outside_the_excerpt_is_not_an_error(self):
        """逐語にかからない所を書き換えても、導く欄が古いという ERROR にはしない。"""
        self.assertEqual(self.run_bridge("extract", "paper2020")[0], 0)
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.write_body(self.txt.read_text(encoding="utf-8").replace("faster than the lists", "slower than the lists"))
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("本文が、抽出したときから変わっている", out)

    def test_line_endings_and_old_headers_are_not_edits(self):
        self.assertEqual(self.run_bridge("extract", "paper2020")[0], 0)
        self.assertEqual(self.run_bridge("derive")[0], 0)
        text = self.txt.read_text(encoding="utf-8")
        self.txt.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))  # git や編集の道具が改行を替えた
        self.assertNotIn("本文が、抽出したときから", self.run_bridge("check")[1])
        old = "\n".join(x for x in text.split("\n") if not x.startswith("body_sha256:"))  # 0.18.0 までの頭書き
        self.write_body(old.replace(SENTENCE, self.EDITED))
        self.assertNotIn("本文が、抽出したときから", self.run_bridge("check")[1])

    def test_text_corrected_by_a_person_needs_a_source_check(self):
        self.edit_body()
        self.write_body(self.txt.read_text(encoding="utf-8").replace("<!-- extract", "<!-- ocr", 1))
        self.assertEqual(self.run_bridge("derive")[0], 0)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("本文が、抽出したときから", out)
        self.assertIn("@要ヒューマンチェック: ", self.read("bridge/excerpts/paper2020.md"))
        self.assertIn("OCR の抽出", self.read("bridge/excerpts/paper2020.md"))

    def test_verify_compares_with_the_pdf_and_writes_nothing(self):
        self.edit_body()
        self.write("bridge/excerpts/paper2020.md", self.read("bridge/excerpts/paper2020.md").replace(SENTENCE, self.EDITED))
        before = {p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}
        code, out = self.run_bridge("extract", "--verify")
        self.assertEqual(code, 0, out)
        self.assertIn("違い paper2020: refs/_txt/paper2020.txt（抽出テキストにだけある行 1、PDF から作り直したものにだけある行 1。", out)
        self.assertIn("PDF 1頁目: Participants completed the task in three seconds", out)
        self.assertIn("作り直したものに無い逐語: paper2020#e1", out)
        self.assertIn("違いは書き換えとは限らない", out)
        self.assertEqual({p: p.read_bytes() for p in self.dir.rglob("*") if p.is_file()}, before)
        self.assertEqual(self.run_bridge("extract", "paper2020", "--force")[0], 0)
        out = self.run_bridge("extract", "paper2020", "--verify")[1]
        self.assertIn("ok   paper2020:", out)
        self.assertIn("比べたもの 1 件: 同じ 1、違い 0", out)
        for other in ("--force", "--header-only"):
            code, out = self.run_bridge("extract", "--verify", other)
            self.assertNotEqual(code, 0)
            self.assertIn("一緒に使えない", out)

    def test_verify_does_not_report_a_verbatim_that_differs_only_by_a_line_end_hyphen(self):
        """外で作った抽出は、行末のハイフンをつないでいることがある。写しは正しいので、逐語が無いとは言わない。"""
        make_pdf(self.pdf, [("text", PAGE1.replace("Participants completed", "Partici-\npants completed")), ("text", PAGE3)])
        self.write_body(f"{PAGE1}\f{PAGE3}\n")
        code, out = self.run_bridge("extract", "--verify")
        self.assertEqual(code, 0, out)
        self.assertIn("違い paper2020:", out)
        self.assertNotIn("作り直したものに無い逐語", out)

    def test_verify_reports_a_verbatim_that_matched_apart_from_punctuation(self):
        """句読点を除いて当たっていた逐語も、抽出テキストだけにあれば出す。句読点だけが違う抽出では出さない（C92）。"""
        self.edit_body()
        self.write("bridge/excerpts/paper2020.md",
                   self.read("bridge/excerpts/paper2020.md").replace(SENTENCE, self.EDITED.rstrip(".") + ";"))
        self.assertIn("作り直したものに無い逐語: paper2020#e1", self.run_bridge("extract", "--verify")[1])
        self.write("bridge/excerpts/paper2020.md", EXCERPT)
        self.write_body(f"{PAGE1.replace(',', ';').replace('.', ' .')}\f{PAGE3}\n")
        out = self.run_bridge("extract", "--verify")[1]
        self.assertIn("違い paper2020:", out)
        self.assertNotIn("作り直したものに無い逐語", out)

    def test_force_does_not_overwrite_text_corrected_by_a_person(self):
        self.edit_body()
        self.write_body(self.txt.read_text(encoding="utf-8").replace("<!-- extract", "<!-- ocr", 1))
        before = self.txt.read_bytes()
        code, out = self.run_bridge("extract", "--force")
        self.assertEqual(code, 0, out)
        self.assertIn("skip paper2020: refs/_txt/paper2020.txt は OCR か人が直したテキスト", out)
        self.assertEqual(self.txt.read_bytes(), before)

    def test_unreadable_characters_are_info(self):
        self.write_body(f"{PAGE1} ��\f{PAGE2_HIDDEN}\f{PAGE3}\n")
        self.assertEqual(self.run_bridge("extract", "paper2020", "--header-only")[0], 0)
        self.assertEqual(self.run_bridge("derive")[0], 0)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("INFO  bridge/excerpts/paper2020.md: 抽出の診断: 読めない字 2", out)
        self.assertNotIn("NOTE  bridge/excerpts/paper2020.md: 抽出の診断", out)

    def test_diagnosis_appears_in_propose_worksheet(self):
        self.write_body(f"{PAGE1} ��\f{PAGE2_HIDDEN}\f{PAGE3}\n")
        self.assertEqual(self.run_bridge("extract", "paper2020", "--header-only")[0], 0)
        self.write("bridge/citations.md", CITATIONS)
        self.write("manuscript.md", MANUSCRIPT)
        code, out = self.run_bridge("propose")
        self.assertEqual(code, 0, out)
        work = json.loads(self.read("bridge/candidates/work.json"))
        keys = [k for it in work["items"] for k in it["keys"] if k["key"] == "paper2020"]
        self.assertEqual(len(keys), 1, work)
        self.assertEqual(keys[0]["diagnosis"], ["読めない字 2（置換文字・私用領域・cid）"])
        self.assertIn("- 抽出の診断: 読めない字 2（置換文字・私用領域・cid）", self.read("bridge/candidates/work.md"))

    # ---- 頁の中の改頁記号（C65）

    def test_form_feed_inside_a_page_does_not_shift_locations(self):
        d = pymupdf.open()
        for body in (PAGE1, PAGE3):
            d.new_page().insert_text((72, 72), body)
        pg = d[0]
        stream = pg.get_contents()[0]  # 文字列の \f は、取り出すと改ページ文字になる
        d.update_stream(stream, d.xref_stream(stream) + b"\nBT /helv 11 Tf 72 700 Td (before\\fafter) Tj ET")
        d.save(self.pdf)
        d.close()
        self.assertIn("\f", pymupdf.open(self.pdf)[0].get_text())  # 試験の前提
        self.assertEqual(self.run_bridge("extract", "paper2020")[0], 0)
        self.assertEqual(Source(self.txt).pages(), 2)
        self.assertIn("before\nafter", self.txt.read_text(encoding="utf-8"))
        quote = "The conclusion of the study is that the grids are faster"
        self.write("bridge/excerpts/paper2020.md", EXCERPT.replace(SENTENCE, quote))
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertIn("PDF 2頁目", self.read("bridge/excerpts/paper2020.md"))
        self.assertNotIn("頁の区切りが PDF と合わない", self.run_bridge("check")[1])

    # ---- ファイル名の NFC と NFD（C66）

    def test_nfd_file_name_matches_nfc_bibliography(self):
        nfc = unicodedata.normalize("NFC", "がくせい")
        nfd = unicodedata.normalize("NFD", nfc)
        self.assertNotEqual(nfc, nfd)  # 試験の前提
        self.write("bib.md", BIB.replace("`paper2020.pdf`", f"`{nfc}.pdf`"))
        make_pdf(self.pdf, [("text", PAGE1), ("text", PAGE3)])
        self.pdf.rename(self.pdf.with_name(f"{nfd}.pdf"))
        code, out = self.run_bridge("extract", "paper2020")
        self.assertEqual(code, 0, out)
        self.assertIn("ok   paper2020:", out)
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertIn("@照合: 一致", self.read("bridge/excerpts/paper2020.md"))
        # 抽出テキストが NFD の名前でも読み、PDF との食い違いを診断できる
        txt = self.dir / "refs" / "_txt" / f"{nfc}.txt"
        txt.rename(txt.with_name(f"{nfd}.txt"))
        make_pdf(self.dir / "refs" / f"{nfd}.pdf", [("text", PAGE1)])
        code, out = self.run_bridge("grade")
        self.assertIn("PDF所持（抽出あり）: 1  paper2020", out)
        self.assertIn("抽出の後に PDF が替わった", out)
        code, out = self.run_bridge("extract", "paper2020", "--force")  # 同じファイルを作り直す（二つにしない）
        self.assertEqual(code, 0, out)
        self.assertEqual(len(list((self.dir / "refs" / "_txt").iterdir())), 1)

    def test_find_file_returns_the_plain_path_when_listing_fails(self):
        with mock.patch.object(Path, "iterdir", side_effect=PermissionError):
            self.assertEqual(find_file(self.dir, "none.txt"), self.dir / "none.txt")

    # ---- 言語は本文で決める（C67）

    def test_language_is_decided_by_the_body(self):
        english = f"{PAGE1}\n{PAGE3}\n"
        japanese = "本研究では音声の状態理解の容易性を調べた。利用者は短い時間で課題を終えることができた。\n" * 3
        garbled = "qzx vbnk wrtp lmnop ghjk sdfg zxcv " * 5
        bib = ""
        for key, title in (("enbody", "博士論文、東京外国語大学"), ("jabody", "A study written in English letters"),
                           ("broken", "化けた本文の論文"), ("mostly", "ほぼ化けた本文と英文の要旨の論文")):
            bib += f"山田太郎. (2020). {title}.\nkey: {key}\n（PDF: `{key}.pdf`）\n\n"
        self.write("bib.md", bib)
        mostly = "\ue000" * 5000 + "\n" + PAGE1  # 本文は私用領域の字で、英文は一部だけ
        for key, body in (("enbody", english), ("jabody", japanese), ("broken", garbled), ("mostly", mostly)):
            self.write(f"refs/_txt/{key}.txt", body)
        code, out = self.run_bridge("grade")
        self.assertEqual(code, 0, out)
        self.assertIn("PDF所持（抽出あり）: 2  enbody, jabody", out)
        self.assertIn("PDF所持（抽出が化けている）: 2  broken, mostly", out)

    def test_fullwidth_symbols_are_not_japanese(self):
        """全角の記号・英数字に化けた抽出は、和文とみなさない。仮名（半角を含む）と漢字は数える（C81）。"""
        from cite_bridge import bib
        self.assertEqual(bib.garbled("ＱＺＸ！＃％＆（）＝～｜" * 10), "抽出が化けている")
        self.assertIsNone(bib.garbled("ｱｲｳｴｵｶｷｸｹｺ" * 10))
        self.assertIsNone(bib.garbled("利用者は短い時間で課題を終えた。" * 5))

    def test_accented_common_words_count(self):
        """detect.common_words に足したアクセント付きの語（não・são）が、頻出語として効く（C79）。"""
        from cite_bridge import bib
        body = "não são palavras longas aqui " * 10
        self.assertEqual(bib.garbled(body), "抽出が化けている")
        with mock.patch.object(bib, "COMMON_EN", bib.COMMON_EN | {"não", "são"}):
            self.assertIsNone(bib.garbled(body))

    def test_nfd_accented_common_words_count(self):
        """NFD に分解されたアクセント付きの本文・設定の語も NFC に揃えて頻出語として数える（C79）。"""
        nfd_body = unicodedata.normalize("NFD", "não são palavras longas aqui ") * 10
        nfd_word = unicodedata.normalize("NFD", "não")
        self.write("bridge/bridge.toml", tb.CONFIG + f'\n[detect]\ncommon_words = ["{nfd_word}", "são"]\n')
        self.write("refs/_txt/paper2020.txt", nfd_body)
        code, out = self.run_bridge("grade")
        self.assertEqual(code, 0, out)
        self.assertIn("PDF所持（抽出あり）: 1  paper2020", out)

    def test_extract_accepts_english_pdf_with_japanese_bibliography(self):
        self.write("bib.md", BIB.replace("A study of things.", "博士論文、東京外国語大学."))
        code, out = self.run_bridge("extract", "paper2020")
        self.assertEqual(code, 0, out)
        self.assertIn("ok   paper2020:", out)


if __name__ == "__main__":
    unittest.main()
