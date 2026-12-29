# -*- coding: utf-8 -*-
"""適合試験のファイル（spec/、C58）が、SPEC の例と食い違わないかの試験。

spec/vectors.json は SPEC.md の §4 と §12.2 の例の写しで、spec/publication*.example.json は公開物の例である
（最小の例と、境界の例二つ。C62）。別の実装（読む側の道具）は、これらを通せば SPEC に合うと言える。ここでは、
ファイルが SPEC と同じであることと、例が SPEC の文だけに従った計算（実装の関数を使わない）で計算し直せることを確かめる。

実行:  python -m pytest -q tests/test_vectors.py
"""
import hashlib
import json
import re
import unittest

import test_bridge as tb
import test_spec
from test_publish import jcs, sha1_8, ws

SPEC_DIR = tb.BRIDGE.parent / "spec"


def load(name):
    return json.loads((SPEC_DIR / name).read_text(encoding="utf-8"))


def spec_block(prefix):
    return json.loads(re.search(r"```json\n(.*?)\n```", test_spec.section(prefix), re.S).group(1))


class VectorsTest(unittest.TestCase):
    def setUp(self):
        self.v = load("vectors.json")

    def test_same_as_the_examples_in_the_spec(self):
        """SPEC の例を直したら、spec/vectors.json も直す（直すまでここが落ちる）。"""
        self.assertEqual(self.v["fingerprints"], spec_block("## 4."))
        self.assertEqual(self.v["publication"], spec_block("### 12.2"))
        self.assertEqual(list(self.v), ["about", "fingerprint", "identity", "whitespace", "fingerprints", "publication"])

    def test_names_of_the_definitions(self):
        from cite_bridge import publish
        self.assertEqual({"fingerprint": self.v["fingerprint"], "identity": self.v["identity"]}, publish.SPEC)

    def test_whitespace_is_the_29_characters_of_the_spec(self):
        chars = [chr(int(h, 16)) for h in self.v["whitespace"]]
        self.assertEqual(chars, test_spec.SPEC_WHITESPACE)
        self.assertEqual(len(set(chars)), 29)
        self.assertTrue(all(re.fullmatch(r"[0-9A-F]{4}", h) for h in self.v["whitespace"]))

    def test_every_vector_can_be_recomputed_from_the_file_alone(self):
        """ファイルの空白の一覧だけを使って、すべての例を計算し直せる。"""
        white = {chr(int(h, 16)) for h in self.v["whitespace"]}
        for v in self.v["fingerprints"]:
            self.assertEqual("".join(c for c in test_spec.spec_string(v) if c not in white or c in "\t\n"), v["string"])
            self.assertEqual(hashlib.sha1(v["string"].encode("utf-8")).hexdigest()[:8], v["fingerprint"], v)
        by = {v["kind"]: v for v in self.v["publication"]}
        self.assertEqual("sha256-" + hashlib.sha256(jcs(by["identity"]["object"]).encode("utf-8")).hexdigest(), by["identity"]["id"])
        self.assertEqual(hashlib.sha256("".join(c for c in by["verbatim_sha256"]["verbatim"] if c not in white).encode("utf-8")).hexdigest(),
                         by["verbatim_sha256"]["sha256"])


EXAMPLES = ("publication.example.json", "publication.boundaries.example.json", "publication.hidden.example.json")
VERBATIM = "Participants completed the task in 12 seconds on average."  # tests/test_bridge.py の EXCERPTS の e1

# cite-bridge-publication/2 の鍵（SPEC §12.1、§8）。消すか名前を変えるなら番号を上げる（§12.6）
KEYS_OF_2 = {
    "content": "manuscript sources excerpts citations", "manuscript": "title file", "file": "path sha256",
    "sources": "key entry doi url accessed retrieved grade file verbatim_published",
    "excerpts": "id verbatim verbatim_fingerprint verbatim_sha256 searched_terms strength summary not_said secondary_source translation "
                "alternate_location evidence_kind written_by summary_fingerprint derived",
    "derived": "match location section_kind human_check hits part_of_sentence",
    "citations": "id kind sentence sentence_fingerprint excerpts source reason interpretation human_reading human_reading_by diff not_quotes "
                 "written_by evidence_fingerprint section",
    "records": "approvals summary_checks source_checks decided_by coverage classifier",
    "approvals": "citation by kind family date note sentence_fingerprint evidence_fingerprint",
    "summary_checks": "excerpt by kind family date summary_fingerprint",
    "source_checks": "excerpt by kind family date result page note verbatim_fingerprint",
    "coverage": "spans in_marked_sentences unmarked parens excluded total content_checked source_only counted has_uncovered declared_total method",
    "method": "pattern repeat_pattern default",
    "publication": "published_by published_at license reference checkpoint replaces people files"}


def excerpt_text(e):
    """指紋の元になる逐語（不在の抜き書きでは探した語）。逐語を外した抜き書きは公開物だけでは分からないので None。"""
    return e["searched_terms"] or e["verbatim"]


class PublicationExampleTest(unittest.TestCase):
    """公開物の例すべて（最小の例と境界の例）に当たる、SPEC の文だけに従った計算。"""

    def setUp(self):
        self.docs = {name: load(name) for name in EXAMPLES}

    def each(self):
        for name, doc in self.docs.items():
            with self.subTest(name):
                yield doc

    def test_id_follows_the_written_rule(self):
        for doc in self.each():
            core = {k: doc[k] for k in ("format", "spec", "content", "records")}
            self.assertEqual(doc["id"], "sha256-" + hashlib.sha256(jcs(core).encode("utf-8")).hexdigest())
            self.assertEqual(doc["format"], "cite-bridge-publication/2")
        self.assertEqual(len({d["id"] for d in self.docs.values()}), len(EXAMPLES))

    def test_fingerprints_follow_spec_section_4(self):
        """逐語を外した抜き書きは、逐語の指紋・要約の指紋・それを根拠に持つ引用の根拠の指紋を、公開物だけでは計算し直せない（§12.3）。"""
        for doc in self.each():
            ex = {e["id"]: e for e in doc["content"]["excerpts"]}
            self.assertTrue(ex)
            for e in ex.values():
                text = excerpt_text(e)
                if text is None:
                    self.assertRegex(e["verbatim_sha256"], r"^[0-9a-f]{64}$")
                    continue
                self.assertEqual(e["verbatim_fingerprint"], sha1_8(ws(text)))
                self.assertEqual(e["verbatim_sha256"], hashlib.sha256(ws(e["verbatim"]).encode("utf-8")).hexdigest() if e["verbatim"] else None)
                s = "\n".join(ws(x) for x in (text, e["strength"], e["summary"], e["not_said"]))
                for name, key in (("孫引き", "secondary_source"), ("訳", "translation")):
                    s += f"\n{name}\t{ws(e[key])}" if e[key] else ""
                s += f"\n根拠の種類\t{e['evidence_kind']}" if e["evidence_kind"] != "文" else ""
                self.assertEqual(e["summary_fingerprint"], sha1_8(s))
            for c in doc["content"]["citations"]:
                self.assertEqual(c["sentence_fingerprint"], sha1_8(ws(c["sentence"])))
                if c["excerpts"] and all(excerpt_text(ex[i]) is not None for i in c["excerpts"]):
                    s = "\n".join(f"{i}\t{ws(excerpt_text(ex[i]))}" for i in sorted(c["excerpts"]))
                    s += f"\n人の読み\t{ws(c['human_reading'])}" if c["human_reading"] else ""
                    self.assertEqual(c["evidence_fingerprint"], sha1_8(s))

    def test_records_match_the_content(self):
        """各記録の指紋が、中身の今の指紋と合う。承認の内訳が、並んだ承認と合う（SPEC §12.5）。"""
        for doc in self.each():
            c, r = doc["content"], doc["records"]
            cit = {x["id"]: x for x in c["citations"]}
            ex = {x["id"]: x for x in c["excerpts"]}
            for a in r["approvals"]:
                self.assertEqual((a["sentence_fingerprint"], a["evidence_fingerprint"]),
                                 (cit[a["citation"]]["sentence_fingerprint"], cit[a["citation"]]["evidence_fingerprint"]))
            for x in r["summary_checks"]:
                self.assertEqual(x["summary_fingerprint"], ex[x["excerpt"]]["summary_fingerprint"])
            for x in r["source_checks"]:
                self.assertEqual(x["verbatim_fingerprint"], ex[x["excerpt"]]["verbatim_fingerprint"])
            counted = {}
            for a in r["approvals"]:
                key = a["kind"] if a["kind"] != "model" or not a["family"] else f"model:{a['family']}"
                counted[key] = counted.get(key, 0) + 1
            self.assertEqual(counted, r["decided_by"]["approvals"]["counted"])

    def test_coverage_adds_up(self):
        """受け持った範囲の数の足し算（SPEC §8、C86）。"""
        for d in self.each():
            c = d["records"]["coverage"]
            self.assertEqual(c["total"], c["content_checked"] + c["source_only"] + c["excluded"] + c["unmarked"])
            self.assertEqual((c["counted"], c["has_uncovered"]), (True, c["unmarked"] > 0))

    def test_keys_are_in_the_spec_and_the_examples_are_clean(self):
        documented = set(re.findall(r'"(\w+)":', test_spec.section("### 12.1")))
        for d in self.each():
            seen = set(d) | set(d["tool"]) | set(d["spec"]) | set(d["vocabulary"]) | set(d["content"]) | set(d["records"]) | set(d["publication"])
            for name in ("sources", "excerpts", "citations"):
                for item in d["content"][name]:
                    seen |= set(item)
            for name in ("approvals", "summary_checks", "source_checks"):
                for item in d["records"][name]:
                    seen |= set(item)
            self.assertEqual(seen - documented, set())
            self.assertEqual(d["content"]["sources"][0]["doi"], "10.9999/jt.2020.001")  # DOI は小文字の形（SPEC §12.1）
            # 例は元のファイルを添えず、作った手元の状態を持たない
            self.assertTrue(all(not rec["included"] for rec in d["publication"]["files"].values()))
            self.assertEqual((d["tool"]["commit"], d["tool"]["dirty"]), (None, False))

    def test_no_key_of_format_2_disappears(self):
        """鍵を消すか名前を変えるなら、形式名の番号を上げる（SPEC §12.6、C91）。足した鍵は、この一覧に足す。"""
        for d in self.each():
            groups = {"content": d["content"], "manuscript": d["content"]["manuscript"], "sources": d["content"]["sources"][0],
                      "file": d["content"]["manuscript"]["file"], "excerpts": d["content"]["excerpts"][0],
                      "derived": d["content"]["excerpts"][0]["derived"], "citations": d["content"]["citations"][0], "records": d["records"],
                      "approvals": d["records"]["approvals"][0], "summary_checks": d["records"]["summary_checks"][0],
                      "source_checks": d["records"]["source_checks"][0], "coverage": d["records"]["coverage"],
                      "method": d["records"]["coverage"]["method"], "publication": d["publication"]}
            self.assertEqual(set(groups), set(KEYS_OF_2))
            for name, value in groups.items():
                self.assertEqual(sorted(value), sorted(KEYS_OF_2[name].split()), name)

    def test_unknown_keys_are_part_of_the_id(self):
        """読む側は、知らない鍵も含めて ID を計算する（SPEC §12.6）。"""
        from cite_bridge import publish
        for d in self.each():
            d["content"]["later_key"] = "x"
            core = {k: d[k] for k in ("format", "spec", "content", "records")}
            again = "sha256-" + hashlib.sha256(jcs(core).encode("utf-8")).hexdigest()
            self.assertNotEqual(again, d["id"])
            self.assertEqual(again, publish.publication_id(d))

    # ---- 最小の例

    def test_minimal_example_has_one_of_each_record(self):
        r = self.docs["publication.example.json"]["records"]
        self.assertEqual([len(r[k]) for k in ("approvals", "summary_checks", "source_checks")], [1, 1, 1])  # 三つの種類の記録を一つずつ持つ
        self.assertEqual(r["approvals"][0]["by"], "tester")

    # ---- 境界の例 1（names = "show"。C62）

    def test_boundaries_withheld_verbatim(self):
        """逐語を外した抜き書き（§12.3）。逐語は null で、全体の SHA-256 は持つ。読み手は原本から写した文字列でこれを確かめる。"""
        doc = self.docs["publication.boundaries.example.json"]
        e1 = doc["content"]["excerpts"][0]
        self.assertEqual((e1["id"], e1["verbatim"], e1["searched_terms"]), ("doe2020#e1", None, ""))
        self.assertEqual(e1["verbatim_sha256"], hashlib.sha256(ws(VERBATIM).encode("utf-8")).hexdigest())
        self.assertEqual(e1["verbatim_fingerprint"], sha1_8(ws(VERBATIM)))  # 逐語を知っている者だけが計算し直せる
        self.assertTrue(e1["derived"]["location"] and e1["summary"] and e1["not_said"])  # 書き手の文と所在は出す
        self.assertEqual(e1["alternate_location"], "訳書 p.5")
        self.assertEqual({s["key"]: s["verbatim_published"] for s in doc["content"]["sources"]}, {"doe2020": False, "yamada2002": True})

    def test_boundaries_absent_excerpts(self):
        """不在の抜き書き（§2.1、§12.1）。逐語と逐語の SHA-256 は null、探した語は出す。当たりのある一件は derived.hits を持つ。"""
        doc = self.docs["publication.boundaries.example.json"]
        e4, e5 = doc["content"]["excerpts"][1:]
        for e, terms in ((e4, "latency、遅延、レイテンシ"), (e5, "noise、雑音")):
            self.assertEqual((e["verbatim"], e["verbatim_sha256"], e["searched_terms"]), (None, None, terms))
            self.assertEqual(e["verbatim_fingerprint"], sha1_8(ws(terms)))  # 探した語から作る（逐語を外したのではない）
        self.assertEqual(e4["derived"]["hits"], "")
        self.assertEqual([e["derived"]["part_of_sentence"] for e in doc["content"]["excerpts"]], [False, None, None])
        self.assertTrue(e5["derived"]["hits"].startswith("noise："))
        self.assertTrue(e5["derived"]["human_check"])

    def test_boundaries_pointer_citation(self):
        """指示の引用（§12.1）。excerpts が空、根拠の指紋が空の文字列、source に書誌の key。承認の記録は持たない。"""
        doc = self.docs["publication.boundaries.example.json"]
        c001, c002 = doc["content"]["citations"]
        self.assertEqual((c001["kind"], c001["excerpts"]), ("主張", ["doe2020#e1", "doe2020#e4", "doe2020#e5"]))
        self.assertEqual((c002["kind"], c002["excerpts"], c002["source"], c002["evidence_fingerprint"]), ("指示", [], "yamada2002", ""))
        self.assertEqual({a["citation"] for a in doc["records"]["approvals"]}, {"c001"})

    def test_boundaries_model_approval_counted(self):
        """approval.count_model が true のとき、書き手と別の系統の model の承認を数えた内訳（§12.5）。"""
        doc = self.docs["publication.boundaries.example.json"]
        a = doc["records"]["approvals"][0]
        self.assertEqual((a["by"], a["kind"], a["family"]), ("reviewer", "model", "other"))
        self.assertEqual(doc["records"]["decided_by"]["approvals"], {"counted": {"model:other": 1}, "uncounted": {}})
        self.assertEqual(doc["content"]["citations"][0]["written_by"], "test")  # 書き手 test の系統は acme（承認者の一覧）。承認の系統 other と別
        self.assertEqual([len(doc["records"][k]) for k in ("approvals", "summary_checks", "source_checks")], [1, 3, 3])

    # ---- 境界の例 2（names = "hide"。C62）

    def test_hidden_names(self):
        """names = "hide"（§12.4）。記録の by は null、記入は種類と日付だけになる。元のファイルは添えない。"""
        doc = self.docs["publication.hidden.example.json"]
        r = doc["records"]
        for name in ("approvals", "summary_checks", "source_checks"):
            self.assertTrue(r[name] and all(x["by"] is None for x in r[name]))
        self.assertEqual((r["approvals"][0]["kind"], r["approvals"][0]["family"]), ("human", None))
        self.assertEqual(doc["content"]["excerpts"][0]["written_by"], "model:acme 2026-01-02")
        self.assertEqual(doc["content"]["citations"][0]["written_by"], "model:acme")
        self.assertEqual(doc["publication"]["people"], {})
        self.assertTrue(all(not rec["included"] for rec in doc["publication"]["files"].values()))
        text = (SPEC_DIR / "publication.hidden.example.json").read_text(encoding="utf-8")
        for name in ("tester", '"test ', '"test"'):
            self.assertNotIn(name, text)


class ExampleFilesTest(unittest.TestCase):
    def test_every_example_is_listed_in_the_readme(self):
        for name in EXAMPLES:
            for readme in ("README.md", "README.en.md"):
                self.assertIn(name, (SPEC_DIR / readme).read_text(encoding="utf-8"), (name, readme))
        self.assertEqual(sorted(p.name for p in SPEC_DIR.glob("publication*.json")), sorted(EXAMPLES))


if __name__ == "__main__":
    unittest.main()
