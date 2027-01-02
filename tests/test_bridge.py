# -*- coding: utf-8 -*-
"""cite-bridge の試験。論文のデータに依らず、一時フォルダに小さな試験用の一式を作って動かす。

実行:  python -m pytest -q tests（道具のフォルダで）。使う側のリポジトリからは python -m unittest discover -s tools/cite-bridge/tests
"""
import json
import os
import site
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BRIDGE = Path(__file__).resolve().parent.parent / "bridge.py"

try:  # PDF を作る試験（pymupdf が要る）は、無い環境では飛ばす
    import pymupdf  # noqa: F401
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

PAPER = """A Study of Things
Abstract We study things and how people use them in many settings.
\f1 Introduction
Things matter. We build a tool for things.
2 Related Work
2.1 Prior Systems
Smith (2010) reported that users prefer grids over lists. Grids were faster.
3 Results
Participants completed the task in 12 seconds on average. No errors occurred during the study.
\f4 Discussion
Our results suggest that grids may help in noisy settings, although we did not test noise.
5 Conclusion
We presented a tool.
References
Smith, J. (2010). Grids and lists.
"""

JA_PAPER = """1. はじめに
音声は状態理解の容易性に関してはもともと不利なメデイアということになる．
しかしながら，状況は改善する可能性をもつ．
"""

CONFIG = """[bibliography]
path = "bib.md"
format = "keyline"
pdf_pattern = 'PDF: `?([^`]+?\\.pdf)'
web_pattern = 'https?://(?!doi\\.org)'
[sources]
pdf_dir = "refs"
text_dir = "refs/_txt"
web_dir = "refs/_web"
[bridge]
excerpts = "bridge/excerpts"
citations = "bridge/citations.md"
"""

BIB = """Doe, J. (2020). A study of things. *Journal of Things*, 1(1), 1–3.
key: doe2020
（PDF: `doe2020.pdf`）

山田太郎. (2002). 音声の研究. *音声誌*, 1(1), 1–1.
key: yamada2002
（PDF: `yamada2002.pdf`）

Acme. (2026). Acme docs. https://acme.example/docs
key: acme_docs
"""

EXCERPTS = """# doe2020

## e1
逐語: Participants completed the task in 12 seconds on average.
強さ: 観察
要約: 平均12秒で課題を終えた。
言っていないこと: 雑音の中では測っていない。
記入: test

## e2
逐語: Smith (2010) reported that users prefer grids over lists.
強さ: 観察
要約: Smith によれば、利用者は一覧より格子を好む。
言っていないこと: Doe らの観察ではない。
記入: test

## e3
逐語: grids may help in noisy settings
強さ: 示唆
要約: 雑音の中で格子が役立つかもしれない。
言っていないこと: 雑音で試してはいない。
記入: test
"""

MANUSCRIPT = """# 本文

## 2.1 先行研究

Doe らの実験では、参加者は "completed the task in 12 seconds on average" であった（Doe, 2020）〔c001〕。<!-- コメント。ここに。がある -->続く文。
"""

CITATIONS = """# 引用
対象: manuscript.md

## c001
種類: 主張
抜き書き: doe2020#e1
理由: 試験
原文との差: 一致
記入: test
承認: 未
"""


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        files = {
            "bridge/bridge.toml": CONFIG, "bib.md": BIB, "refs/_txt/doe2020.txt": PAPER,
            "refs/_txt/yamada2002.txt": JA_PAPER, "bridge/excerpts/doe2020.md": EXCERPTS,
            "manuscript.md": MANUSCRIPT, "bridge/citations.md": CITATIONS,
        }
        for name, text in files.items():
            p = self.dir / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")

    def tearDown(self):
        def writable(func, path, _exc):  # Windows では .git の中が読み取り専用で消せない
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(self.dir, onerror=writable)

    @staticmethod
    def clean_env():
        """git の hook から呼ばれると、GIT_DIR などが環境に入っている。試験の git が呼び出し元のリポジトリを触らないよう、外す。"""
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["PYTHONIOENCODING"] = "utf-8"
        # check はホームの Downloads を見る（C71）。実際のフォルダを読まないよう、ホームを無いフォルダにする
        env["PYTHONUSERBASE"] = site.getuserbase()  # 利用者ごとに入れたパッケージは、ホームを替えても使う
        env["HOME"] = env["USERPROFILE"] = str(Path(tempfile.gettempdir()) / "cite-bridge-test-no-home")
        return env

    def run_bridge(self, *args):
        r = subprocess.run([sys.executable, "-X", "utf8", str(BRIDGE), *args], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        return r.returncode, r.stdout + r.stderr

    def read(self, name):
        return (self.dir / name).read_text(encoding="utf-8")

    def write(self, name, text):
        (self.dir / name).write_text(text, encoding="utf-8", newline="\n")

    # ---- 抜き書き

    def test_derive_location_and_kind(self):
        self.assertEqual(self.run_bridge("derive")[0], 0)
        ex = self.read("bridge/excerpts/doe2020.md")
        self.assertIn("@照合: 一致", ex)
        self.assertIn("p.2（PDF 2頁目） / §3 Results", ex)          # 頁範囲 1–3 と PDF の3頁が合うので印刷の頁も出る
        self.assertIn("@節の種類: 結果", ex)
        self.assertIn("@節の種類: 関連研究", ex)                      # e2 は §2.1（親が Related Work）
        self.assertIn("@後: No errors occurred during the study.", ex)
        self.assertIn("@含む文: Our results suggest that grids", ex)  # e3 は文の途中で切れている
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("関連研究の節にある文", out)

    def test_stale_derived_and_missing_verbatim(self):
        self.run_bridge("derive")
        ex = self.read("bridge/excerpts/doe2020.md").replace("12 seconds on average", "10 seconds on average")
        self.write("bridge/excerpts/doe2020.md", ex)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("導く欄が古い", out)
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("近似一致", self.read("bridge/excerpts/doe2020.md"))

    def test_wrong_excerpt_separator_is_explained(self):
        self.run_bridge("derive")
        for value, hint in (("doe2020#e1、doe2020#e2", True), ("doe2020#e1，doe2020#e2", True),
                            ("doe2020#e1、doe2020#e9", False), ("doe2020#e9", False)):
            self.write("bridge/citations.md", CITATIONS.replace("抜き書き: doe2020#e1", f"抜き書き: {value}"))
            code, out = self.run_bridge("check")
            self.assertEqual(code, 1, out)
            lines = [ln for ln in out.splitlines() if "抜き書き '" in ln and "が無い" in ln]
            self.assertEqual(len(lines), 1, out)  # ERROR の数は増やさない
            self.assertIn(f"抜き書き '{value}' が無い", lines[0])
            self.assertEqual("区切りは「, 」" in lines[0], hint, out)

    def test_unreferenced_excerpts_are_info(self):
        self.run_bridge("derive")
        head = "どの引用からも参照されない抜き書き: "

        def line():
            code, out = self.run_bridge("check")
            self.assertEqual(code, 0, out)
            found = [ln for ln in out.splitlines() if head in ln]
            self.assertTrue(all(ln.startswith("INFO ") for ln in found), out)
            return found[0].split(head)[1] if found else ""

        self.assertEqual(line(), "2 件（doe2020#e2, doe2020#e3）")
        # 引用の欄が指す抜き書きと、そこから抜き書きの欄が指す抜き書きは、参照されている
        self.write("bridge/citations.md", CITATIONS.replace("理由: 試験", "理由: e2 も見た"))
        self.assertEqual(line(), "1 件（doe2020#e3）")
        self.run_bridge("derive")
        self.write("bridge/excerpts/doe2020.md",
                   self.read("bridge/excerpts/doe2020.md").replace("Doe らの観察ではない。", "Doe らの観察ではない（e3）。"))
        self.run_bridge("derive")
        self.assertEqual(line(), "")

    def test_citation_with_only_a_mark_is_note(self):
        self.run_bridge("derive")
        note = "c001: 本文が印だけの引用"
        self.assertNotIn(note, self.run_bridge("check")[1])  # 印が文の中にある
        self.write("manuscript.md", "参加者は課題を終えた（Doe, 2020）。〔c001〕\n")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn(note, out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.write("manuscript.md", "参加者は課題を終えた（Doe, 2020）〔c001〕。\n")
        self.assertNotIn(note, self.run_bridge("check")[1])

    def test_citation_with_only_a_number_or_parenthesis_is_note(self):
        """本文が番号や括弧だけの引用は NOTE。括弧の外に文字があれば出ない（C94）。"""
        self.run_bridge("derive")
        note = "c001: 本文が番号や括弧だけの引用"
        head = "参加者は課題を終えた。"
        for body in ("1", "（Doe, 2020）", "(Doe (ed.), 2020) 12"):
            self.write("manuscript.md", f"{head}{body}〔c001〕。\n")
            code, out = self.run_bridge("check")
            self.assertEqual(code, 0, out)
            self.assertIn(note, out, body)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.assertIn("mark_only_sentence", self.run_bridge("review", "--json")[1])
        self.write("bridge/citations.md", "# 引用\n対象: manuscript.md\n\n## c001\n種類: 指示\n文献: doe2020\n")
        self.assertIn(note, self.run_bridge("check")[1])
        self.write("manuscript.md", f"{head}詳しくは別稿（Doe, 2020）〔c001〕。\n")
        self.assertNotIn(note, self.run_bridge("check")[1])
        # 印を含む括弧は中を残す（C96）
        for body, noted in (("（詳細は Doe, 2020 を参照〔c001〕）", False), ("(Note the limit (Doe, 2020)〔c001〕)", False),
                            ("（Doe, 2020〔c001〕）", False), ("（〔c001〕）", True), ("（（Doe, 2020）〔c001〕）", True)):
            self.write("manuscript.md", f"{head}{body}。\n")
            (self.assertIn if noted else self.assertNotIn)(note, self.run_bridge("check")[1], body)

    def test_outside_sentence_in_verbatim_is_note(self):
        """本文の外の文が根拠の逐語にあると NOTE。囲むか印を付けると消え、指紋と ERROR は変わらない（C93）。"""
        self.run_bridge("derive")
        note = "c001: 本文の外の文"
        head, tail = "参加者は課題を終えた", "（Doe, 2020）〔c001〕。\n"
        verbatim = next(ln for ln in EXCERPTS.splitlines() if ln.startswith("逐語:")).split(":", 1)[1].strip()
        words = verbatim.rstrip(".。")

        def check(manuscript, *args):
            self.write("manuscript.md", manuscript)
            return self.run_bridge("check", *args)

        self.assertNotIn(note, check(head + tail)[1])
        for text in (f"{words}。{head}{tail}", f"{head}{tail.rstrip()}{words}。\n"):  # 本文の前と後
            code, out = check(text)
            self.assertEqual(code, 0, out)
            self.assertIn(note, out)
            self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        out = self.run_bridge("review", "--json")[1]
        self.assertIn("outside_sentence_in_verbatim", out)
        self.assertNotIn(note, check(f"逐語に無い文。{head}{tail}")[1])
        self.assertNotIn(note, check(f"{words}〔c009〕。{head}{tail}")[1])  # 外の文が自分の印を持つ
        self.assertNotIn(note, check(f"「{words}。{head}」{tail}")[1])  # 一文に囲む
        self.assertNotIn(note, check(f"{words}。\n{head}{tail}")[1])  # 隣の段落は見ない
        for fragment in ("12", "（12）", "a"):  # 文字の無い切れ端と一字の切れ端は数えない（C96）
            self.assertNotIn(note, check(f"{fragment}。{head}{tail}")[1], fragment)
        self.assertIn(note, check(f"on。{head}{tail}")[1])  # 二字からは数える

    def test_unapplied_decisions_file_is_note(self):
        home = self.dir / "home"
        env = {**self.clean_env(), "HOME": str(home), "USERPROFILE": str(home)}

        def check(*args):
            r = subprocess.run([sys.executable, "-X", "utf8", str(BRIDGE), "check", *args], cwd=self.dir,
                               capture_output=True, text=True, encoding="utf-8", env=env)
            return r.returncode, r.stdout + r.stderr

        def decisions(name, saved, manuscript="manuscript.md"):
            (home / "Downloads" / name).write_text(json.dumps(
                {"format": "cite-bridge-decisions/1", "manuscript": manuscript, "by": "test", "saved": saved,
                 "decisions": []}), encoding="utf-8")

        note = "適用していない判断ファイルがある"
        self.run_bridge("derive")
        self.assertNotIn(note, check()[1])  # ダウンロードのフォルダが無い
        (home / "Downloads").mkdir(parents=True)
        for name, text in (("decisions_broken.json", "{"), ("decisions_list.json", "[1]")):
            (home / "Downloads" / name).write_text(text, encoding="utf-8")
        decisions("decisions_other.json", "2026-01-02T00:00:00", manuscript="other.md")
        code, out = check()
        self.assertEqual(code, 0, out)
        self.assertNotIn(note, out)
        decisions("decisions_a (1).json", "2026-01-02T00:00:00")
        code, out = check()
        self.assertEqual(code, 0, out)
        self.assertIn(f"{note}（ダウンロードのフォルダの decisions_a (1).json、保存 2026-01-02T00:00:00）", out)
        self.assertEqual(check("--strict")[0], 1)
        code, out = self.run_bridge("apply", "--latest", "--from", str(home / "Downloads"))
        self.assertEqual(code, 0, out)
        self.assertNotIn(note, check()[1])  # 適用した後
        decisions("decisions_old.json", "2026-01-01T00:00:00")  # 適用したものより前の保存
        self.assertNotIn(note, check()[1])
        decisions("decisions_new.json", "2026-01-03T00:00:00")
        self.assertIn("decisions_new.json", check()[1])

    def test_unapplied_decisions_ignores_missing_home(self):
        from unittest import mock
        if str(BRIDGE.parent) not in sys.path:
            sys.path.insert(0, str(BRIDGE.parent))
        from cite_bridge import apply as cb_apply
        with mock.patch.object(Path, "home", side_effect=RuntimeError("no home")):
            self.assertIsNone(cb_apply.unapplied_decisions("manuscript.md"))

    def test_japanese_small_kana_and_spacing(self):
        self.write("bridge/excerpts/yamada2002.md", "# yamada2002\n\n## e1\n逐語: 音声は状態理解の容易性に関してはもともと不利なメディアということになる．\n"
                   "強さ: 主張\n要約: 音声は状態の理解に不利である。\n言っていないこと: なし。\n記入: test\n")
        self.run_bridge("derive")
        self.assertIn("@照合: 正規化で一致", self.read("bridge/excerpts/yamada2002.md"))

    # ---- 引用

    def test_citation_cycle(self):
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("未承認", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "tester")[0], 0)
        self.assertIn("承認済 1", self.run_bridge("check")[1])
        # コメントだけを直しても要再確認にならない
        self.write("manuscript.md", self.read("manuscript.md").replace("ここに。がある", "直した"))
        self.assertIn("承認済 1", self.run_bridge("check")[1])
        # 本文を直すと要再確認へ戻る
        self.write("manuscript.md", self.read("manuscript.md").replace("Doe らの実験では", "Doe らの研究では"))
        self.assertIn("要再確認 1", self.run_bridge("check")[1])

    def test_quote_must_be_in_excerpt_unless_declared(self):
        self.run_bridge("derive")
        self.write("manuscript.md", self.read("manuscript.md").replace("completed the task in 12 seconds on average",
                                                                        "finished the task in 12 seconds on average"))
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("抜き書きの逐語に無い", out)
        self.write("bridge/citations.md", self.read("bridge/citations.md").replace(
            "原文との差: 一致", "原文との差: 言い換え\n引用でない句: finished the task in 12 seconds on average（試験）"))
        self.assertEqual(self.run_bridge("check")[0], 0)

    def test_orphan_and_missing_blocks(self):
        self.run_bridge("derive")
        self.write("manuscript.md", self.read("manuscript.md") + "\n別の文（Doe, 2020）〔c002〕。\n")
        self.write("bridge/citations.md", self.read("bridge/citations.md") + "\n## c003\n種類: 指示\n文献: doe2020\n")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("〔c002〕に対応するブロックが無い", out)
        self.assertIn("孤児のブロック", out)

    def test_pointer_needs_only_a_bibliography_key(self):
        """指示の引用で要るのは 文献 の key（書誌にあるもの）だけ。理由・記入・承認が無くても確認待ちにしない（SPEC §3.1）。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        self.write("manuscript.md", self.read("manuscript.md") + "\nDoe らの研究がある（Doe, 2020）〔c002〕。\n")
        self.write("bridge/citations.md", self.read("bridge/citations.md") + "\n## c002\n種類: 指示\n文献: doe2020\n")
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 0, out)
        self.assertNotIn("c002", out)  # ERROR も NOTE も出ない
        self.assertIn("引用: 主張 承認済 1 / 要再確認 0 / 未承認 0、指示 1", out)
        self.assertEqual(self.run_bridge("checkpoint", "--by", "alice", "--label", "test")[0], 0)
        # 書誌に無い key は、今の扱いのまま ERROR
        self.write("bridge/citations.md", self.read("bridge/citations.md").replace("文献: doe2020", "文献: nokey"))
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1, out)
        self.assertIn("c002: 指示の引用は 文献 に書誌の key を書く", out)

    def test_english_field_names(self):
        en = EXCERPTS.replace("逐語", "verbatim").replace("強さ: 観察", "strength: observation") \
            .replace("強さ: 示唆", "strength: suggestion").replace("要約", "summary") \
            .replace("言っていないこと", "not_said").replace("記入", "written_by")
        self.write("bridge/excerpts/doe2020.md", en)
        self.write("bridge/bridge.toml", CONFIG + '[output]\nlanguage = "en"\n')
        self.run_bridge("derive")
        self.assertIn("@match: 一致", self.read("bridge/excerpts/doe2020.md"))
        self.assertEqual(self.run_bridge("check")[0], 0)

    # ---- 書誌のアダプタ・格・その他

    def test_grade_and_adapters(self):
        out = self.run_bridge("grade")[1]
        self.assertIn("PDF所持（抽出あり）: 2", out)
        self.assertIn("Web 資料（写しなし）: 1", out)
        self.write("bib.bib", "@article{doe2020, author = {Doe, Jane}, title = {A Study}, year = 2020,"
                              " file = {:doe2020.pdf:PDF}}\n@misc{acme_docs, title = {Acme}, url = {https://acme.example/docs}}\n")
        self.write("bridge/bridge.toml", CONFIG.replace('path = "bib.md"\nformat = "keyline"', 'path = "bib.bib"\nformat = "bibtex"'))
        out = self.run_bridge("grade")[1]
        self.assertIn("PDF所持（抽出あり）: 1", out)
        self.assertIn("Web 資料（写しなし）: 1", out)
        self.write("bib.json", '[{"id": "doe2020", "title": "A Study", "file": "doe2020.pdf"}]')
        self.write("bridge/bridge.toml", CONFIG.replace('path = "bib.md"\nformat = "keyline"', 'path = "bib.json"\nformat = "csl-json"'))
        self.assertIn("PDF所持（抽出あり）: 1", self.run_bridge("grade")[1])

    def _duplicate_case(self, bib_name, fmt, clean, dup):
        """書誌を重複のないものから重複のあるものに替える。ERROR は増えず、重複の NOTE の行を返す（check の出力）。"""
        if fmt != "keyline":
            self.write("bridge/bridge.toml", CONFIG.replace('path = "bib.md"\nformat = "keyline"', f'path = "{bib_name}"\nformat = "{fmt}"'))
        self.write(bib_name, clean)
        before = [ln for ln in self.run_bridge("check")[1].splitlines() if ln.startswith("ERROR")]
        self.write(bib_name, dup)
        out = self.run_bridge("check")[1]
        self.assertEqual([ln for ln in out.splitlines() if ln.startswith("ERROR")], before)
        return [ln for ln in out.splitlines() if "書誌の key の重複" in ln]

    def test_duplicate_key_is_a_note_keyline(self):
        clean = ("Doe, J. (2020). A study of things. *Journal of Things*, 1(1), 1–3.\nkey: doe2020\n（PDF: `doe2020.pdf`）\n"
                 "Yamada, T. (2002). 言語の研究. 1–2.\nkey: yamada2002\n（注）\n")
        dup = clean + ("Doe, J. (2021). Another study. *Journal*.\nkey: doe2020\n（注）\n"
                       "Doe, J. (2022). Third. *Journal*.\nkey: doe2020\n（注）\n")
        notes = self._duplicate_case("bib.md", "keyline", clean, dup)
        self.assertEqual(len(notes), 2)  # 二つ目と三つ目の両方が出る（先は一つ目の行）
        self.assertIn("bib.md:8 doe2020: 書誌の key の重複（先は 2 行）", notes[0])
        self.assertIn("bib.md:11 doe2020: 書誌の key の重複（先は 2 行）", notes[1])

    def test_duplicate_key_is_a_note_bibtex(self):
        clean = "@article{doe2020, author = {Doe, Jane}, title = {A Study}, year = 2020, file = {:doe2020.pdf:PDF}}\n@misc{acme_docs, title = {Acme}}\n"
        dup = clean + "@article{doe2020, author = {Doe, Jane}, title = {Another}, year = 2021}\n"
        notes = self._duplicate_case("bib.bib", "bibtex", clean, dup)
        self.assertEqual(len(notes), 1)
        self.assertIn("bib.bib:3 doe2020: 書誌の key の重複（先は 1 行）", notes[0])

    def test_duplicate_key_is_a_note_csl_json(self):
        clean = '[{"id": "doe2020", "title": "A Study", "file": "doe2020.pdf"}, {"id": "acme_docs", "title": "Acme"}]'
        dup = '[{"id": "doe2020", "title": "A Study", "file": "doe2020.pdf"}, {"id": "acme_docs", "title": "Acme"}, {"id": "doe2020", "title": "Another"}]'
        notes = self._duplicate_case("bib.json", "csl-json", clean, dup)
        self.assertEqual(len(notes), 1)  # 行が無いので何件目で示す
        self.assertIn("bib.json:3 件目 doe2020: 書誌の key の重複（先は 1 件目）", notes[0])

    def test_unreadable_ledger_lines_are_skipped_and_noted(self):
        """判定の台帳に読めない行（UTF-8 でない、JSON でない、item と type の無い）があっても、check・checkpoint・classify --list は最後まで走り、その行を飛ばす。飛ばした行は check が INFO で出す。"""
        lines = [
            b'{"item": "cite:c001", "type": "cite.diff", "version": 1, "label": "x"}',
            b'{broken',
            b'{"item": "cite:c002", "type": "cite.diff", "version": 1, "label": "y"}',
            b'\xff\xfe not utf-8',
            b'{"item": 1, "type": "x"}',
            b"[" * 100000,  # json.loads が RecursionError を投げる行（ValueError ではない）
        ]
        (self.dir / "bridge").mkdir(exist_ok=True)
        (self.dir / "bridge/judgments.jsonl").write_bytes(b"\n".join(lines) + b"\n")
        self.assertEqual(self.run_bridge("derive")[0], 0)  # 導く欄を揃えて、台帳以外の ERROR を無くす
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("bridge/judgments.jsonl: 判定の台帳の読めない行を 4 行飛ばした（2、4、5、6）", out)
        self.run_bridge("approve", "c001", "--by", "tester")  # 未承認が残ると checkpoint は止まるので、承認して最後まで通す
        code, out = self.run_bridge("checkpoint", "--label", "test")
        self.assertEqual(code, 0, out)
        code, out = self.run_bridge("classify", "--list")
        self.assertEqual(code, 0, out)

    def test_keyline_key_on_first_line_reads_no_entry(self):
        """key: の行がファイルの先頭にあると、直前の行が無い。最後の行を書誌の行として読まない（entry は空、accessed は None）。注記の PDF は読む。"""
        self.write("bib.md", "key: doe2020\n（PDF: `doe2020.pdf`）\n参照 2020-01-02 https://example.org/last-line\n")
        code = ("import re, sys, json; sys.path.insert(0, sys.argv[1]);"
                "from cite_bridge import config as cfg; cfg.PDF_RE = re.compile(r'PDF: `?([^`]+?\\.pdf)');"
                "from cite_bridge.bib import bib_keyline;"
                "print(json.dumps(bib_keyline(open(sys.argv[2], encoding='utf-8').read())))")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code, str(BRIDGE.parent), str(self.dir / "bib.md")],
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)["doe2020"]
        self.assertEqual(got["entry"], "")
        self.assertIsNone(got["accessed"])
        self.assertEqual(got["pdfs"], ["doe2020.pdf"])

    def test_strip(self):
        self.assertEqual(self.run_bridge("strip", "manuscript.md", "out.md")[0], 0)
        self.assertNotIn("〔c001〕", self.read("out.md"))
        self.assertIn("〔c001〕", self.read("manuscript.md"))

    @unittest.skipUnless(HAS_PYMUPDF, "pymupdf が無い")
    def test_snapshot_pdf_url(self):
        # URL が PDF を指すとき、頁を保って抽出する（file:// で試す。ネットワークは使わない）
        import pymupdf
        doc = pymupdf.open()
        for text in ("First page about acme.", "Second page: the acme docs say hello."):
            doc.new_page().insert_text((72, 72), text)
        pdf = self.dir / "acme.pdf"
        doc.save(pdf)
        code, out = self.run_bridge("snapshot", "acme_docs", pdf.as_uri())
        self.assertEqual(code, 0, out)
        self.assertIn("type: pdf", self.read("refs/_web/acme_docs.txt"))
        self.write("bridge/excerpts/acme_docs.md", "# acme_docs\n\n## e1\n逐語: the acme docs say hello.\n強さ: 観察\n"
                   "要約: 挨拶する。\n言っていないこと: なし。\n記入: test\n")
        self.run_bridge("derive")
        self.assertIn("PDF 2頁目", self.read("bridge/excerpts/acme_docs.md"))

    def test_latex_cite_with_id_comment(self):
        # LaTeX: \cite{key}%c001 の形。段落は折り返し、文の終わりは英語のピリオド
        cfg = CONFIG + ("[manuscript]\n"
                        "mark_pattern = '\\\\cite\\{(?P<key>[^}]+)\\}(?P<strip>%(?P<id>c\\d+))'\n"
                        "quote_patterns = [\"``(.{20,}?)''\"]\n"
                        "sentence_end = '[.!?](?=\\s)'\n"
                        "paragraph = \"blank\"\n")
        self.write("bridge/bridge.toml", cfg)
        tex = ("\\section{Related}\n"
               "Prior work exists. Participants ``completed the task in 12 seconds on average''\n"
               "according to Doe \\cite{doe2020}%c001\n"
               "and this was fast. Another sentence.\n")
        self.write("manuscript.tex", tex)
        self.write("bridge/citations.md", CITATIONS.replace("manuscript.md", "manuscript.tex"))
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.run_bridge("approve", "c001", "--by", "tester")
        self.assertIn("@承認時の本文: Participants ``completed", self.read("bridge/citations.md"))
        # 二行にまたがる文も、記録は一行で書く（続きの行がブロックの地の文にならない。C35）
        lines = self.read("bridge/citations.md").splitlines()
        rec = next(ln for ln in lines if ln.startswith("@承認時の本文:"))
        self.assertIn("average'' according to Doe", rec)
        self.assertFalse([ln for ln in lines if ln.startswith(("according to", "and this was fast"))])
        self.assertEqual(self.run_bridge("check")[0], 0)
        # strip は印の ID だけを外し、\cite{key} は残す
        self.run_bridge("strip", "manuscript.tex", "out.tex")
        self.assertIn("\\cite{doe2020}\n", self.read("out.tex"))
        # 印の key と根拠の文献が違えば崩れ
        self.write("manuscript.tex", tex.replace("\\cite{doe2020}", "\\cite{yamada2002}"))
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("抜き書きの文献が合わない", out)

    DUP_BLOCK = "\n## c001\n種類: 主張\n抜き書き: doe2020#e1\n理由: 二つ目\n原文との差: 一致\n記入: test\n承認: 未\n"

    def _dup_citations(self):
        """c001 のブロックを二つにした引用のファイル。(二つ目の行, 一つ目の行) を返す。"""
        self.run_bridge("derive")
        self.write("bridge/citations.md", self.read("bridge/citations.md") + self.DUP_BLOCK)
        lines = self.read("bridge/citations.md").splitlines()
        first = lines.index("## c001") + 1
        second = max(i for i, ln in enumerate(lines) if ln == "## c001") + 1
        return second, first

    def test_duplicate_citation_block_is_a_note_and_writers_refuse(self):
        """引用のブロックの ID が二つあると、check は二つ目を NOTE にする。承認と指摘の書き込みは両方に触れず断る。"""
        import json
        second, first = self._dup_citations()
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)  # NOTE だけ（ERROR は増やさない）
        self.assertIn(f"NOTE  bridge/citations.md:{second} c001: 引用のブロックの ID の重複（先は {first} 行）", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        before = self.read("bridge/citations.md")
        code, out = self.run_bridge("approve", "c001", "--by", "tester")
        self.assertEqual(code, 1, out)
        self.assertIn("c001: bridge/citations.md に c001 のブロックがちょうど一つ無い（2 個）", out)
        self.assertEqual(self.read("bridge/citations.md"), before)
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [{"id": "c001", "action": "", "remark": "試験の指摘", "fingerprint": "a", "evidence": "b"}],
             "candidates": [], "confirms": [], "source_checks": []}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)
        self.assertIn("SKIP c001: bridge/citations.md に c001 のブロックがちょうど一つ無い（2 個）", out)
        self.assertEqual(self.read("bridge/citations.md"), before)  # 指摘も両方のブロックに入らない

    def _check_result(self):
        """run_check の集計（citations・approvers）を返す。承認者の数は check の出力に出ないので、設定を読んだ後で直接取る。"""
        import json
        snippet = ("import json, sys\n"
                   f"sys.path.insert(0, {str(BRIDGE.parent)!r})\n"
                   "from cite_bridge import config as cfg\n"
                   "cfg.load_config(cfg.CONFIG_USED)\n"
                   "from cite_bridge.check import run_check\n"
                   "r = run_check()\n"
                   "print(json.dumps({'citations': r['citations'], 'approvers': r['approvers']}, ensure_ascii=False))\n")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", snippet], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_duplicate_block_is_left_out_of_the_counts(self):
        """二つ目からのブロックは、集計（INFO の「引用: 主張 …」）と承認者の数に入らず、ID ごとに一度だけ数える。その欄の ERROR と ID の NOTE は出る。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        self.assertIn("引用: 主張 承認済 1 / 要再確認 0 / 未承認 0、指示 0", self.run_bridge("check")[1])
        before = self._check_result()
        self.assertEqual(before["citations"]["承認済"], 1)
        self.assertEqual(before["approvers"], {"alice": 1})
        # 承認済のブロックを写して二つ目にし、その理由の欄を空にする（二つ目の欄の ERROR が出ることを確かめる）
        lines = self.read("bridge/citations.md").splitlines()
        start = lines.index("## c001")
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        copy = [ln for ln in lines[start:end] if not ln.startswith("理由:")]
        self.write("bridge/citations.md", "\n".join(lines) + "\n\n" + "\n".join(copy) + "\n")
        new = self.read("bridge/citations.md").splitlines()
        second = max(i for i, ln in enumerate(new) if ln == "## c001") + 1
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1, out)  # ERROR は理由の欄の一つだけ
        self.assertIn(f"ERROR bridge/citations.md:{second} c001: 欄 '理由' が空", out)
        self.assertIn(f"NOTE  bridge/citations.md:{second} c001: 引用のブロックの ID の重複", out)
        self.assertIn("引用: 主張 承認済 1 / 要再確認 0 / 未承認 0、指示 0", out)
        after = self._check_result()
        self.assertEqual(after["citations"], before["citations"])
        self.assertEqual(after["approvers"], {"alice": 1})

    def test_model_approval_is_kept_but_pending(self):
        """承認者の一覧で model の者の承認は記録に残るが、承認済に数えず確認待ちにする（SPEC §3.2）。人が承認すると通る。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model")[0], 0)  # 書き手（test）と違うので書ける
        self.assertIn("承認: reviewer-model", self.read("bridge/citations.md"))
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("NOTE  bridge/citations.md:4 c001: 承認を数えない（model 'reviewer-model' の承認は記録に残るが、"
                      "承認済には人（human）の承認が要る）", out)
        self.assertIn("引用: 主張 承認済 0 / 要再確認 0 / 未承認 1、指示 0", out)
        self.assertEqual(self._check_result()["approvers"], {})
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.assertEqual(self.run_bridge("checkpoint", "--by", "alice")[0], 1)
        self.assertFalse((self.dir / "bridge/checkpoints").exists())
        # 人が承認すると承認済
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 0, out)
        self.assertIn("引用: 主張 承認済 1 / 要再確認 0 / 未承認 0、指示 0", out)
        self.assertEqual(self._check_result()["approvers"], {"alice": 1})

    def test_model_approval_is_pending_in_review(self):
        """model だけが承認した引用は、review の md・JSON・承認の HTML でも、既定の確認待ちに未承認として出る（C34）。"""
        import json
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--by", "alice")[0], 0)  # 要約の確認で確認待ちに残らないようにする
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model")[0], 0)
        reason = "承認を数えない（model 'reviewer-model' の承認は記録に残るが、承認済には人（human）の承認が要る）"
        cits = json.loads(self.run_bridge("review", "--json")[1])["citations"]
        self.assertEqual([(c["id"], c["state"], c["state_detail"]) for c in cits], [("c001", "未承認", reason)])
        self.assertIn(f"## c001　未承認（{reason}）", self.run_bridge("review")[1])
        self.assertEqual(self.run_bridge("review", "--html", "-o", "r.html")[0], 0)
        html = self.read("r.html")
        self.assertIn('id="c001" data-id="c001" data-done="0"', html)
        self.assertIn("未承認（承認を数えない（model &#x27;reviewer-model&#x27;", html)
        # 人が承認すると、既定の確認待ちから外れる
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        self.assertEqual(json.loads(self.run_bridge("review", "--json")[1])["citations"], [])
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        self.assertEqual((c["state"], c["state_detail"]), ("承認済", "alice"))

    def test_model_approval_record_is_shown(self):
        """model の承認の理由と、承認したときの本文と根拠が今と合うかが、review の JSON・md・承認の HTML に出る（C33）。"""
        import json
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model", "--note", "逐語が本文の数を支える")[0], 0)
        why = "model 'reviewer-model' の承認は記録に残るが、承認済には人（human）の承認が要る"
        m = json.loads(self.run_bridge("review", "--json")[1])["citations"][0]["model_approval"]
        self.assertEqual((m["by"], m["note"], m["why"], m["text"], m["evidence"], m["approved_text"]),
                         ("reviewer-model", "逐語が本文の数を支える", why, "合う", "合う", ""))
        md = self.run_bridge("review")[1]
        self.assertIn("### model の承認（承認済には数えない。人の承認の材料）", md)
        self.assertIn("- 承認の理由: 逐語が本文の数を支える\n- 承認したときの本文: 今と合う\n- 承認したときの根拠: 今と合う", md)
        self.assertEqual(md.count("承認の理由: 逐語が本文の数を支える"), 1)  # 引用の欄の並びには重ねない
        self.assertEqual(self.run_bridge("review", "--html", "-o", "r.html")[0], 0)
        html = self.read("r.html")
        self.assertIn('<div class="ai mappr">', html)
        self.assertIn("<dt>承認の理由</dt><dd>逐語が本文の数を支える</dd>", html)
        self.assertEqual(html.count("逐語が本文の数を支える"), 1)
        # 本文を直すと要再確認になり、承認したときの本文が今の文と並んで出る
        old = "Doe らの実験では、参加者は \"completed the task in 12 seconds on average\" であった（Doe, 2020）〔c001〕。"
        self.write("manuscript.md", self.read("manuscript.md").replace("Doe らの実験では", "Doe らの実験で"))
        c = json.loads(self.run_bridge("review", "--json")[1])["citations"][0]
        self.assertEqual((c["state"], c["model_approval"]["text"], c["model_approval"]["evidence"]), ("要再確認", "変わった", "合う"))
        self.assertEqual(c["model_approval"]["approved_text"], old)
        md = self.run_bridge("review")[1]
        self.assertIn(f"- 承認したときの本文: 今と違う\n- 承認したときの根拠: 今と合う\n\n承認したときの本文:\n\n> {old}", md)
        self.assertEqual(self.run_bridge("review", "--html", "-o", "r.html")[0], 0)
        self.assertIn("<dd>今と違う</dd>", self.read("r.html"))
        # 人が承認すると、model の承認の記録は消え（承認は書き換わる）、欄は空になる
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        self.assertIsNone(c["model_approval"])
        self.assertNotIn("model の承認", self.run_bridge("review", "--all")[1])

    def test_model_approval_does_not_replace_counted_human_approval(self):
        """今数えている人の承認がある引用には、model の者の承認を書かずに断る。要再確認になれば書ける（C35）。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        before = self.read("bridge/citations.md")
        code, out = self.run_bridge("approve", "c001", "--by", "reviewer-model", "--note", "支える")
        self.assertNotEqual(code, 0)
        self.assertIn("'alice' の承認が今と合うので、model 'reviewer-model' の承認で書き換えない", out)
        self.assertEqual(self.read("bridge/citations.md"), before)
        self.assertIn("承認済 1 / 要再確認 0 / 未承認 0", self.run_bridge("check")[1])
        # 本文が変わって要再確認になった引用には、model の承認を書ける（人の承認の材料になる）
        self.write("manuscript.md", self.read("manuscript.md").replace("Doe らの実験では", "Doe らの実験で"))
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model", "--note", "支える")[0], 0)
        self.assertIn("承認: reviewer-model", self.read("bridge/citations.md"))

    def test_approver_kind_ignores_case(self):
        """承認者の一覧の種類は、名前の大文字と小文字の違いを無視して引く（C20、C35）。手で書いた別の綴りの model の承認も数えない。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nReviewer-Model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "Reviewer-Model")[0], 0)
        self.write("bridge/citations.md", self.read("bridge/citations.md").replace("承認: Reviewer-Model", "承認: reviewer-model"))
        out = self.run_bridge("check")[1]
        self.assertIn("承認済 0 / 要再確認 0 / 未承認 1", out)
        self.assertIn("承認を数えない（model 'reviewer-model' の承認は記録に残るが", out)

    def test_model_approval_without_fingerprint_says_no_record(self):
        """承認時の指紋が無い model の承認は、本文を「記録が無い」と見せる（何と比べたかが分からない。C35）。"""
        import json
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model")[0], 0)
        cit = "\n".join(ln for ln in self.read("bridge/citations.md").splitlines() if not ln.startswith("@承認時の指紋"))
        self.write("bridge/citations.md", cit + "\n")
        m = json.loads(self.run_bridge("review", "--json")[1])["citations"][0]["model_approval"]
        self.assertEqual((m["text"], m["approved_text"]), ("記録が無い", ""))
        self.assertIn("- 承認したときの本文: 記録が無い（承認時の指紋が無い）", self.run_bridge("review")[1])

    def test_confirm_refuses_duplicate_excerpt_id(self):
        """抜き書きの ID が二つあると、要約の確認と原本での確認は書かずに断る。二つ目の記録を消さない（C15 と同じ、C35）。"""
        self.run_bridge("derive")
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md")
                   + "\n## e2\n逐語: Grids were faster.\n強さ: 観察\n要約: 格子が速い。\n言っていないこと: なし。\n記入: test\n"
                   + "要約の確認: keep 2026-10-01\n")
        before = self.read("bridge/excerpts/doe2020.md")
        for args in (("confirm", "doe2020#e2", "--by", "tester"), ("confirm", "doe2020#e2", "--source", "--by", "tester")):
            code, out = self.run_bridge(*args)
            self.assertNotEqual(code, 0, args)
            self.assertIn("doe2020#e2: bridge/excerpts/doe2020.md に e2 のブロックがちょうど一つ無い（2 個）", out)
            self.assertEqual(self.read("bridge/excerpts/doe2020.md"), before)
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--by", "tester")[0], 0)  # 一つだけの ID は書ける

    def test_check_has_no_empty_summary_line(self):
        """抜き書きが無いとき、check は後ろの空いた「抜き書きの要約の確認」の行を出さない。"""
        self.write("bridge/excerpts/doe2020.md", "# doe2020\n")
        self.write("bridge/citations.md", "# 引用\n対象: manuscript.md\n")
        code, out = self.run_bridge("check")
        self.assertNotIn("抜き書きの要約の確認", out)

    def test_approval_without_approver_list_is_unchanged(self):
        """承認者の一覧が無いときは種類が分からないので、名前に依らず今のまま承認済に数える。"""
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "reviewer-model")[0], 0)
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 0, out)
        self.assertIn("引用: 主張 承認済 1 / 要再確認 0 / 未承認 0、指示 0", out)
        self.assertNotIn("承認を数えない", out)

    def test_apply_skips_duplicate_block_and_writes_the_rest(self):
        """重複したブロックの件は SKIP にし、同じ判断ファイルの別の ID（一つだけのブロック）は書く。applied.json には記録する。"""
        import json
        self._dup_citations()
        self.write("manuscript.md", self.read("manuscript.md") + "\n別の文〔c002〕。\n")
        self.write("bridge/citations.md", self.read("bridge/citations.md")
                   + "\n## c002\n種類: 主張\n抜き書き: doe2020#e1\n理由: 試験\n原文との差: 一致\n記入: test\n承認: 未\n")
        c = {x["id"]: x for x in json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"]}["c002"]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [{"id": "c001", "action": "approve", "note": "", "fingerprint": "a", "evidence": "b"},
                           {"id": "c002", "action": "approve", "note": "", "fingerprint": c["fingerprint"], "evidence": c["evidence_fp"]}],
             "candidates": [], "confirms": [], "source_checks": []}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)  # 書かなかった件があるので 1。途中で止まってはいない
        self.assertNotIn("Traceback", out)
        self.assertIn("SKIP c001: bridge/citations.md に c001 のブロックがちょうど一つ無い（2 個）", out)
        self.assertIn("承認を記録: c002 tester", out)
        self.assertIn("書いた 1 件、書かなかった 1 件", out)
        cit = self.read("bridge/citations.md")
        self.assertEqual(cit.count("承認: tester"), 1)
        self.assertGreater(cit.index("承認: tester"), cit.index("## c002"))  # 承認は c002 のブロックに入る
        log = json.loads(self.read("bridge/applied.json"))["manuscript.md"]["files"][0]
        self.assertEqual((log["written"], log["skipped"]), (1, 1))

    def test_missing_citations_file_is_a_note(self):
        """引用のファイルが無いと、引用の検査が走らないので NOTE にする（黙って通さない）。check --strict と checkpoint は止まる。"""
        self.run_bridge("derive")
        self.run_bridge("approve", "c001", "--by", "tester")
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 0, out)  # 引用のファイルが有り、確認待ちが無い
        self.assertNotIn("引用のファイルが無い", out)
        # 設定の書き方を間違えたとき（bridge/citation.md と打ち間違えた）
        self.write("bridge/bridge.toml", CONFIG.replace('citations = "bridge/citations.md"', 'citations = "bridge/citation.md"'))
        msg = "bridge/citation.md: 引用のファイルが無い（設定の citations か --citations のパスを確かめる）"
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)  # 普通の check は NOTE では終わらない（今の NOTE と同じ）
        self.assertIn(f"NOTE  {msg}", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        code, out = self.run_bridge("checkpoint")
        self.assertEqual(code, 1, out)
        self.assertIn(f"NOTE  {msg}", out)
        self.assertFalse((self.dir / "bridge/checkpoints").exists())
        # --citations で存在しないものを指したとき（設定は正しい）
        self.write("bridge/bridge.toml", CONFIG)
        code, out = self.run_bridge("--citations", "bridge/none.md", "check")
        self.assertIn("NOTE  bridge/none.md: 引用のファイルが無い", out)
        self.assertEqual(self.run_bridge("--citations", "bridge/none.md", "check", "--strict")[0], 1)
        self.assertEqual(self.run_bridge("--citations", "bridge/none.md", "checkpoint")[0], 1)
        self.assertFalse((self.dir / "bridge/checkpoints").exists())
        # 正しいパスなら、今まで通りの結果（checkpoint も書ける）
        self.assertEqual(self.run_bridge("--citations", "bridge/citations.md", "check", "--strict")[0], 0)
        self.assertEqual(self.run_bridge("--citations", "bridge/citations.md", "checkpoint", "--label", "test")[0], 0)

    def test_checkpoint(self):
        self.run_bridge("derive")
        code, out = self.run_bridge("checkpoint")
        self.assertEqual(code, 1)  # 未承認が残っている
        self.assertFalse((self.dir / "bridge/checkpoints").exists())
        self.run_bridge("approve", "c001", "--by", "tester")
        code, out = self.run_bridge("checkpoint", "--label", "test")
        self.assertEqual(code, 0, out)
        import json
        m = json.loads(next((self.dir / "bridge/checkpoints").glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(m["label"], "test")
        self.assertEqual(m["approvers"], {"tester": 1})
        self.assertEqual(m["citations"]["承認済"], 1)
        self.assertTrue(m["files"]["manuscript"]["sha256"])
        # 別のリポジトリから使っても、どの版の検査で通ったかが残る
        self.assertEqual(m["format"], "cite-bridge-manifest/1")
        self.assertEqual(m["tool"]["name"], "cite-bridge")
        self.assertRegex(m["tool"]["version"], r"^\d+\.\d+\.\d+$")
        import hashlib
        # 道具のソース（bridge.py と cite_bridge/ の .py・.html・.js）の指紋
        root = BRIDGE.parent
        files = [BRIDGE] + sorted(p for p in (root / "cite_bridge").rglob("*")
                                  if p.suffix in (".py", ".html", ".js") and "__pycache__" not in p.parts)
        lines = [f"{p.relative_to(root).as_posix()}\t{hashlib.sha256(p.read_bytes()).hexdigest()}" for p in files]
        self.assertEqual(m["tool"]["sha256"], hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest())

    def git(self, *a):
        r = subprocess.run(["git", *a], cwd=self.dir, capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_precommit_watches_only_what_the_config_points_at(self):
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.run_bridge("derive")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "init")
        # 何もステージしていなければ素通り
        self.assertEqual(self.run_bridge("precommit")[0], 0)
        # 監視外のファイルをステージしても、引用が壊れていても検査しない
        self.write("bridge/citations.md", self.read("bridge/citations.md") + "\n## c099\n種類: 主張\n")
        self.write("other.txt", "x")
        self.git("add", "other.txt")
        self.assertEqual(self.run_bridge("precommit")[0], 0)
        # 設定が指す原稿をステージして、整合が崩れていれば止める
        self.write("manuscript.md", self.read("manuscript.md").replace("〔c001〕", ""))
        self.git("add", "manuscript.md")
        code, out = self.run_bridge("precommit")
        self.assertEqual(code, 1, out)
        self.assertIn("ERROR", out)
        # 直せば通る
        self.git("checkout", "--", "manuscript.md")
        self.git("reset", "-q", "HEAD", "manuscript.md")
        self.git("checkout", "--", "bridge/citations.md")
        self.git("add", "bridge/excerpts/doe2020.md")
        self.assertEqual(self.run_bridge("precommit")[0], 0)

    @unittest.skipUnless(shutil.which("sh"), "sh が無い")
    def test_hook_finds_the_tool(self):
        """hook は CITE_BRIDGE、既定の tools/cite-bridge/、前の既定の .claude/skills/cite-bridge/ の順に道具を探す（C29）。"""
        hook = BRIDGE.parent / "hooks" / "pre-commit"

        def run(**env):
            e = self.clean_env()
            e.pop("CITE_BRIDGE", None)
            e.update(env)
            r = subprocess.run(["sh", str(hook)], cwd=self.dir, capture_output=True, text=True, encoding="utf-8", env=e)
            return r.returncode, r.stdout + r.stderr

        def fake(path, name):
            self.write_new(path, f"import sys\nprint('{name}', sys.argv[1])\n")

        code, out = run()  # どこにも無ければ、既定の場所の名前で警告して飛ばす
        self.assertEqual(code, 0, out)
        self.assertIn("tools/cite-bridge/bridge.py が無いので検査を飛ばした", out)
        fake(".claude/skills/cite-bridge/bridge.py", "old")
        self.assertIn("old precommit", run()[1])
        fake("tools/cite-bridge/bridge.py", "new")
        self.assertIn("new precommit", run()[1])
        fake("elsewhere/bridge.py", "env")
        self.assertIn("env precommit", run(CITE_BRIDGE="elsewhere/bridge.py")[1])

    def write_new(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")

    def test_ocr_text_is_marked(self):
        self.write("refs/_txt/yamada2002.txt", "<!-- ocr\nengine: test\n-->\n" + JA_PAPER)
        self.assertIn("PDF所持（OCR の抽出）: 1", self.run_bridge("grade")[1])

    # ---- 人の確認（§16）

    def test_approval_note_and_evidence(self):
        self.run_bridge("derive")
        self.run_bridge("approve", "c001", "--by", "tester", "--note", "原文のまま")
        cit = self.read("bridge/citations.md")
        self.assertIn("承認の理由: 原文のまま", cit)
        self.assertIn("@承認時の根拠: ", cit)
        self.assertIn("承認済 1", self.run_bridge("check")[1])
        # 根拠を足すと、本文が同じでも要再確認へ戻る
        self.write("bridge/citations.md", cit.replace("抜き書き: doe2020#e1", "抜き書き: doe2020#e1, doe2020#e3"))
        out = self.run_bridge("check")[1]
        self.assertIn("要再確認 1", out)
        self.assertIn("承認の後に根拠が変わった", out)

    def test_send_back(self):
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "tester", "--send-back")[0], 1)  # 理由が要る
        self.run_bridge("approve", "c001", "--by", "tester", "--send-back", "--note", "限定が落ちている")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("差し戻し。書き手が直すのを待っている（限定が落ちている）", out)
        self.assertEqual(self.run_bridge("check", "--strict")[0], 1)
        self.write("manuscript.md", self.read("manuscript.md").replace("Doe らの実験では", "Doe らの実験（雑音なし）では"))
        self.assertIn("差し戻しの後に直された", self.run_bridge("check")[1])
        self.run_bridge("approve", "c001", "--by", "tester")
        cit = self.read("bridge/citations.md")
        self.assertNotIn("差し戻し", cit)
        self.assertIn("承認済 1", self.run_bridge("check")[1])

    def test_summary_confirm(self):
        self.run_bridge("derive")
        self.assertIn("未確認 3", self.run_bridge("check")[1])
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--by", "tester")[0], 0)
        ex = self.read("bridge/excerpts/doe2020.md")
        self.assertIn("要約の確認: tester", ex)
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)  # 記録の @ 行は導く欄の比較に入らない
        self.assertIn("tester 1", out)
        self.run_bridge("derive")
        self.assertIn("@要約の確認時の指紋", self.read("bridge/excerpts/doe2020.md"))  # derive は記録を消さない
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md").replace("平均12秒で", "平均およそ12秒で"))
        self.assertIn("要約の確認の後に欄が変わった", self.run_bridge("check")[1])

    def test_references_in_fields_must_exist(self):
        self.run_bridge("derive")
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md")
                   .replace("言っていないこと: 雑音の中では測っていない。", "言っていないこと: 雑音の中では測っていない（e9）。"))
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 1)
        self.assertIn("言っていないことが指す抜き書き 'e9' が無い", out)
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md").replace("（e9）", "（e3）"))
        self.write("bridge/citations.md", self.read("bridge/citations.md").replace("理由: 試験", "理由: 試験\n解釈: yamada2002#e1 と比べる"))
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertIn("解釈が指す抜き書き 'yamada2002#e1' が無い", out)

    def test_review(self):
        self.run_bridge("derive")
        code, out = self.run_bridge("review")
        self.assertEqual(code, 0, out)
        self.assertIn("## c001　未承認", out)
        self.assertLess(out.index("逐語:"), out.index("要約と言っていないこと（AI の候補"))  # 逐語を先に見せる
        self.assertIn("（抽出テキストのまま）", out)
        self.assertIn("confirm doe2020#e1 --by 人", out)
        self.run_bridge("approve", "c001", "--by", "tester")
        self.assertIn("## c001　承認済", self.run_bridge("review")[1])  # 承認済でも、根拠の要約が未確認なら確認待ちに出る
        self.run_bridge("confirm", "doe2020#e1", "--by", "tester")
        self.assertIn("確認待ちの引用は無い", self.run_bridge("review")[1])
        self.assertIn("## c001　承認済", self.run_bridge("review", "c001")[1])

    def test_approved_card_with_unconfirmed_summary_stays_visible(self):
        """承認済でも根拠の要約が未確認なら、「確認待ちだけ」の表示でもカードを隠さない（要約の確認の欄はカードにしか無い）。"""
        self.run_bridge("derive")
        self.run_bridge("approve", "c001", "--by", "tester")
        self.run_bridge("review", "--html", "-o", "r.html")
        self.assertIn('id="c001" data-id="c001" data-done="0"', self.read("r.html"))
        self.assertIn("確認待ち 1 件", self.read("r.html"))  # 見出しの件数も、出ているカードと合う
        self.run_bridge("confirm", "doe2020#e1", "--by", "tester")
        self.run_bridge("review", "--html", "--all", "-o", "r.html")
        self.assertIn('id="c001" data-id="c001" data-done="1"', self.read("r.html"))

    def test_review_json(self):
        import json
        self.run_bridge("derive")
        self.run_bridge("approve", "c001", "--by", "tester")
        self.run_bridge("confirm", "doe2020#e1", "--by", "tester")
        self.assertEqual(json.loads(self.run_bridge("review", "--json")[1])["citations"], [])  # 確認待ちだけ
        d = json.loads(self.run_bridge("review", "--json", "--all")[1])
        c = d["citations"][0]
        self.assertEqual((c["id"], c["state"], c["line"]), ("c001", "承認済", 5))
        self.assertEqual(c["evidence"][0]["id"], "doe2020#e1")
        self.assertIn("approve c001", c["commands"]["approve"])

    def _decisions(self, action, note="", confirm=False):
        import json
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [{"id": "c001", "action": action, "note": note, "fingerprint": c["fingerprint"],
                            "evidence": c["evidence_fp"]}],
             "confirms": [{"id": "doe2020#e1", "fingerprint": c["evidence"][0]["summary_fp"]}] if confirm else []}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))

    def test_review_html_and_apply(self):
        self.run_bridge("derive")
        code, out = self.run_bridge("review", "--html", "-o", "review.html")
        self.assertEqual(code, 0, out)
        page = self.read("review.html")
        self.assertIn('data-id="c001"', page)
        self.assertIn("cite-bridge-decisions/1", page)
        self.assertLess(page.index("<blockquote>"), page.index('class="ai"'))  # 逐語を AI の候補より先に
        self._decisions("approve", "原文のまま", confirm=True)
        code, out = self.run_bridge("apply", "decisions.json", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("未承認 1", self.run_bridge("check")[1])  # dry-run は書かない
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        out = self.run_bridge("check")[1]
        self.assertIn("承認済 1", out)
        self.assertIn("tester 1", out)  # 要約の確認
        self.assertIn("承認の理由: 原文のまま", self.read("bridge/citations.md"))

    def test_excerpts_not_used_by_any_citation_can_be_confirmed(self):
        """どの引用にも使われていない抜き書きは、引用のカードに出ないので、別の一覧で要約を確認できる。"""
        import json
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("review", "--html", "-o", "review.html")[0], 0)
        page = self.read("review.html")
        # 試験用の抜き書きは e1 から e3。引用 c001 が使うのは e1 だけ
        self.assertIn("引用に使われていない抜き書き（2 件）", page)
        self.assertIn('data-confirm="doe2020#e2"', page)
        self.assertIn('data-confirm="doe2020#e3"', page)
        self.assertEqual(page.count('data-confirm="doe2020#e1"'), 1)  # 引用のカードの側に一つだけ
        data = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual([e["id"] for e in data["excerpts_only"]], ["doe2020#e2", "doe2020#e3"])
        # 判断ファイルに確認だけを入れて適用できる
        fp = next(e["summary_fp"] for e in data["excerpts_only"] if e["id"] == "doe2020#e2")
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [], "confirms": [{"id": "doe2020#e2", "fingerprint": fp}]}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        data = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual([e["id"] for e in data["excerpts_only"]], ["doe2020#e3"])  # 確認したものは一覧から消える
        # 指示の引用に書いた抜き書きは、カードに出ないので一覧に残す（C92）
        cit = self.read("bridge/citations.md")
        self.write("bridge/citations.md", cit + "\n## c009\n種類: 指示\n文献: doe2020\n抜き書き: doe2020#e3\n")
        data = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual([e["id"] for e in data["excerpts_only"]], ["doe2020#e3"])
        self.write("bridge/citations.md", cit)
        # 引用に使い始めると、一覧には出ない（引用のカードで確かめる）
        self.write("bridge/citations.md", self.read("bridge/citations.md").replace("抜き書き: doe2020#e1", "抜き書き: doe2020#e1, doe2020#e3"))
        data = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual(data["excerpts_only"], [])

    def test_apply_refuses_stale_and_records_send_back(self):
        self.run_bridge("derive")
        self._decisions("send_back", "限定が落ちている")
        self.write("manuscript.md", self.read("manuscript.md").replace("Doe らの実験では", "Doe らの研究では"))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1)
        self.assertIn("判断した後に本文が変わった", out)
        self.assertIn("未承認 1", self.run_bridge("check")[1])
        self._decisions("send_back", "限定が落ちている")
        self.assertEqual(self.run_bridge("apply", "decisions.json")[0], 0)
        self.assertIn("差し戻し。書き手が直すのを待っている", self.run_bridge("check")[1])

    def test_coverage_counts_unmarked_citations(self):
        self.write("manuscript.md", self.read("manuscript.md") + "\n印の無い引用がある（Smith, 2010）。製品の頁もある（Acme, Docs page）。\n")
        self.run_bridge("derive")
        out = self.run_bridge("check")[1]
        self.assertIn("出典らしきもの 2（括弧 2）のうち、印のあるもの 1（主張 1、指示 0）、印の無いもの 1", out)  # 既定は年の括弧だけ
        code, out = self.run_bridge("coverage")
        self.assertIn("manuscript.md:7  （Smith, 2010）", out)
        self.write("bridge/bridge.toml", CONFIG + "[coverage]\npattern = '[（(][^（）()]*\\d{4}[^（）()]*[）)]|[（(][A-Z]\\w*, [^（）()]+[）)]'\n")
        self.assertIn("印の無いもの 2", self.run_bridge("check")[1])

    def test_coverage_counts_each_paren_in_a_sentence(self):
        # 一文に出典が二つあり印が一つなら、印の無い括弧は印の無い出典として数える
        self.write("manuscript.md", self.read("manuscript.md").replace("（Doe, 2020）〔c001〕。", "（Doe, 2020）〔c001〕、Smith（2010）も同じである。"))
        self.run_bridge("derive")
        self.assertIn("印のあるもの 1（主張 1、指示 0）、印の無いもの 1", self.run_bridge("check")[1])

    # ---- 候補（作業票・下書き・受け入れ）

    def _propose(self):
        import json
        self.write("manuscript.md", self.read("manuscript.md")
                   + "\n山田（2002）は、音声は状態理解の容易性に関して不利なメディアであると述べた。\n"
                   + "\n詳細は前の版に譲る（§2.1, 2020 改訂）。\n")
        self.run_bridge("derive")
        code, out = self.run_bridge("propose")
        self.assertEqual(code, 0, out)
        work = json.loads(self.read("bridge/candidates/work.json"))
        items = {w["paren"]: w for w in work["items"]}
        return items["（2002）"], items["（§2.1, 2020 改訂）"]

    def test_propose_work_packet(self):
        ya, sec = self._propose()
        self.assertEqual(ya["keys"][0]["key"], "yamada2002")  # 括弧の直前の名前から key を推す
        top = ya["keys"][0]["passages"][0]
        self.assertIn("状態理解の容易性", top["text"])  # 受け持つ句に近い原典の文が先に来る
        self.assertIn("§1 はじめに", top["location"])
        self.assertTrue((self.dir / "bridge/candidates/work.md").exists())

    def test_propose_key_and_checkable_filters(self):
        import json
        self._propose()
        def papers(*args):
            code, out = self.run_bridge("propose", *args)
            self.assertEqual(code, 0, out)
            return [w["paren"] for w in json.loads(self.read("bridge/candidates/work.json"))["items"]]
        self.assertEqual(papers("--key", "yamada2002"), ["（2002）"])  # key の候補に当たる出典だけ
        self.assertEqual(papers("--key", "nokey"), [])
        self.assertEqual(papers("--checkable"), ["（2002）"])  # 第一候補が抽出ありの出典だけ。key の無い括弧は外れる
        self.write("bib.md", BIB.replace("（PDF: `yamada2002.pdf`）", ""))  # PDF を持たなければ照合できない格になる
        self.assertEqual(papers("--checkable"), [])

    def test_candidate_load_review_and_accept(self):
        import json
        ya, sec = self._propose()
        n = ya["keys"][0]["passages"][0]["n"]
        drafts = {"format": "cite-bridge-drafts/1", "items": [
            {"item": ya["item"], "kind": "主張", "key": "yamada2002",
             "excerpts": [{"sentences": [n], "from": "音声は", "強さ": "観察", "要約": "音声は状態を理解しにくい。",
                           "言っていないこと": "入力の側の話ではない。"}],
             "理由": "試験", "原文との差": "言い換え", "記入": "AI 2026-10-11"},
            {"item": sec["item"], "kind": "引用でない", "理由": "節の参照"},
            {"item": ya["item"] + "x", "kind": "指示", "key": "nokey", "理由": "壊れた下書き", "記入": "AI"}]}
        self.write("drafts.json", json.dumps(drafts, ensure_ascii=False))
        code, out = self.run_bridge("propose", "--load", "drafts.json")
        self.assertEqual(code, 1)  # 壊れた一件は断り、他は置く
        self.assertIn("作業票に無い item", out)
        self.assertIn("候補にした 2 件", out)
        cands = json.loads(self.read("bridge/candidates/candidates.json"))["items"]
        self.assertTrue(cands[ya["item"]]["excerpts"][0]["逐語"].startswith("音声は状態理解"))  # 逐語は道具が原典から写す
        self.assertIn("人の判断を待つもの 2 件", self.run_bridge("check")[1])
        code, out = self.run_bridge("review", "--html", "-o", "r.html")
        self.assertEqual(code, 0, out)
        page = self.read("r.html")
        self.assertIn(f'data-id="{ya["item"]}" data-cand="1"', page)
        self.assertIn("受け入れる", page)
        data = json.loads(self.run_bridge("review", "--json")[1])
        cfp = {c["id"]: c["cfp"] for c in data["candidates"]}
        dec = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "decisions": [], "confirms": [],
               "candidates": [{"id": ya["item"], "action": "accept", "note": "原文どおり", "cfp": cfp[ya["item"]]},
                              {"id": sec["item"], "action": "accept", "note": "", "cfp": cfp[sec["item"]]}]}
        self.write("decisions.json", json.dumps(dec, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        self.assertIn("山田（2002）〔c002〕は、", self.read("manuscript.md"))
        cit = self.read("bridge/citations.md")
        self.assertIn("## c002\n種類: 主張\n抜き書き: yamada2002#e1", cit)
        self.assertIn("承認の理由: 原文どおり", cit)
        self.assertIn("要約の確認: tester", self.read("bridge/excerpts/yamada2002.md"))
        out = self.run_bridge("check")[1]
        self.assertIn("承認済 1 / 要再確認 0 / 未承認 1", out)  # c002 は受け入れで承認済、c001 は未承認のまま
        self.assertIn("引用でないと判断したもの 1", out)
        self.assertNotIn("人の判断を待つもの", out)

    def test_candidate_accept_reports_failed_record(self):
        """候補を受け入れたとき、承認か要約の確認が書けなければ、apply は失敗として数える（C35）。"""
        import json
        ya, _ = self._propose()
        n = ya["keys"][0]["passages"][0]["n"]
        fields = {"強さ": "観察", "要約": "音声は状態を理解しにくい。", "言っていないこと": "入力の側の話ではない。"}
        drafts = {"format": "cite-bridge-drafts/1", "items": [
            {"item": ya["item"], "kind": "主張", "key": "yamada2002", "excerpts": [{"sentences": [n], "from": "音声は", **fields}],
             "理由": "試験", "原文との差": "言い換え", "記入": "AI 2026-10-11"}]}
        self.write("drafts.json", json.dumps(drafts, ensure_ascii=False))
        self.assertEqual(self.run_bridge("propose", "--load", "drafts.json")[0], 0)
        verbatim = json.loads(self.read("bridge/candidates/candidates.json"))["items"][ya["item"]]["excerpts"][0]["逐語"]
        # 同じ逐語と要約の抜き書きが、同じ ID で二つある。受け入れはそれを使い、要約の確認は重なりで断られる
        block = (f"## e1\n逐語: {verbatim}\n強さ: 観察\n要約: {fields['要約']}\n"
                 f"言っていないこと: {fields['言っていないこと']}\n記入: test\n")
        self.write("bridge/excerpts/yamada2002.md", "# yamada2002\n\n" + block + "\n" + block)
        cfp = {c["id"]: c["cfp"] for c in json.loads(self.run_bridge("review", "--json")[1])["candidates"]}
        dec = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "decisions": [], "confirms": [],
               "candidates": [{"id": ya["item"], "action": "accept", "note": "", "cfp": cfp[ya["item"]]}]}
        self.write("decisions.json", json.dumps(dec, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)
        self.assertIn("yamada2002#e1: bridge/excerpts/yamada2002.md に e1 のブロックがちょうど一つ無い（2 個）", out)
        self.assertIn("書いた 0 件、書かなかった 1 件", out)
        self.assertIn("〔c002〕", self.read("manuscript.md"))  # ブロックと印は書いたので、候補は受け入れ済み
        self.assertEqual(json.loads(self.read("bridge/candidates/candidates.json"))["items"][ya["item"]]["status"], "accepted")

    def test_candidate_refused_when_sentence_changed(self):
        import json
        ya, _ = self._propose()
        drafts = {"format": "cite-bridge-drafts/1", "items": [
            {"item": ya["item"], "kind": "指示", "key": "yamada2002", "理由": "試験", "記入": "AI"}]}
        self.write("drafts.json", json.dumps(drafts, ensure_ascii=False))
        self.assertEqual(self.run_bridge("propose", "--load", "drafts.json")[0], 0)
        cfp = json.loads(self.run_bridge("review", "--json")[1])["candidates"][0]["cfp"]
        self.write("manuscript.md", self.read("manuscript.md").replace("不利なメディア", "不利な媒体"))
        dec = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "decisions": [], "confirms": [],
               "candidates": [{"id": ya["item"], "action": "accept", "note": "", "cfp": cfp}]}
        self.write("decisions.json", json.dumps(dec, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1)
        self.assertIn("原稿のその文が変わった", out)
        self.assertNotIn("〔c002〕", self.read("manuscript.md"))

    def test_human_reading_is_its_own_field(self):
        """人の読みは独立の欄。人が書き、この引用の抜き書きを根拠として ID で指し、直すと承認が古くなる。"""
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        self.assertEqual(self.run_bridge("check")[0], 0)
        base = self.read("bridge/citations.md")

        def with_reading(reading, by="alice 2026-10-14"):
            extra = f"人の読み: {reading}\n" + (f"人の読みの記入: {by}\n" if by else "")
            self.write("bridge/citations.md", base.replace("承認: alice", extra + "承認: alice", 1))
            return self.run_bridge("check")

        # 読みを足すと、承認の後に根拠が変わったことになる（読みも承認の対象）
        code, out = with_reading("e1 の平均は条件を揃えた試験の値だと読める")
        self.assertEqual(code, 0, out)
        self.assertIn("承認の後に根拠が変わった", out)
        # 根拠の抜き書きを指さない読みは断る
        code, out = with_reading("条件を揃えた試験だと読める")
        self.assertEqual(code, 1)
        self.assertIn("根拠の抜き書きを ID で示す", out)
        # 記入が無い、記入者が人でない、この引用の根拠に無い抜き書きを指す、のどれも断る
        self.assertIn("人の読みの記入", with_reading("e1 から読める", by="")[1])
        self.assertIn("人（approvers の human）でない", with_reading("e1 から読める", by="reviewer-model 2026-10-14")[1])
        code, out = with_reading("e3 から読める")
        self.assertEqual(code, 1)
        self.assertIn("この引用の抜き書きに無い", out)
        # 英語の欄名でも書ける
        text = base.replace("承認: alice", "human_reading: e1 から読める\nhuman_reading_by: alice 2026-10-14\n承認: alice", 1)
        self.write("bridge/citations.md", text)
        self.assertEqual(self.run_bridge("check")[0], 0)
        # 承認の画面と JSON に出る
        self.assertIn("e1 から読める", self.run_bridge("review", "--json", "--all")[1])

    def test_approvers_registry(self):
        self.write("bridge/bridge.toml", CONFIG + '[approvers]\nalice = "human"\ntest = "human"\nreviewer-model = "model:other"\n')
        self.run_bridge("derive")
        code, out = self.run_bridge("approve", "c001", "--by", "人")
        self.assertEqual(code, 1)
        self.assertIn("承認者の一覧", out)
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "alice")[0], 0)
        self.assertIn('<option value="alice">alice（人）</option>', (self.run_bridge("review", "--html", "-o", "r.html"), self.read("r.html"))[1])
        self._decisions("approve")
        self.write("decisions.json", self.read("decisions.json").replace('"tester"', '"mallory"'))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1)
        self.assertIn("'mallory' は承認者の一覧", out)

    def _apply_counted(self, dec):
        """apply を走らせ、導き直し（derive_excerpt_file）が呼ばれた抜き書きのファイル名を数える。run_check の集計と同じく、呼び出しの中で数える。(終了コード, 出力, 呼ばれた順のファイル名)。"""
        self.write("decisions.json", json.dumps(dec, ensure_ascii=False))
        snippet = ("import json, sys\n"
                   "sys.path.insert(0, sys.argv[1])\n"
                   "import cite_bridge.derive as dv\n"
                   "calls = []\n"
                   "orig = dv.derive_excerpt_file\n"
                   "def counted(path, bib, cache):\n"
                   "    calls.append(path.name)\n"
                   "    return orig(path, bib, cache)\n"
                   "dv.derive_excerpt_file = counted\n"
                   "from cite_bridge.cli import main\n"
                   "sys.argv = ['bridge.py', 'apply', 'decisions.json']\n"
                   "try:\n"
                   "    main()\n"
                   "finally:\n"
                   "    print('DERIVED ' + json.dumps(calls), file=sys.stderr)\n")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", snippet, str(BRIDGE.parent)], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        line = next(ln for ln in r.stderr.splitlines() if ln.startswith("DERIVED "))
        return r.returncode, r.stdout + r.stderr, json.loads(line[len("DERIVED "):])

    def test_apply_rederives_each_written_file_once(self):
        """apply で要約の確認と原本での確認を何件書いても、導き直しは書いた抜き書きのファイルごとに一度だけ（C24）。書いた結果は、導き直しをもう一度走らせても変わらない。"""
        import hashlib
        import re
        self.run_bridge("derive")
        # 二つ目の抜き書きのファイル（書誌の yamada2002）を足し、二つのファイルに書く
        self.write("bridge/excerpts/yamada2002.md", "# yamada2002\n\n## e1\n逐語: 不利なメデイアということになる\n強さ: 観察\n"
                   "要約: 音声は状態理解で不利と言われる。\n言っていないこと: 改善の方法は示していない。\n記入: test\n")
        self.run_bridge("derive")
        fp = {e["id"]: e["summary_fp"] for e in json.loads(self.run_bridge("review", "--json", "--all")[1])["excerpts_only"]}

        def vfp(verbatim):  # 逐語の指紋（manuscript.verbatim_fingerprint と同じ）
            return hashlib.sha1(re.sub(r"\s", "", verbatim).encode("utf-8")).hexdigest()[:8]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "decisions": [], "candidates": [],
             "confirms": [{"id": i, "fingerprint": fp[i]} for i in ("doe2020#e2", "doe2020#e3", "yamada2002#e1")],
             "source_checks": [{"id": "doe2020#e1", "fingerprint": vfp("Participants completed the task in 12 seconds on average."), "result": "一致"},
                               {"id": "doe2020#e2", "fingerprint": vfp("Smith (2010) reported that users prefer grids over lists."), "result": "一致"}]}
        code, out, calls = self._apply_counted(d)
        self.assertEqual(code, 0, out)
        self.assertIn("--- 書いた 5 件、書かなかった 0 件", out)  # 書いたのは 5 件だが、導き直しは二つのファイルに一度ずつ
        self.assertEqual(sorted(calls), ["doe2020.md", "yamada2002.md"])
        ex = self.read("bridge/excerpts/doe2020.md")
        self.assertEqual(ex.count("要約の確認: tester"), 2)
        self.assertEqual(ex.count("原本での確認: tester"), 2)
        self.assertEqual(self.read("bridge/excerpts/yamada2002.md").count("要約の確認: tester"), 1)
        # 導く欄は、導き直しをもう一度走らせても変わらない（書いた結果が前と同じ形で並んでいる）
        before = {n: self.read(f"bridge/excerpts/{n}") for n in ("doe2020.md", "yamada2002.md")}
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertEqual({n: self.read(f"bridge/excerpts/{n}") for n in before}, before)

    def test_apply_log_refuses_replay_and_older(self):
        import json
        self.run_bridge("derive")
        self._decisions("approve", "新しい判断")
        d = json.loads(self.read("decisions.json"))
        d["saved"] = "2026-01-02T00:00:00Z"
        (self.dir / "dl").mkdir()
        self.write("dl/decisions_new.json", json.dumps(d, ensure_ascii=False))
        old = dict(d, saved="2026-01-01T00:00:00Z", decisions=[dict(d["decisions"][0], note="古い判断")])
        self.write("dl/decisions_old.json", json.dumps(old, ensure_ascii=False))
        code, out = self.run_bridge("apply", "--latest", "--from", "dl")
        self.assertEqual(code, 0, out)
        self.assertIn("decisions_new.json", out)
        self.assertTrue((self.dir / "bridge/applied.json").exists())
        code, out = self.run_bridge("apply", "dl/decisions_new.json")
        self.assertEqual(code, 1)
        self.assertIn("適用済み", out)
        code, out = self.run_bridge("apply", "dl/decisions_old.json")
        self.assertEqual(code, 1)
        self.assertIn("より古い", out)
        self.assertIn("承認の理由: 新しい判断", self.read("bridge/citations.md"))

    def test_apply_to_copy_keeps_original_log(self):
        """--citations で写しを指して apply すると、適用の記録は写しのフォルダに入り、元の applied.json は作られない。
        同じ判断ファイルを本物に当てても「適用済み」で断られない。"""
        self.run_bridge("derive")
        self._decisions("approve", "写しで試す")
        (self.dir / "trial").mkdir()
        self.write("trial/citations.md", self.read("bridge/citations.md"))
        code, out = self.run_bridge("--citations", "trial/citations.md", "apply", "decisions.json")
        self.assertEqual(code, 0, out)
        self.assertIn("承認の理由: 写しで試す", self.read("trial/citations.md"))
        self.assertTrue((self.dir / "trial/applied.json").exists())
        self.assertFalse((self.dir / "bridge/applied.json").exists())
        self.assertNotIn("承認の理由: 写しで試す", self.read("bridge/citations.md"))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        self.assertNotIn("適用済み", out)
        self.assertIn("承認の理由: 写しで試す", self.read("bridge/citations.md"))
        self.assertTrue((self.dir / "bridge/applied.json").exists())

    def _record_paths(self, *citations):
        """設定を読んだ後の記録の置き場（applied・candidates・excluded・judgments）を返す。"""
        import json
        snippet = ("import json, sys\n"
                   f"sys.path.insert(0, {str(BRIDGE.parent)!r})\n"
                   "from cite_bridge import config as cfg\n"
                   f"cfg.load_config(cfg.CONFIG_USED, *{list(citations)!r})\n"
                   "print(json.dumps({k: getattr(cfg, k).as_posix() for k in ('CIT', 'APPLIED', 'CAND_DIR', 'EXCLUDED', 'JUDGMENTS')}))\n")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", snippet], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=self.clean_env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_record_paths_follow_citations_unless_set(self):
        """設定で明示していない記録の置き場は --citations のフォルダに従い、明示した置き場は動かない。"""
        self.assertEqual(self._record_paths(), {
            "CIT": "bridge/citations.md", "APPLIED": "bridge/applied.json", "CAND_DIR": "bridge/candidates",
            "EXCLUDED": "bridge/excluded.json", "JUDGMENTS": "bridge/judgments.jsonl"})
        self.assertEqual(self._record_paths("trial/citations.md"), {
            "CIT": "trial/citations.md", "APPLIED": "trial/applied.json", "CAND_DIR": "trial/candidates",
            "EXCLUDED": "trial/excluded.json", "JUDGMENTS": "trial/judgments.jsonl"})
        self.write("bridge/bridge.toml", CONFIG + 'judgments = "bridge/judgments.jsonl"\napplied = "logs/applied.json"\n')
        self.assertEqual(self._record_paths("trial/citations.md"), {
            "CIT": "trial/citations.md", "APPLIED": "logs/applied.json", "CAND_DIR": "trial/candidates",
            "EXCLUDED": "trial/excluded.json", "JUDGMENTS": "bridge/judgments.jsonl"})

    def test_remark_is_kept_apart_from_approval(self):
        import json
        self.run_bridge("derive")
        self._decisions("", "")
        d = json.loads(self.read("decisions.json"))
        d["decisions"][0]["remark"] = "聴覚と音声を混同しないこと"
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        cit = self.read("bridge/citations.md")
        self.assertIn("指摘: 聴覚と音声を混同しないこと（tester ", cit)
        self.assertIn("承認: 未", cit)  # 指摘だけでは承認しない
        self.assertIn("指摘：聴覚と音声を混同しないこと", self.run_bridge("review", "--html", "-o", "r.html")[1] + self.read("r.html").replace("</dt><dd>", "："))

    def test_snapshot_rebuild_with_folded_headings(self):
        html = ('<html><body><h2>Commands</h2><p>Intro.</p><a class="zippy">Grid selection</a>'
                '<p>Say "Show grid" to start.</p><img src="a.png" alt="The grid, with undo and clear commands."><img src="b.png" alt="">'
                '<p>Go to Settings <img src="i.png" alt="and then"> Accessibility.</p><ul><li><img src="l.png" alt="Word Logo"> Dictate in Word</li></ul>'
                '<details><summary>Labels</summary><p>Say "Show labels".</p></details></body></html>')
        import hashlib
        (self.dir / "refs/_web").mkdir(parents=True, exist_ok=True)
        self.write("refs/_web/acme_docs.html", html)
        self.write("refs/_web/acme_docs.txt", "<!-- snapshot\nurl: https://acme.example/docs\nretrieved: 2026-01-01\n"
                   f"sha256: {hashlib.sha256(html.encode('utf-8')).hexdigest()}\n-->\nold body\n")
        code, out = self.run_bridge("snapshot", "acme_docs", "--rebuild")
        self.assertEqual(code, 0, out)
        txt = self.read("refs/_web/acme_docs.txt")
        self.assertIn("retrieved: 2026-01-01", txt)
        self.assertIn("#### Grid selection", txt)
        self.assertIn("[図: The grid, with undo and clear commands.]", txt)  # 図にしか無い内容も写しに残す
        self.assertEqual(txt.count("[図:"), 1)  # 代替テキストの無い図と、文の途中のアイコン・ロゴは出さない
        self.assertIn("Go to Settings  Accessibility.", txt)  # 文を切らない
        self.write("bridge/excerpts/acme_docs.md", "# acme_docs\n\n## e1\n逐語: Say \"Show labels\".\n強さ: 観察\n"
                   "要約: ラベルを出す。\n言っていないこと: なし。\n記入: test\n")
        self.run_bridge("derive")
        ex = self.read("bridge/excerpts/acme_docs.md")
        self.assertIn("/ Labels", ex)
        self.assertNotIn("snapshot", ex.split("@含む文")[-1] if "@含む文" in ex else "")
        self.write("refs/_web/acme_docs.html", html + " ")
        self.assertEqual(self.run_bridge("snapshot", "acme_docs", "--rebuild")[0], 1)  # ハッシュが合わない

    def test_accessed_date_info(self):
        (self.dir / "refs/_web").mkdir(parents=True, exist_ok=True)
        self.write("refs/_web/acme_docs.txt", "<!-- snapshot\nurl: https://acme.example/docs\nretrieved: 2026-01-01\ntype: html\n-->\nSay \"Show labels\".\n")
        self.write("bridge/excerpts/acme_docs.md", "# acme_docs\n\n## e1\n逐語: Say \"Show labels\".\n強さ: 観察\n"
                   "要約: ラベルを出す。\n言っていないこと: なし。\n記入: test\n")
        self.run_bridge("derive")
        out = self.run_bridge("check")[1]
        self.assertIn("acme_docs: 書誌に参照日が無い（写しの取得日 2026-01-01）", out)
        self.write("bib.md", BIB.replace("https://acme.example/docs\n", "https://acme.example/docs（参照 2026-02-02）\n"))
        out = self.run_bridge("check")[1]
        self.assertIn("書誌の参照日 2026-02-02 と写しの取得日 2026-01-01 が違う", out)
        self.write("bib.md", BIB.replace("https://acme.example/docs\n", "https://acme.example/docs（参照 2026-01-01）\n"))
        out = self.run_bridge("check")[1]
        self.assertNotIn("参照日", out)

    def test_custom_mark_pattern(self):
        self.write("bridge/bridge.toml", CONFIG + '[manuscript]\nmark_pattern = \'\\[\\^(c\\d+)\\]\'\n')
        self.write("manuscript.md", MANUSCRIPT.replace("〔c001〕", "[^c001]"))
        self.run_bridge("derive")
        code, out = self.run_bridge("check")
        self.assertEqual(code, 0, out)
        self.assertIn("未承認 1", out)

    def _pending_candidates(self):
        """二件の候補（主張・引用でない）を作り、(主張の item, 節の item, {item: cfp}) を返す。"""
        import json
        ya, sec = self._propose()
        n = ya["keys"][0]["passages"][0]["n"]
        drafts = {"format": "cite-bridge-drafts/1", "items": [
            {"item": ya["item"], "kind": "主張", "key": "yamada2002",
             "excerpts": [{"sentences": [n], "from": "音声は", "強さ": "観察", "要約": "音声は状態を理解しにくい。",
                           "言っていないこと": "入力の側の話ではない。"}],
             "理由": "試験", "原文との差": "言い換え", "記入": "AI 2026-10-11"},
            {"item": sec["item"], "kind": "引用でない", "理由": "節の参照"}]}
        self.write("drafts.json", json.dumps(drafts, ensure_ascii=False))
        self.assertEqual(self.run_bridge("propose", "--load", "drafts.json")[0], 0)
        data = json.loads(self.run_bridge("review", "--json")[1])
        return ya["item"], sec["item"], {c["id"]: c["cfp"] for c in data["candidates"]}

    def test_apply_skips_empty_fingerprints(self):
        """指紋が空の件は、どの種類でも書かず SKIP に理由を出す。同じ判断ファイルの他の件は書く。"""
        import json
        self.run_bridge("derive")
        ya, sec, cfp = self._pending_candidates()
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [{"id": "c001", "action": "approve", "note": "", "fingerprint": "", "evidence": c["evidence_fp"]}],
             "candidates": [{"id": ya, "action": "accept", "note": "", "cfp": ""},
                            {"id": sec, "action": "reject", "note": "試験", "cfp": ""}],
             "confirms": [{"id": "doe2020#e2", "fingerprint": ""},
                          {"id": "doe2020#e1", "fingerprint": c["evidence"][0]["summary_fp"]}],
             "source_checks": [{"id": "doe2020#e3", "fingerprint": "", "result": "一致"}]}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)
        self.assertIn(f"SKIP c001: 判断ファイルの fingerprint が空か無い", out)
        self.assertIn(f"SKIP {ya}: 判断ファイルの cfp が空か無い", out)
        self.assertIn(f"SKIP {sec}: 判断ファイルの cfp が空か無い", out)
        self.assertIn("SKIP doe2020#e2: 判断ファイルの fingerprint が空か無い", out)
        self.assertIn("SKIP doe2020#e3: 判断ファイルの fingerprint が空か無い", out)
        self.assertIn("書いた 1 件、書かなかった 5 件", out)
        self.assertIn("承認: 未", self.read("bridge/citations.md"))  # 指紋が空の承認は書かない
        self.assertNotIn("〔c002〕", self.read("manuscript.md"))  # 指紋が空の候補の受け入れは書かない
        self.assertEqual(json.loads(self.read("bridge/candidates/candidates.json"))["items"][sec]["status"], "pending")
        ex = self.read("bridge/excerpts/doe2020.md")
        self.assertEqual(ex.count("要約の確認: tester"), 1)  # 指紋の合う要約の確認は、空の件に挟まれても書く
        self.assertNotIn("原本での確認:", ex)

    def test_apply_skips_missing_keys_and_goes_on(self):
        """鍵の欠けた件（decisions の evidence、candidates の cfp、confirms の id、source_checks の fingerprint）で KeyError にせず、残りを処理する。"""
        import json
        self.run_bridge("derive")
        ya, sec, cfp = self._pending_candidates()
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [{"id": "c001", "action": "approve", "note": "", "fingerprint": c["fingerprint"]}],
             "candidates": [{"id": ya, "action": "accept", "note": "原文どおり"},
                            {"id": sec, "action": "reject", "note": "試験", "cfp": cfp[sec]}],
             "confirms": [{"fingerprint": c["evidence"][0]["summary_fp"]}],
             "source_checks": [{"id": "doe2020#e1", "result": "一致"}]}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)
        self.assertNotIn("KeyError", out)
        self.assertIn("SKIP c001: 判断ファイルの evidence が空か無い", out)
        self.assertIn(f"SKIP {ya}: 判断ファイルの cfp が空か無い", out)
        self.assertIn("SKIP ?: 判断ファイルの id が空か無い", out)
        self.assertIn("SKIP doe2020#e1: 判断ファイルの fingerprint が空か無い", out)
        self.assertIn("書いた 1 件、書かなかった 4 件", out)
        self.assertEqual(json.loads(self.read("bridge/candidates/candidates.json"))["items"][sec]["status"], "rejected")  # 残りの件は書く
        self.assertEqual(json.loads(self.read("bridge/candidates/candidates.json"))["items"][ya]["status"], "pending")
        self.assertIn("承認: 未", self.read("bridge/citations.md"))
        self.assertNotIn("要約の確認:", self.read("bridge/excerpts/doe2020.md"))

    def test_apply_skips_absent_ids_and_goes_on(self):
        """原稿に印の無い ID（印が無い、ブロックが無い）の件は SKIP にし、前後の件を書く。終わらず、applied.json に記録する。"""
        import json
        self.run_bridge("derive")
        self.write("manuscript.md", self.read("manuscript.md") + "\n続きの文〔c003〕。\n")  # c003 は印だけ有り、ブロックは無い
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        ok_fp = {"fingerprint": c["fingerprint"], "evidence": c["evidence_fp"]}
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester",
             "decisions": [
                 {"id": "c001", "action": "approve", "note": "", **ok_fp},
                 {"id": "c009", "action": "approve", "note": "", "fingerprint": "a", "evidence": "b"},  # 印が無い
                 {"id": "c001", "action": "", "remark": "試験の指摘", **ok_fp},
                 {"id": "c003", "action": "approve", "note": "", "fingerprint": "a", "evidence": "b"},  # ブロックが無い
                 {"id": "c009", "action": "", "remark": "原稿に無い", "fingerprint": "a", "evidence": "b"}],
             "candidates": [], "confirms": [], "source_checks": []}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)  # 書かなかった件があるので 1。途中で止まってはいない
        self.assertNotIn("Traceback", out)
        self.assertIn("SKIP c009: 原稿に〔c009〕がちょうど一つ無い（0 箇所）", out)
        self.assertIn("SKIP c003: ", out)
        self.assertIn("c003 のブロックが無い", out)
        self.assertIn("書いた 2 件、書かなかった 3 件", out)
        cit = self.read("bridge/citations.md")
        self.assertIn("承認: tester", cit)  # 前の件は書かれている
        self.assertIn("指摘: 試験の指摘（tester ", cit)  # 後ろの件も書かれている
        log = json.loads(self.read("bridge/applied.json"))["manuscript.md"]["files"][0]
        self.assertEqual((log["written"], log["skipped"]), (2, 3))  # 適用の記録が残る

    def test_apply_skips_absent_entries_of_other_kinds(self):
        """候補の文が原稿から変わった件、抜き書きの無い確認・原本での確認は SKIP にし、他の件を書く。"""
        import json
        self.run_bridge("derive")
        ya, sec, cfp = self._pending_candidates()
        self.write("manuscript.md", self.read("manuscript.md").replace("不利なメディア", "不利な媒体"))
        c = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]
        d = {"format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "decisions": [],
             "candidates": [{"id": ya, "action": "accept", "note": "", "cfp": cfp[ya]}],
             "confirms": [{"id": "doe2020#e9", "fingerprint": "a"},
                          {"id": "doe2020#e1", "fingerprint": c["evidence"][0]["summary_fp"]}],
             "source_checks": [{"id": "doe2020#e9", "fingerprint": "a", "result": "一致"}]}
        self.write("decisions.json", json.dumps(d, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 1, out)
        self.assertNotIn("Traceback", out)
        self.assertIn(f"SKIP {ya}: 原稿のその文が変わった。書かなかった", out)
        self.assertIn("SKIP doe2020#e9: 抜き書き 'doe2020#e9' が無い", out)
        self.assertIn("要約の確認を記録: doe2020#e1 tester", out)  # 前の件が無くても、後ろの件は書く
        self.assertIn("要約の確認: tester", self.read("bridge/excerpts/doe2020.md"))
        self.assertIn("書いた 1 件、書かなかった 3 件", out)
        self.assertTrue((self.dir / "bridge/applied.json").exists())  # 途中で止まらず、適用の記録が残る
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertIn("適用済み", out)  # 同じファイルの再適用は断る（記録が効いている）

    def test_approve_and_confirm_absent_ids_still_exit_1(self):
        """approve と confirm のコマンドは、原稿に無い ID を理由つきで出し、終了コード 1 で終わる（今と同じ）。"""
        self.run_bridge("derive")
        self.write("manuscript.md", self.read("manuscript.md") + "\n続きの文〔c003〕。\n")
        code, out = self.run_bridge("approve", "c009", "--by", "tester")
        self.assertEqual(code, 1, out)
        self.assertIn("原稿に〔c009〕がちょうど一つ無い（0 箇所）", out)
        code, out = self.run_bridge("approve", "c003", "--by", "tester")
        self.assertEqual(code, 1, out)
        self.assertIn("c003 のブロックが無い", out)
        code, out = self.run_bridge("confirm", "doe2020#e9", "--by", "tester")
        self.assertEqual(code, 1, out)
        self.assertIn("抜き書き 'doe2020#e9' が無い", out)
        self.assertNotIn("承認: tester", self.read("bridge/citations.md"))


if __name__ == "__main__":
    unittest.main()
