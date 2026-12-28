# -*- coding: utf-8 -*-
"""review の JSON（cite-bridge-review/1、SPEC §5.2）の形の試験（C82）。

実行:  python -m pytest -q tests/test_review_json.py
"""
import json
import re
import unittest
from pathlib import Path

import test_bridge as tb
import test_spec

ROOT = tb.BRIDGE.parent
CITATION = {"id", "state", "sentence", "fingerprint", "evidence_fp", "errors", "notes", "evidence"}
EVIDENCE = {"id", "verbatim", "searched_terms", "strength", "summary", "not_said", "secondary", "translation",
            "alternate_location", "evidence_kind", "written_by", "source_check", "summary_checked", "check_ok",
            "verbatim_fp", "summary_fp"}
LISTS = {"err": "errors", "note": "notes"}


def codes_in_check():
    """check.py が引用のブロックに付けるコードと、その並び。"""
    src = (ROOT / "cite_bridge/check.py").read_text(encoding="utf-8")
    return {(code, LISTS[fn]) for fn, code in re.findall(r'\b(err|note)\("(\w+)",', src)}


def codes_in_spec(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    section = text[text.index("### 5.2 "):text.index("\n## 6. ")]
    return {(c, k) for c, k in re.findall(r"^\| `(\w+)` \| (errors|notes) \|", section, re.M)}


class SpecTest(unittest.TestCase):
    def test_codes_in_the_spec_are_the_codes_of_check(self):
        self.assertTrue(codes_in_check())
        self.assertEqual(codes_in_spec("SPEC.md"), codes_in_check())
        self.assertEqual(codes_in_spec("SPEC.en.md"), codes_in_check())

    def test_example_in_the_spec_has_the_frozen_fields(self):
        ex = json.loads(re.search(r"```json\n(.*?)\n```", test_spec.section("### 5.2"), re.S).group(1))
        self.assertEqual(set(ex), {"format", "manuscript", "citations"})
        self.assertEqual(set(ex["citations"][0]), CITATION)
        self.assertEqual(set(ex["citations"][0]["evidence"][0]), EVIDENCE)

    def test_example_file(self):
        doc = json.loads((ROOT / "spec/review.example.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["format"], "cite-bridge-review/1")
        c001, c002 = doc["citations"]
        for it in (c001, c002):
            self.assertLessEqual(CITATION, set(it))
            for name in ("errors", "notes"):
                for x in it[name]:
                    self.assertEqual(set(x), {"code", "text"})
                    self.assertIn((x["code"], name), codes_in_spec("SPEC.md"))
        self.assertLessEqual(EVIDENCE, set(c001["evidence"][0]))
        self.assertIn("unapproved", [x["code"] for x in c001["notes"]])
        self.assertEqual([x["code"] for x in c002["errors"]], ["pointer_source_unknown"])
        self.assertEqual(c002["evidence_fp"], "")
        self.assertEqual(c002["evidence"], [])


class OutputTest(unittest.TestCase):
    # 補助だけを借りる（tb.BridgeTest を継ぐと、その試験も重ねて走るため）
    setUp = tb.BridgeTest.setUp
    tearDown = tb.BridgeTest.tearDown
    run_bridge = tb.BridgeTest.run_bridge
    write = tb.BridgeTest.write
    clean_env = staticmethod(tb.BridgeTest.clean_env)

    def test_issues_have_codes_and_the_text_of_check(self):
        self.write("manuscript.md", tb.MANUSCRIPT + "\nほかの研究もある（佐藤, 2001）〔c002〕。\n")
        self.write("bridge/citations.md", tb.CITATIONS + "\n## c002\n種類: 指示\n文献: sato2001\n")
        self.run_bridge("derive")
        check = self.run_bridge("check")[1].splitlines()
        doc = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual(doc["format"], "cite-bridge-review/1")
        c001, c002 = doc["citations"]
        self.assertLessEqual(CITATION, set(c001))
        self.assertLessEqual(EVIDENCE, set(c001["evidence"][0]))
        self.assertIn("unapproved", [x["code"] for x in c001["notes"]])
        self.assertEqual([x["code"] for x in c002["errors"]], ["pointer_source_unknown"])
        self.assertEqual(c002["evidence_fp"], "")
        self.assertEqual(c002["evidence"], [])
        for it in (c001, c002):
            for x in it["errors"]:
                self.assertIn("ERROR " + x["text"], check)
            for x in it["notes"]:
                self.assertIn("NOTE  " + x["text"], check)
        # md と承認の HTML は、コードの付く前と同じに文を出す
        self.assertIn("- 整合の崩れ: " + c002["errors"][0]["text"], self.run_bridge("review", "--all")[1])

    def test_pointer_citation_has_empty_evidence_and_fp(self):
        """指示の引用は抜き書き欄が誤って付いていても evidence・evidence_fp を空にする。"""
        self.write("manuscript.md", tb.MANUSCRIPT + "\nほかの研究もある（山田, 2002）〔c002〕。\n")
        self.write("bridge/citations.md", tb.CITATIONS + "\n## c002\n種類: 指示\n文献: yamada2002\n抜き書き: doe2020#e1\n")
        self.run_bridge("derive")
        doc = json.loads(self.run_bridge("review", "--json", "--all")[1])
        c002 = next(it for it in doc["citations"] if it["id"] == "c002")
        self.assertEqual(c002["state"], "指示")
        self.assertEqual(c002["evidence_fp"], "")
        self.assertEqual(c002["evidence"], [])

    def test_invalid_kind_appears_in_default_review(self):
        """種類が語彙外の引用は既定の review から落ちず、state は未承認・errors に invalid_kind が付く。"""
        self.write("bridge/citations.md", tb.CITATIONS.replace("種類: 主張", "種類: メモ"))
        self.run_bridge("derive")
        doc = json.loads(self.run_bridge("review", "--json")[1])
        self.assertEqual([it["id"] for it in doc["citations"]], ["c001"])
        c001 = doc["citations"][0]
        self.assertEqual(c001["state"], "未承認")
        self.assertIn("invalid_kind", [x["code"] for x in c001["errors"]])
        self.assertEqual(c001["evidence_fp"], "")
        self.assertEqual([e["id"] for e in c001["evidence"]], ["doe2020#e1"])

    def test_invalid_kind_has_a_card_without_decision_inputs(self):
        """承認の HTML は、種類が不正な引用をエラーと根拠のカードにし、判断の入力を置かない。確認待ちの数とカードが合う（C84）。"""
        self.write("bridge/citations.md", tb.CITATIONS.replace("種類: 主張", "種類: メモ"))
        self.run_bridge("derive")
        code, out = self.run_bridge("review", "--html", "-o", "r.html")
        self.assertEqual(code, 0, out)
        html = (self.dir / "r.html").read_text(encoding="utf-8")
        self.assertIn("確認待ち 1 件", html)
        card = re.search(r'<section class="card s-miss" id="c001" data-done="0">.*?</section>', html, re.S).group(0)
        self.assertIn("整合の崩れ：種類は 指示 か 主張", card)
        self.assertIn('data-confirm="doe2020#e1"', card)
        for name in ('class="decide"', "data-note", "data-remark"):
            self.assertNotIn(name, card)
        data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data["citations"], [])  # 判断の対象には入れない
        self.assertIn("doe2020#e1", data["orphans"])  # 要約の確認の指紋は引ける

    def test_claim_without_excerpts_can_be_sent_back(self):
        """抜き書きの無い主張も根拠の指紋を持ち、判断ファイルとコマンドの差し戻しが「差し戻し」になる（C84）。"""
        no_excerpt = tb.CITATIONS.replace("抜き書き: doe2020#e1\n", "")

        def c001():
            return json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]

        self.write("bridge/citations.md", no_excerpt)
        self.run_bridge("derive")
        before = c001()
        self.assertTrue(before["evidence_fp"])
        self.write("decisions.json", json.dumps({
            "format": "cite-bridge-decisions/1", "manuscript": "manuscript.md", "by": "tester", "saved": "2026-01-02T00:00:00",
            "decisions": [{"id": "c001", "action": "send_back", "note": "根拠が無い",
                           "fingerprint": before["fingerprint"], "evidence": before["evidence_fp"]}]}, ensure_ascii=False))
        code, out = self.run_bridge("apply", "decisions.json")
        self.assertEqual(code, 0, out)
        self.assertEqual(c001()["state"], "差し戻し")

        self.write("bridge/citations.md", no_excerpt)
        code, out = self.run_bridge("approve", "c001", "--by", "tester", "--send-back", "--note", "根拠が無い")
        self.assertEqual(code, 0, out)
        self.assertEqual(c001()["state"], "差し戻し")

    def test_duplicate_block_issues_do_not_bleed_across_blocks(self):
        """同じ ID のブロックが重複したとき、各ブロックにはそのブロックの指摘だけが付く。"""
        dup = tb.CITATIONS + "\n## c001\n種類: 主張\n抜き書き: doe2020#e1\n理由: 二つ目\n原文との差: 未知\n記入: test\n承認: 未\n"
        self.write("bridge/citations.md", dup)
        self.run_bridge("derive")
        doc = json.loads(self.run_bridge("review", "--json", "--all")[1])
        self.assertEqual(len(doc["citations"]), 2)
        first, second = doc["citations"]
        self.assertEqual([x["code"] for x in first["errors"]], [])
        self.assertNotIn("duplicate_block_id", [x["code"] for x in first["notes"]])
        self.assertIn("invalid_diff", [x["code"] for x in second["errors"]])
        self.assertIn("duplicate_block_id", [x["code"] for x in second["notes"]])


if __name__ == "__main__":
    unittest.main()
