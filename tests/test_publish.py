# -*- coding: utf-8 -*-
"""公開物の書き出し（publish、SPEC §12、0.8.0）の試験。一時フォルダに小さな一式を作って動かす。

実行:  python -m pytest -q tests/test_publish.py
"""
import copy
import hashlib
import json
import sys
import unittest

import test_bridge as tb

sys.path.insert(0, str(tb.BRIDGE.parent))
from cite_bridge import publish  # noqa: E402

# SPEC §4 の「空白」の 29 字（test_spec.py と同じ並び）
WS = ([chr(c) for c in range(0x09, 0x0E)] + [chr(c) for c in range(0x1C, 0x20)] + [" ", "\x85", "\xa0", " "]
      + [chr(c) for c in range(0x2000, 0x200B)] + [" ", " ", " ", " ", "　"])

PUBLICATION = '[publication]\npublished_by = "Example Lab"\nlicense = "CC-BY-4.0"\nreference = "https://doi.org/10.9999/example"\n'
APPROVERS = '[approvers]\ntester = "human"\ntest = "model:acme"\n'


def ws(s):
    return "".join(c for c in s if c not in WS)


def sha1_8(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]


def jcs(v):
    """SPEC §12.2 の文だけに従った直列化（実装の関数を使わない）。鍵は符号位置の順、空白なし、文字列は必要な字だけをエスケープ。"""
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        short = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}
        return '"' + "".join(short.get(c) or (f"\\u{ord(c):04x}" if ord(c) < 0x20 else c) for c in v) + '"'
    if isinstance(v, list):
        return "[" + ",".join(jcs(x) for x in v) + "]"
    return "{" + ",".join(jcs(k) + ":" + jcs(v[k]) for k in sorted(v)) + "}"


class PublishTest(unittest.TestCase):
    tearDown = tb.BridgeTest.tearDown
    run_bridge = tb.BridgeTest.run_bridge
    read = tb.BridgeTest.read
    write = tb.BridgeTest.write
    clean_env = staticmethod(tb.BridgeTest.clean_env)

    def setUp(self):
        tb.BridgeTest.setUp(self)
        self.configure()

    def configure(self, extra="", publication=PUBLICATION):
        self.write("bridge/bridge.toml", tb.CONFIG + APPROVERS + publication + extra)

    def checkpoint(self):
        """承認と確認を済ませ、マニフェストを書く。"""
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "tester", "--note", "原文のとおり")[0], 0)
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--by", "tester")[0], 0)
        code, out = self.run_bridge("checkpoint", "--by", "tester")
        self.assertEqual(code, 0, out)

    def publish(self, name="pub"):
        code, out = self.run_bridge("publish", "-o", name)
        self.assertEqual(code, 0, out)
        return json.loads(self.read(f"{name}/publication.json")), out

    def working_files(self):
        return {p.relative_to(self.dir).as_posix(): p.read_bytes() for p in self.dir.rglob("*")
                if p.is_file() and "pub" not in p.relative_to(self.dir).parts[0]}

    # ---- 出す条件

    def test_refuses_without_a_manifest(self):
        self.run_bridge("derive")
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertNotEqual(code, 0)
        self.assertIn("マニフェストが無い", out)
        self.assertFalse((self.dir / "pub").exists())

    def test_refuses_when_files_changed_after_the_manifest(self):
        self.checkpoint()
        self.write("manuscript.md", self.read("manuscript.md") + "\n足した文。\n")
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertNotEqual(code, 0)
        self.assertIn("manuscript: manuscript.md がマニフェストの後に変わった", out)
        self.assertFalse((self.dir / "pub").exists())

    def test_refuses_a_folder_that_is_not_empty_and_needs_published_by(self):
        self.checkpoint()
        (self.dir / "pub").mkdir()
        self.write("pub/old.txt", "x")
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertNotEqual(code, 0)
        self.assertIn("空のフォルダでない", out)
        self.assertEqual(self.read("pub/old.txt"), "x")

    def test_working_files_are_not_changed(self):
        self.checkpoint()
        before = self.working_files()
        self.publish()
        self.assertEqual(self.working_files(), before)

    # ---- 形（SPEC §12.1）

    def test_shape_and_what_is_left_out(self):
        self.checkpoint()
        doc, out = self.publish()
        self.assertEqual(list(doc), ["format", "id", "spec", "tool", "vocabulary", "content", "records", "publication"])
        self.assertEqual((doc["format"], doc["spec"]), ("cite-bridge-publication/2", {"fingerprint": "sha1-8", "identity": "sha256-jcs"}))
        c = doc["content"]
        self.assertEqual(list(c), ["manuscript", "sources", "excerpts", "citations"])
        self.assertEqual(list(c["manuscript"]), ["title", "file"])
        self.assertEqual(doc["publication"]["reference"], "https://doi.org/10.9999/example")
        # 引用が根拠にしている抜き書きだけ（e2・e3 はどの引用も根拠にしていない）
        self.assertEqual([e["id"] for e in c["excerpts"]], ["doe2020#e1"])
        self.assertEqual([s["key"] for s in c["sources"]], ["doe2020"])
        e = c["excerpts"][0]
        self.assertEqual(e["verbatim"], "Participants completed the task in 12 seconds on average.")
        self.assertEqual((e["strength"], e["evidence_kind"], e["translation"]), ("観察", "文", ""))
        self.assertEqual(set(e["derived"]), {"match", "location", "section_kind", "human_check", "hits", "part_of_sentence"})  # 前後の文は持たない
        self.assertIs(e["derived"]["part_of_sentence"], False)
        text = self.read("pub/publication.json")
        self.assertNotIn("No errors occurred during the study.", text)  # 抜き書き e1 の「後」の文
        cit = c["citations"][0]
        self.assertEqual((cit["id"], cit["kind"], cit["excerpts"], cit["diff"]), ("c001", "主張", ["doe2020#e1"], "一致"))
        self.assertNotIn("〔c001〕", cit["sentence"])
        self.assertNotIn("コメント", cit["sentence"])
        self.assertEqual(doc["vocabulary"]["strength"]["観察"], "observation")
        self.assertEqual(doc["vocabulary"]["result"], {"一致": "match", "違う": "differs"})
        self.assertIn(doc["id"], out)

    def test_part_of_sentence(self):
        """逐語が原典の文の一部か（C88）。切り取った残りの字は公開物に出さない。抽出の無い文献では、所在が分からないので null。"""
        (self.dir / "refs/_txt/yamada2002.txt").unlink()
        self.write("bridge/excerpts/yamada2002.md",
                   "# yamada2002\n\n## e1\n逐語: 音声は状態理解の容易性に関してはもともと不利なメデイアということになる．\n"
                   "強さ: 観察\n要約: 音声は不利だという。\n言っていないこと: 理由は述べていない。\n記入: test\n")
        self.write("bridge/citations.md", tb.CITATIONS.replace("抜き書き: doe2020#e1", "抜き書き: doe2020#e1, doe2020#e3, yamada2002#e1"))
        self.assertEqual(self.run_bridge("derive")[0], 0)
        for args in (("approve", "c001"), ("confirm", "doe2020#e1"), ("confirm", "doe2020#e3"), ("confirm", "yamada2002#e1"),
                     ("confirm", "yamada2002#e1", "--source"), ("checkpoint",)):
            code, out = self.run_bridge(*args, "--by", "tester")
            self.assertEqual(code, 0, out)
        doc, _ = self.publish()
        self.assertEqual([e["derived"]["part_of_sentence"] for e in doc["content"]["excerpts"]], [False, True, None])
        self.assertNotIn("although we did not test noise", self.read("pub/publication.json"))

    def part_of(self, body, verbatim):
        """body を抽出テキストとして、verbatim の抜き書きの part_of_sentence を作る。"""
        from cite_bridge.publish import part_of_sentence
        from cite_bridge.source import Source, locate
        path = self.dir / "part.txt"
        path.write_text(body, encoding="utf-8", newline="\n")
        src = Source(path)
        return part_of_sentence({"所在": "p.1", "照合": locate(verbatim, src)[0]}, verbatim, src)

    def test_part_of_sentence_does_not_mark_whole_sentences(self):
        """文の全体を写した抜き書きに、true を付けない（C88）。記号だけの余りは false、近似一致は範囲が確かでないので null。"""
        self.assertIs(self.part_of("• Grids help.\n", "Grids help."), False)
        self.assertIs(self.part_of("Grids help in noise.\n", "Grids help"), True)
        self.assertIsNone(self.part_of("Gr1ds help users in a very noisy place.\n", "Grids help users in a very noisy place."))

    def test_part_of_sentence_looks_past_the_length_shown(self):
        """@含む文 は 600 字で切るが、切り取りの判定は文の全体で行う（C92）。"""
        head = "The method " + "improves recall and precision " * 19 + "in all trials"
        head += "y" * (599 - len(head))
        self.assertIs(self.part_of(head + ", except in noisy places.\n", head), True)
        whole = "The method " + "improves recall and precision " * 20 + "in all trials."
        self.assertIs(self.part_of("• " + whole + "\n", whole), False)

    def test_every_key_is_in_the_spec(self):
        """書き出した JSON の鍵が、SPEC §12.1 の形にすべてある（マニフェストから写す欄と、対応表・people・files の中は除く）。"""
        import re
        import test_spec
        documented = set(re.findall(r'"(\w+)":', test_spec.section("### 12.1")))
        self.checkpoint()
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--source", "--by", "tester")[0], 0)
        self.assertEqual(self.run_bridge("checkpoint", "--by", "tester")[0], 0)
        doc, _ = self.publish()
        self.assertEqual(len(doc["records"]["source_checks"]), 1)
        seen = set(doc) | set(doc["tool"]) | set(doc["spec"]) | set(doc["vocabulary"]) | set(doc["content"]) | set(doc["records"])
        seen |= set(doc["publication"]) | set(doc["content"]["manuscript"]) | set(doc["content"]["manuscript"]["file"])
        for name in ("sources", "excerpts", "citations"):
            for item in doc["content"][name]:
                seen |= set(item)
        seen |= set(doc["content"]["sources"][0]["file"] or {}) | set(doc["content"]["excerpts"][0]["derived"])
        for name in ("approvals", "summary_checks", "source_checks"):
            for item in doc["records"][name]:
                seen |= set(item)
        for rec in doc["publication"]["files"].values():
            seen |= set(rec)
        self.assertEqual(seen - documented, set())

    def test_fingerprints_follow_spec_section_4(self):
        """JSON の指紋が、JSON の中の値から SPEC §4 の文だけで計算し直せる（実装の関数を使わない）。"""
        self.checkpoint()
        doc, _ = self.publish()
        e, cit = doc["content"]["excerpts"][0], doc["content"]["citations"][0]
        self.assertEqual(e["verbatim_fingerprint"], sha1_8(ws(e["verbatim"])))
        self.assertEqual(e["verbatim_sha256"], hashlib.sha256(ws(e["verbatim"]).encode("utf-8")).hexdigest())
        self.assertEqual(e["summary_fingerprint"], sha1_8("\n".join(ws(e[k]) for k in ("verbatim", "strength", "summary", "not_said"))))
        self.assertEqual(cit["sentence_fingerprint"], sha1_8(ws(cit["sentence"])))
        self.assertEqual(cit["evidence_fingerprint"], sha1_8(f"{e['id']}\t{ws(e['verbatim'])}"))

    def test_records_hold_counted_judgments_with_their_fingerprints(self):
        self.checkpoint()
        doc, _ = self.publish()
        r, c = doc["records"], doc["content"]
        self.assertEqual(r["approvals"], [{"citation": "c001", "by": "tester", "kind": "human", "family": None,
                                           "date": r["approvals"][0]["date"], "note": "原文のとおり",
                                           "sentence_fingerprint": c["citations"][0]["sentence_fingerprint"],
                                           "evidence_fingerprint": c["citations"][0]["evidence_fingerprint"]}])
        self.assertRegex(r["approvals"][0]["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual([(s["excerpt"], s["by"], s["summary_fingerprint"]) for s in r["summary_checks"]],
                         [("doe2020#e1", "tester", c["excerpts"][0]["summary_fingerprint"])])
        self.assertEqual(r["source_checks"], [])
        manifest = json.loads(next((self.dir / "bridge/checkpoints").glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual((r["decided_by"], r["coverage"]), (manifest["decided_by"], manifest["coverage"]))
        self.assertEqual(r["decided_by"]["approvals"]["counted"], {"human": 1})
        self.assertEqual(doc["publication"]["checkpoint"], manifest["checkpoint"])

    def test_record_family_matches_decided_by(self):
        """記録の family は decided_by と同じく正規化した系統。大文字の系統名でも、並んだ記録から内訳を検算できる（C79）。"""
        self.write("bridge/bridge.toml", tb.CONFIG + '[approvers]\ntester = "human"\ntest = "model:Acme"\nchecker = "model:Zeta"\n'
                   + PUBLICATION)
        self.checkpoint()
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--source", "--by", "checker")[0], 0)
        self.assertEqual(self.run_bridge("checkpoint", "--by", "tester")[0], 0)
        doc, _ = self.publish()
        r = doc["records"]
        self.assertEqual([(s["kind"], s["family"]) for s in r["source_checks"]], [("model", "zeta")])
        for name in ("approvals", "summary_checks", "source_checks"):
            tally = {}
            for s in r[name]:
                key = "human" if s["kind"] == "human" else f"model:{s['family']}" if s["family"] else s["kind"]
                tally[key] = tally.get(key, 0) + 1
            self.assertEqual(tally, r["decided_by"][name]["counted"], name)

    def test_review_does_not_show_a_dependent_summary_check_as_done(self):
        """書き手と同じ model の要約の確認は、check と同じく review でも確認済にしない（md・JSON・HTML。C79）。"""
        self.assertEqual(self.run_bridge("derive")[0], 0)
        self.assertEqual(self.run_bridge("confirm", "doe2020#e1", "--by", "tester")[0], 0)
        ev = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]["evidence"][0]
        self.assertTrue(ev["summary_checked"])
        # 手で書かれた、書き手（test、model:acme）と同じ model の確認。指紋は変わらない
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md").replace("要約の確認: tester", "要約の確認: test"))
        self.assertIn("要約の確認を数えない", self.run_bridge("check")[1])
        ev = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]["evidence"][0]
        self.assertIsNone(ev["summary_checked"])
        self.assertEqual(self.run_bridge("review", "-o", "r.md", "--all")[0], 0)
        self.assertNotIn("確認済: test", self.read("r.md"))
        self.assertEqual(self.run_bridge("review", "--html", "-o", "r.html", "--all")[0], 0)
        self.assertNotIn("確認済（test", self.read("r.html"))

    def test_source_files_are_listed_but_not_attached(self):
        """元のファイルは、名前と指紋だけを残して添えない。出さないとしたものが外へ出ない（C80）。"""
        # どの引用も根拠にしていない抜き書き。公開物のどこにも出ない
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md")
                   + "\n## e9\n逐語: Participants completed the task\n強さ: 観察\n要約: 出さない要約。\n言っていないこと: 無し\n記入: test\n")
        self.checkpoint()
        doc, _ = self.publish()
        files = doc["publication"]["files"]
        ckpt = next((self.dir / "bridge/checkpoints").glob("*.json")).name
        self.assertEqual(set(files), {"source/bridge/citations.md", "source/bridge/bridge.toml", "source/bridge/excerpts/doe2020.md",
                                      f"source/bridge/checkpoints/{ckpt}"})
        for name, rec in files.items():
            self.assertFalse(rec["included"], name)
            self.assertEqual(hashlib.sha256((self.dir / name.removeprefix("source/")).read_bytes()).hexdigest(), rec["sha256"], name)
        self.assertNotIn("publication.json", " ".join(files))
        self.assertEqual([p.name for p in (self.dir / "pub").rglob("*") if p.is_file()], ["publication.json"])
        self.assertNotIn("出さない要約", self.read("pub/publication.json"))

    def test_files_of_uncited_sources_are_not_listed(self):
        """公開物に出ない文献の抜き書きのファイルは、名前（文献の key）も指紋も載せない（C83）。指示の引用の文献は載せる。"""
        unit = "\n## e1\n逐語: 状況は改善する可能性をもつ．\n強さ: 示唆\n要約: 改善するかもしれない。\n言っていないこと: 無し\n記入: test\n"
        self.write("bridge/excerpts/yamada2002.md", "# yamada2002\n" + unit)
        self.checkpoint()
        doc, _ = self.publish()
        files = doc["publication"]["files"]
        self.assertIn("source/bridge/excerpts/doe2020.md", files)
        self.assertNotIn("yamada2002", self.read("pub/publication.json"))
        # 同じ文献を指示の引用で指すと content.sources に出るので、ファイルも載る
        self.write("manuscript.md", self.read("manuscript.md") + "\n詳しくは山田を参照（山田, 2002）〔c002〕。\n")
        self.write("bridge/citations.md", self.read("bridge/citations.md") + "\n## c002\n種類: 指示\n文献: yamada2002\n")
        self.assertEqual(self.run_bridge("checkpoint", "--by", "tester")[0], 0)
        doc, _ = self.publish("pub2")
        self.assertIn("source/bridge/excerpts/yamada2002.md", doc["publication"]["files"])

    # ---- 逐語を出す範囲（SPEC §12.3）

    def test_withheld_verbatim(self):
        for target in ("doe2020", "doe2020#e1"):
            with self.subTest(target):
                self.configure(f'withhold_verbatim = ["{target}"]\n')
                if not (self.dir / "bridge/checkpoints").exists():
                    self.checkpoint()
                else:  # 設定を変えたので、マニフェストを書き直す
                    self.assertEqual(self.run_bridge("checkpoint", "--by", "tester")[0], 0)
                name = "pub_" + target.replace("#", "_")
                doc, out = self.publish(name)
                e = doc["content"]["excerpts"][0]
                self.assertIsNone(e["verbatim"])
                verbatim = "Participants completed the task in 12 seconds on average."
                self.assertEqual(e["verbatim_sha256"], hashlib.sha256(ws(verbatim).encode("utf-8")).hexdigest())
                self.assertEqual(e["verbatim_fingerprint"], sha1_8(ws(verbatim)))
                self.assertTrue(e["derived"]["location"])
                self.assertEqual(e["summary"], "平均12秒で課題を終えた。")  # 書き手の文は出す
                self.assertFalse(doc["content"]["sources"][0]["verbatim_published"])
                # 逐語は、公開物の抜き書きに無い
                self.assertNotIn("completed the task in 12 seconds on average.",
                                 json.dumps([x["verbatim"] for x in doc["content"]["excerpts"]]))
                self.assertIn("逐語を外したもの 1 件", out)

    # ---- 名前（SPEC §12.4）

    def test_hidden_names(self):
        self.configure('names = "hide"\n[publication.people]\ntester = { orcid = "0000-0000-0000-0000" }\n')
        self.checkpoint()
        doc, out = self.publish()
        a = doc["records"]["approvals"][0]
        self.assertEqual((a["by"], a["kind"], a["family"]), (None, "human", None))
        self.assertEqual(doc["records"]["summary_checks"][0]["by"], None)
        self.assertEqual(doc["content"]["excerpts"][0]["written_by"], "model:acme")  # 記入「test」は一覧の model:acme
        self.assertEqual(doc["content"]["citations"][0]["written_by"], "model:acme")
        self.assertEqual(doc["publication"]["people"], {})
        self.assertTrue(all(not rec["included"] for rec in doc["publication"]["files"].values()))
        self.assertEqual([p.name for p in (self.dir / "pub").rglob("*") if p.is_file()], ["publication.json"])
        text = self.read("pub/publication.json")
        for name in ("tester", '"test', "test "):
            self.assertNotIn(name, text)

    def test_hidden_names_keep_only_the_kind_and_the_date(self):
        self.write("bridge/excerpts/doe2020.md", self.read("bridge/excerpts/doe2020.md")
                   .replace("記入: test\n", "記入: test Secondname 2026-01-02（Thirdname）\n", 1))
        self.configure('names = "hide"\nnotes = "hide"\n')
        self.checkpoint()
        doc, _ = self.publish()
        self.assertEqual(doc["content"]["excerpts"][0]["written_by"], "model:acme 2026-01-02")
        text = self.read("pub/publication.json")
        for name in ("Secondname", "Thirdname"):
            self.assertNotIn(name, text)
        self.assertIsNone(doc["records"]["approvals"][0]["note"])  # notes = hide

    def test_masked_value_never_keeps_the_original_text(self):
        """先頭の名前が読めない値（括弧で始まる）でも、元の字を出さない。名前を出すときはそのまま（C80）。"""
        self.assertEqual(publish._masked("（山田 太郎）2026-01-02", True), "unlisted 2026-01-02")
        self.assertEqual(publish._masked("山田 太郎", True), "unlisted")
        self.assertEqual(publish._masked("", True), "")
        self.assertEqual(publish._masked("山田 太郎 2026-01-02", False), "山田 太郎 2026-01-02")

    # ---- ID（SPEC §12.2）

    def test_id_follows_the_written_rule(self):
        self.checkpoint()
        doc, _ = self.publish()
        core = {k: doc[k] for k in ("format", "spec", "content", "records")}
        self.assertEqual(doc["id"], "sha256-" + hashlib.sha256(jcs(core).encode("utf-8")).hexdigest())
        self.assertEqual(jcs(core), publish.canonical(core))

    def test_id_depends_on_content_and_records_only(self):
        self.checkpoint()
        doc, _ = self.publish("pub1")
        self.assertIsNone(doc["publication"]["replaces"])
        # 公開の情報を変える。設定のファイルが変わるので、マニフェストを書き直す
        self.configure(publication='[publication]\npublished_by = "Another Name"\nreplaces = "' + doc["id"] + '"\n')
        self.assertEqual(self.run_bridge("checkpoint", "--by", "tester")[0], 0)
        doc2, _ = self.publish("pub2")
        self.assertEqual(doc2["id"], doc["id"])
        # 発表した論文の指し方も ID に入らない（論文に ID を書いた後で DOI が決まる）
        self.assertEqual((doc2["publication"]["published_by"], doc2["publication"]["replaces"], doc2["publication"]["license"],
                          doc2["publication"]["reference"]), ("Another Name", doc["id"], None, None))
        self.assertNotEqual(doc2["publication"]["checkpoint"], None)
        # 道具の版と公開の情報は ID に入らず、中身と記録は入る
        d = copy.deepcopy(doc)
        d["tool"]["version"], d["publication"]["published_at"] = "9.9.9", "2099-01-01T00:00:00Z"
        self.assertEqual(publish.publication_id(d), doc["id"])
        d["content"]["citations"][0]["sentence"] += "。"
        self.assertNotEqual(publish.publication_id(d), doc["id"])
        d = copy.deepcopy(doc)
        d["records"]["approvals"][0]["date"] = "2099-01-01"
        self.assertNotEqual(publish.publication_id(d), doc["id"])

    def test_reference_can_be_given_after_the_checkpoint(self):
        """checkpoint の後に決まった DOI を、設定を変えずに渡せる。ID は変わらない（C81）。"""
        self.checkpoint()
        doc, _ = self.publish("pub1")
        code, out = self.run_bridge("publish", "-o", "pub2", "--reference", "https://doi.org/10.9999/x")
        self.assertEqual(code, 0, out)
        doc2 = json.loads(self.read("pub2/publication.json"))
        self.assertEqual(doc2["publication"]["reference"], "https://doi.org/10.9999/x")
        self.assertEqual(doc2["id"], doc["id"])

    def test_settings_are_validated(self):
        self.checkpoint()
        for extra, word in (('names = "maybe"\n', "names は show か hide"), ('typo = 1\n', "知らない鍵"),
                            ('withhold_verbatim = "doe2020"\n', "withhold_verbatim は")):
            with self.subTest(extra):
                self.configure(extra)
                code, out = self.run_bridge("publish", "-o", "pub")
                self.assertNotEqual(code, 0)
                self.assertIn(word, out)
        self.configure(publication="")
        code, out = self.run_bridge("publish", "-o", "pub")
        self.assertNotEqual(code, 0)
        self.assertIn("published_by", out)


if __name__ == "__main__":
    unittest.main()
