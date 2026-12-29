# -*- coding: utf-8 -*-
"""受け持った範囲の数（マニフェストと公開物の coverage。SPEC §8、0.16.0、C86）の試験。一時フォルダに小さな一式を作って動かす。

実行:  python -m pytest -q tests/test_scope.py
"""
import json
import sys
import unittest

import test_bridge as tb
from test_publish import APPROVERS, PUBLICATION

sys.path.insert(0, str(tb.BRIDGE.parent))
from cite_bridge.manuscript import fingerprint  # noqa: E402

SENTENCES = ("音声は不利だとされてきた（山田, 2002）{}。", "別の実験でも同じ結果である（Doe, 2020）{}。", "機能は公開されている（Acme, 2026）{}。")
KEYS = ("yamada2002", "doe2020", "acme_docs")
NEW_KEYS = {"total", "content_checked", "source_only", "counted", "has_uncovered", "declared_total", "method"}


class ScopeTest(unittest.TestCase):
    setUp = tb.BridgeTest.setUp
    tearDown = tb.BridgeTest.tearDown
    clean_env = staticmethod(tb.BridgeTest.clean_env)
    run_bridge = tb.BridgeTest.run_bridge
    read = tb.BridgeTest.read
    write = tb.BridgeTest.write

    def prepare(self, pointers=(), excluded=(), coverage="", edit=lambda s: s):
        """出典 4 件の原稿を作る。1 件目は主張。pointers は指示にする文、excluded は引用でないとする文の番号（0〜2）。"""
        body, blocks = "\n", ""
        for i, s in enumerate(SENTENCES):
            body += s.format(f"〔c00{i + 2}〕" if i in pointers else "") + "\n\n"
            if i in pointers:
                blocks += f"\n## c00{i + 2}\n種類: 指示\n文献: {KEYS[i]}\n"
        self.write("manuscript.md", edit(tb.MANUSCRIPT + body))
        self.write("bridge/citations.md", tb.CITATIONS + blocks)
        self.write("bridge/bridge.toml", tb.CONFIG + APPROVERS + PUBLICATION + coverage)
        self.write("bridge/excluded.json", json.dumps([self.record(SENTENCES[i].format("")) for i in excluded], ensure_ascii=False))
        for args in (("derive",), ("approve", "c001", "--by", "tester"), ("confirm", "doe2020#e1", "--by", "tester")):
            code, out = self.run_bridge(*args)
            self.assertEqual(code, 0, out)

    @staticmethod
    def record(sentence):
        return {"item": "x", "paren": sentence[sentence.index("（"):sentence.index("）") + 1], "nth": 0, "part": None,
                "fingerprint": fingerprint(sentence)}

    def checkpoint(self):
        code, out = self.run_bridge("checkpoint", "--by", "tester")
        self.assertEqual(code, 0, out)
        path = next((self.dir / "bridge/checkpoints").glob("*.json"))
        return path, json.loads(path.read_text(encoding="utf-8"))

    def scope(self):
        """マニフェストと公開物を書き、同じ coverage を持つことと足し算を確かめて、(coverage, publish の出力) を返す。"""
        _, manifest = self.checkpoint()
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertEqual(code, 0, out)
        cov = json.loads(self.read("pub/publication.json"))["records"]["coverage"]
        self.assertEqual(cov, manifest["coverage"])
        self.assertLessEqual(NEW_KEYS, set(cov))
        self.assertEqual(cov["total"], cov["content_checked"] + cov["source_only"] + cov["excluded"] + cov["unmarked"])
        return cov, out

    @staticmethod
    def parts(cov):
        return [cov[k] for k in ("total", "content_checked", "source_only", "excluded", "unmarked", "has_uncovered")]

    def test_four_parts_add_up(self):
        self.prepare(pointers=(0,), excluded=(1,))
        cov, out = self.scope()
        self.assertEqual(self.parts(cov), [4, 1, 1, 1, 1, True])
        self.assertEqual((cov["counted"], cov["method"]["default"], cov["declared_total"]), (True, True, None))
        self.assertIn("4 件 = 内容を根拠と突き合わせたもの 1 + 文献の存在だけ 1 + 引用でないと判断したもの 1 + 受け持っていないもの 1", out)
        self.assertIn("のうち、印のあるもの 2（主張 1、指示 1）、印の無いもの 1、引用でないと判断したもの 1", self.run_bridge("check")[1])

    def test_only_one_marked(self):  # 事例 A1
        self.prepare()
        self.assertEqual(self.parts(self.scope()[0]), [4, 1, 0, 0, 3, True])

    def test_rest_as_pointers(self):  # 事例 B1
        self.prepare(pointers=(0, 1, 2))
        self.assertEqual(self.parts(self.scope()[0]), [4, 1, 3, 0, 0, False])

    def test_narrowed_pattern_is_shown(self):  # 事例 B2
        pattern = "（Doe, 2020）(?=〔)"
        self.prepare(coverage=f"[coverage]\npattern = '{pattern}'\n")
        cov, _ = self.scope()
        self.assertEqual(self.parts(cov), [1, 1, 0, 0, 0, False])
        self.assertEqual((cov["method"]["pattern"], cov["method"]["default"]), (pattern, False))

    def test_rest_as_not_citations(self):  # 事例 B3
        self.prepare(excluded=(0, 1, 2))
        self.assertEqual(self.parts(self.scope()[0]), [4, 1, 0, 3, 0, False])

    def test_uncounted_manuscript_stops(self):  # 事例 C1
        styles = {"[1]": r"\[\d+\]", "[@doe2020]": r"\[@\w+\]"}
        for style, pattern in styles.items():
            with self.subTest(style=style):
                def edit(s):
                    for old in ("（Doe, 2020）", "（山田, 2002）", "（Acme, 2026）"):
                        s = s.replace(old, style)
                    return s
                self.prepare(edit=edit)
                code, out = self.run_bridge("check", "--strict")
                self.assertEqual(code, 1, out)
                self.assertIn("引用の全体を数えられていない", out)
                self.write("bridge/bridge.toml", tb.CONFIG + APPROVERS + PUBLICATION + f"[coverage]\npattern = '{pattern}'\n")
                code, out = self.run_bridge("check", "--strict")
                self.assertEqual(code, 0, out)
                self.assertIn("網羅: 原稿の出典らしきもの 4（", out)

    def test_year_paren_does_not_hide_an_uncounted_manuscript(self):
        def edit(s):
            for old in ("（Doe, 2020）", "（山田, 2002）", "（Acme, 2026）"):
                s = s.replace(old, "[1]")
            return s + "改訂版（第2版, 2020）がある。\n"
        self.prepare(edit=edit)
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 1, out)
        self.assertIn("引用の全体を数えられていない", out)
        self.assertIn("網羅: 原稿の出典らしきもの 1（", out)

    def test_uncounted_values(self):
        from cite_bridge.manuscript import coverage_counts
        blocks = [{"id": "c001", "fields": {"種類": "主張", "抜き書き": "doe2020#e1"}}]
        cov = coverage_counts("番号の引用 [1]〔c001〕。", {}, blocks)
        self.assertEqual((cov["total"], cov["counted"], cov["has_uncovered"]), (0, False, None))
        # 引用でない年の括弧があっても、印のある文に出典が無ければ数えられていない（C92）
        cov = coverage_counts("番号の引用 [1]〔c001〕。改訂版（第2版, 2020）がある。", {}, blocks)
        self.assertEqual((cov["total"], cov["in_marked_sentences"], cov["counted"], cov["has_uncovered"]), (1, 0, False, None))
        cov = coverage_counts("引用の無い文。", {}, [])
        self.assertEqual((cov["total"], cov["counted"], cov["has_uncovered"]), (0, True, False))

    def test_no_marks_no_note(self):
        self.write("manuscript.md", "# 本文\n\n引用の無い文。\n")
        self.write("bridge/citations.md", "# 引用\n対象: manuscript.md\n")
        self.run_bridge("derive")
        code, out = self.run_bridge("check", "--strict")
        self.assertEqual(code, 0, out)
        self.assertNotIn("数えられていない", out)

    def test_stale_exclusion_is_not_counted(self):
        self.prepare(excluded=(0,))
        records = json.loads(self.read("bridge/excluded.json")) + [self.record("原稿から消えた文（佐藤, 1999）。")]
        self.write("bridge/excluded.json", json.dumps(records, ensure_ascii=False))
        self.assertEqual(self.parts(self.scope()[0]), [4, 1, 0, 1, 2, True])

    def test_declared_total(self):
        self.prepare(coverage="[coverage]\ndeclared_total = 7\n")
        cov, out = self.scope()
        self.assertEqual((cov["declared_total"], cov["total"]), (7, 4))
        self.assertIn("著者が数えた全体 7", out)
        for bad in ("-1", '"7"', "true", "1.5"):
            self.write("bridge/bridge.toml", tb.CONFIG + f"[coverage]\ndeclared_total = {bad}\n")
            code, out = self.run_bridge("check")
            self.assertNotEqual(code, 0, bad)
            self.assertIn("declared_total は 0 以上の整数", out)

    def test_publish_from_older_manifest(self):
        self.prepare(pointers=(0,))
        path, manifest = self.checkpoint()
        for k in NEW_KEYS:
            del manifest["coverage"][k]
        path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.parts(json.loads(self.read("pub/publication.json"))["records"]["coverage"]), [4, 1, 1, 0, 2, True])


if __name__ == "__main__":
    unittest.main()
