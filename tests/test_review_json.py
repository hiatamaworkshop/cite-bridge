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
        for it in (c001, c002):
            for x in it["errors"]:
                self.assertIn("ERROR " + x["text"], check)
            for x in it["notes"]:
                self.assertIn("NOTE  " + x["text"], check)
        # md と承認の HTML は、コードの付く前と同じに文を出す
        self.assertIn("- 整合の崩れ: " + c002["errors"][0]["text"], self.run_bridge("review", "--all")[1])


if __name__ == "__main__":
    unittest.main()
