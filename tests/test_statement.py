# -*- coding: utf-8 -*-
"""論文に書く文（publish の出力。C85）の試験。一時フォルダに小さな一式を作って動かす。

実行:  python -m pytest -q tests/test_statement.py
"""
import json
import re
import unittest

import test_bridge as tb
import test_scope  # ScopeTest を名前で取り込むと、その試験が重ねて走る

PLACE = "<公開物の DOI か URL>"


class StatementTest(unittest.TestCase):
    setUp = tb.BridgeTest.setUp
    tearDown = tb.BridgeTest.tearDown
    clean_env = staticmethod(tb.BridgeTest.clean_env)
    run_bridge = tb.BridgeTest.run_bridge
    read = tb.BridgeTest.read
    write = tb.BridgeTest.write
    prepare = test_scope.ScopeTest.prepare
    record = staticmethod(test_scope.ScopeTest.record)
    checkpoint = test_scope.ScopeTest.checkpoint

    def statement(self):
        """公開物を書き、(公開物, 論文に書く文) を返す。"""
        self.checkpoint()
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertEqual(code, 0, out)
        lines = [s.strip() for s in out.splitlines() if s.strip().startswith("この論文の引用の一部について")]
        self.assertEqual(len(lines), 1, out)
        return json.loads(self.read("pub/publication.json")), lines[0]

    def numbers(self, text):
        """文の「本文の出典」から後の件数を、並んだ順に返す。"""
        return [int(n) for n in re.findall(r"(\d+) 件", text[text.index("本文の出典"):])]

    def test_values_are_those_of_the_package(self):
        self.prepare(pointers=(0,))
        doc, text = self.statement()
        cov = doc["records"]["coverage"]
        self.assertEqual(self.numbers(text), [cov[k] for k in ("total", "content_checked", "source_only", "unmarked")])
        self.assertEqual(self.numbers(text), [4, 1, 1, 2])
        self.assertIn(f"cite-bridge {doc['tool']['version']} の公開物", text)
        self.assertIn(f"（置き場所 {PLACE}、ID {doc['id']}）", text)
        self.assertNotIn("引用でないと除いた", text)
        self.assertIn("根拠と突き合わせた記録を、", text)
        self.assertIn("内容を、著者が用意した根拠（原典から写した逐語か、原典で語を探した結果）と突き合わせたのは 1 件", text)
        self.assertIn(f"https://github.com/hiatamaworkshop/cite-bridge/blob/v{doc['tool']['version']}/SPEC.md", text)
        self.assertIn("§12 と §4", text)
        for word in ("保証", "%", "％", "割合"):
            self.assertNotIn(word, text)

    def test_excluded_is_written_only_when_present(self):
        self.prepare(pointers=(0,), excluded=(1,))
        doc, text = self.statement()
        self.assertIn("引用でないと除いたのは 1 件", text)
        total, *parts = self.numbers(text)
        self.assertEqual(parts, [doc["records"]["coverage"][k] for k in ("content_checked", "source_only", "excluded", "unmarked")])
        self.assertEqual(total, sum(parts))

    def test_zero_is_written(self):
        self.prepare(pointers=(0, 1, 2))
        self.assertEqual(self.numbers(self.statement()[1]), [4, 1, 3, 0])

    def test_package_has_no_new_keys(self):
        """文は出力だけに書き、公開物の鍵は spec/ の例と同じである。"""
        self.prepare(pointers=(0,))
        doc, _ = self.statement()
        example = json.loads((tb.BRIDGE.parent / "spec/publication.boundaries.example.json").read_text(encoding="utf-8"))

        def shape(d):
            c, r = d["content"], d["records"]
            parts = {"top": d, "spec": d["spec"], "tool": d["tool"], "vocabulary": d["vocabulary"], "publication": d["publication"],
                     "content": c, "manuscript": c["manuscript"], "records": r, "coverage": r["coverage"], "decided_by": r["decided_by"],
                     "source": c["sources"][0], "excerpt": c["excerpts"][0], "derived": c["excerpts"][0]["derived"],
                     "citation": c["citations"][0], "approval": r["approvals"][0], "summary_check": r["summary_checks"][0]}
            return {k: list(v) for k, v in parts.items()}
        self.assertEqual(shape(doc), shape(example))
        self.assertNotIn(PLACE, self.read("pub/publication.json"))


if __name__ == "__main__":
    unittest.main()
