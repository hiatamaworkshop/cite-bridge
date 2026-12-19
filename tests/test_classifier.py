# -*- coding: utf-8 -*-
"""分類器による検査（classify）の試験。外へは送らず、手元の偽のサーバに Jev の API の形で答えさせる。

実行:  python -m unittest discover -s tests
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import test_bridge as tb

sys.path.insert(0, str(tb.BRIDGE.parent))
from cite_bridge import classifier as cl  # noqa: E402

# 問いの文面に含まれる語 -> 偽のサーバが選ぶラベル
SCRIPT = {"どれに当たるか": "外挿", "どの強さ": "観察", "誰の主張": "他者の紹介", "正しいか": "正しい"}


class FakeJev(BaseHTTPRequestHandler):
    log = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        type(self).log.append({"auth": self.headers.get("Authorization"), "body": body})
        answers = {}
        for qid, q in body["questions"].items():
            want = next((v for k, v in SCRIPT.items() if k in q["instructions"]), None)
            probs = {}
            for key, desc in q["criteria"].items():
                probs[key] = 0.9 if want and desc.startswith(want) else 0.05
            answers[qid] = {"probabilities": probs}
        out = json.dumps({"answers": answers, "usage": {"input_tokens": 1}}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):  # 標準エラーへ出さない
        pass


class ClassifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeJev)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        FakeJev.log.clear()
        tb.BridgeTest.setUp(self)
        conf = tb.CONFIG + (f'[classifier]\nprovider = "jev"\nmodel = "jev-test"\n'
                            f'endpoint = "http://127.0.0.1:{self.port}/v1/systemone"\n')
        self.write("bridge/bridge.toml", conf)
        self.run_bridge("derive")

    def tearDown(self):
        def writable(func, path, _exc):
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(self.dir, onerror=writable)

    read = tb.BridgeTest.read
    write = tb.BridgeTest.write
    clean_env = staticmethod(tb.BridgeTest.clean_env)

    def run_bridge(self, *args, key="test-key"):
        env = self.clean_env()
        env.pop("TYPESAFE_API_KEY", None)
        env.pop("JEV_API_KEY", None)
        if key:
            env["TYPESAFE_API_KEY"] = key
        r = subprocess.run([sys.executable, "-X", "utf8", str(tb.BRIDGE), *args], cwd=self.dir,
                           capture_output=True, text=True, encoding="utf-8", env=env)
        return r.returncode, r.stdout + r.stderr

    def ledger(self):
        p = self.dir / "bridge/judgments.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    # ---- 送る前

    def test_without_send_nothing_leaves(self):
        code, out = self.run_bridge("classify")
        self.assertEqual(code, 0, out)
        self.assertIn("送るには --send を付ける", out)
        self.assertIn("要求 4 回、問い 7 件", out)  # 引用一つに diff、抜き書き三つに attribution と not_said
        self.assertEqual(FakeJev.log, [])
        self.assertEqual(self.ledger(), [])

    def test_no_key_sends_nothing_and_writes_nothing(self):
        code, out = self.run_bridge("classify", "--send", key="")
        self.assertEqual(code, 1)
        self.assertIn("鍵が無い", out)
        self.assertEqual(FakeJev.log, [])
        self.assertEqual(self.ledger(), [])

    def test_key_can_come_from_dotenv_next_to_the_config(self):
        """鍵は環境変数が先。無ければ bridge.toml と同じ場所の .env から読む（.env は設定ではなく、コミットしない）。"""
        self.write("bridge/.env", '# 鍵\nJEV_API_KEY="from-dotenv"\n')
        code, out = self.run_bridge("classify", "--send", "--limit", "1", key="")
        self.assertEqual(code, 0, out)
        self.assertEqual(FakeJev.log[0]["auth"], "Bearer from-dotenv")
        self.assertNotIn("from-dotenv", out)  # 鍵を画面に出さない
        FakeJev.log.clear()
        self.run_bridge("classify", "--send", "--limit", "1", key="from-env")
        self.assertEqual(FakeJev.log[0]["auth"], "Bearer from-env")  # 環境変数が先

    def test_dotenv_that_git_would_commit_is_refused(self):
        """git のリポジトリの中で、無視されていない .env からは鍵を読まない（コミットされる恐れがあるため）。"""
        env = self.clean_env()
        for a in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"]):
            subprocess.run(["git", *a], cwd=self.dir, check=True, capture_output=True, env=env)
        self.write("bridge/.env", "JEV_API_KEY=from-dotenv\n")
        code, out = self.run_bridge("classify", "--send", "--limit", "1", key="")
        self.assertEqual(code, 1)
        self.assertIn("git に無視されていない", out)
        self.assertEqual(FakeJev.log, [])
        # 無視する指定を置けば読む
        self.write("bridge/.gitignore", ".env\n")
        code, out = self.run_bridge("classify", "--send", "--limit", "1", key="")
        self.assertEqual(code, 0, out)
        self.assertEqual(FakeJev.log[0]["auth"], "Bearer from-dotenv")

    # ---- 送る

    def test_send_writes_ledger_and_flags_disagreements(self):
        code, out = self.run_bridge("classify", "--send")
        self.assertEqual(code, 0, out)
        led = {(e["item"], e["type"]): e for e in self.ledger()}
        self.assertEqual(len(led), 7)
        d = led[("cite:c001", "cite.diff")]
        self.assertEqual((d["label"], d["record"], d["status"]), ("外挿", ["一致"], "食い違い"))
        self.assertNotIn(("cite:c001", "cite.strength"), led)  # 強さの型は既定から外した
        self.assertEqual(led[("exc:doe2020#e1", "cite.attribution")]["status"], "要確認")
        self.assertEqual(led[("exc:doe2020#e1", "cite.not_said")]["status"], "問題なし")
        self.assertEqual(d["provider"], "jev")
        self.assertEqual(d["model"], "jev-test")
        self.assertEqual(d["lang"], "ja/en")  # 本文と原典の言語の組。後で言語ごとに数えるために残す
        self.assertEqual(led[("exc:doe2020#e1", "cite.attribution")]["lang"], "en")
        # 要求の形。鍵、選択肢の番号、問いの文面、材料
        first = next(r for r in FakeJev.log if "本文の文" in r["body"]["state"])
        self.assertEqual(first["auth"], "Bearer test-key")
        self.assertEqual(first["body"]["model"], "jev-test")
        self.assertIn("[原典の逐語]", first["body"]["state"])
        qs = list(first["body"]["questions"].values())
        self.assertEqual([q["type"] for q in qs], ["choice"])
        self.assertTrue(qs[0]["criteria"]["1"].startswith("一致"))
        # 台帳の印が、一覧と check と review に出る
        out = self.run_bridge("classify", "--list")[1]
        self.assertIn("食い違い", out)
        self.assertIn("cite.diff", out)
        self.assertIn("分類器: 判定 7 件のうち印 4 件", self.run_bridge("check")[1])
        rows = json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]["classifier"]
        self.assertEqual({r["type"] for r in rows}, {"cite.diff", "cite.attribution", "cite.not_said"})
        # 印を立てるだけで、承認の状態は変えない
        self.assertIn("未承認 1", self.run_bridge("check")[1])

    def test_fresh_judgments_are_not_asked_again_and_stale_ones_are(self):
        self.run_bridge("classify", "--send")
        n = len(FakeJev.log)
        code, out = self.run_bridge("classify", "--send")
        self.assertEqual(code, 0)
        self.assertIn("送る予定: 要求 0 回", out)
        self.assertEqual(len(FakeJev.log), n)
        # 本文が変われば、その引用の判定は古くなる
        self.write("manuscript.md", self.read("manuscript.md").replace("参加者は", "被験者は"))
        out = self.run_bridge("classify")[1]
        self.assertIn("要求 1 回", out)

    def test_wording_change_invalidates_judgments(self):
        self.run_bridge("classify", "--send")
        conf = self.read("bridge/bridge.toml") + (
            '[[checks]]\ntype = "cite.diff"\nversion = 1\nfor = "citation"\nquestion = "本文の文は、逐語のどれに当たるか。"\n'
            'labels = ["一致", "外挿", "判定できない"]\ncompare = "citation.原文との差"\n'
            '[checks.materials]\nclaim = "citation.sentence"\nsource = "excerpt.逐語"\n')
        self.write("bridge/bridge.toml", conf)
        out = self.run_bridge("classify")[1]
        self.assertIn("要求 1 回、問い 1 件", out)  # version を上げなくても、文面と選択肢が変われば判定し直す

    # ---- 型の登録

    def test_registry_is_validated(self):
        base = self.read("bridge/bridge.toml")
        bad = base + '[[checks]]\ntype = "x.y"\nversion = 1\nfor = "excerpt"\nquestion = "?"\nlabels = ["a", "判定できない"]\n' \
                     '[checks.materials]\nsource = "excerpt.逐語"\n'
        self.write("bridge/bridge.toml", bad)
        code, out = self.run_bridge("classify")
        self.assertNotEqual(code, 0)
        self.assertIn("compare か flag_on", out)
        bad2 = base + '[[checks]]\ntype = "x.y"\nversion = 1\nfor = "excerpt"\nquestion = "?"\nlabels = ["a", "判定できない"]\n' \
                      'flag_on = ["a"]\non_disagree = "downgrade"\n[checks.materials]\nsource = "excerpt.逐語"\n'
        self.write("bridge/bridge.toml", bad2)
        code, out = self.run_bridge("classify")
        self.assertNotEqual(code, 0)
        self.assertIn("on_disagree は flag だけ", out)
        bad3 = base + '[[checks]]\ntype = "x.y"\nversion = 1\nfor = "excerpt"\nquestion = "?"\nlabels = ["a", "判定できない"]\n' \
                      'flag_on = ["a"]\norder = [["a"]]\n[checks.materials]\nsource = "excerpt.逐語"\n'
        self.write("bridge/bridge.toml", bad3)
        code, out = self.run_bridge("classify")
        self.assertNotEqual(code, 0)
        self.assertIn("order は compare と一緒に使う", out)
        for version in ("1.0", "true", '"1"'):  # 整数でない version は、言語で直列化が違い公開物の ID が変わる（C79）
            bad4 = base + f'[[checks]]\ntype = "x.y"\nversion = {version}\nfor = "excerpt"\nquestion = "?"\nlabels = ["a", "判定できない"]\n' \
                          'flag_on = ["a"]\n[checks.materials]\nsource = "excerpt.逐語"\n'
            self.write("bridge/bridge.toml", bad4)
            code, out = self.run_bridge("classify")
            self.assertNotEqual(code, 0, version)
            self.assertIn("version は整数", out)

    def test_added_type_runs_and_is_recorded_in_the_manifest(self):
        extra = ('[[checks]]\ntype = "cite.tone"\nversion = 1\nfor = "excerpt"\nquestion = "逐語の語調はどれか。"\n'
                 'labels = ["断定", "留保", "判定できない"]\nflag_on = ["断定"]\n[checks.materials]\nsource = "excerpt.逐語"\n')
        self.write("bridge/bridge.toml", self.read("bridge/bridge.toml") + extra)
        out = self.run_bridge("classify")[1]
        self.assertIn("問い 10 件", out)  # 既定の七件に、抜き書き三件の新しい型が足される
        self.run_bridge("classify", "--send")
        self.assertEqual(self.run_bridge("approve", "c001", "--by", "tester")[0], 0)
        code, out = self.run_bridge("checkpoint")
        self.assertEqual(code, 0, out)
        m = json.loads(next((self.dir / "bridge/checkpoints").glob("*.json")).read_text(encoding="utf-8"))
        c = m["classifier"]
        self.assertEqual((c["provider"], c["model"]), ("jev", "jev-test"))
        self.assertIn("cite.tone", {t["type"] for t in c["types"]})
        self.assertIn("[[checks]]", c["note"])
        chk = re.search(r"分類器: 判定 (\d+) 件のうち印 (\d+) 件", self.run_bridge("check")[1])
        self.assertEqual((c["judgments"], c["flagged"]), (int(chk.group(1)), int(chk.group(2))))  # マニフェストと check は同じ数え方

    def _rebuttal_example(self):
        """docs/classifier.md に載せた cite.rebuttal の例（[[checks]] の塊）を、文書から取り出す。"""
        doc = (tb.BRIDGE.parent / "docs/classifier.md").read_text(encoding="utf-8")
        blocks = [b for b in re.findall(r"```toml\n(.*?)```", doc, re.S) if 'type = "cite.rebuttal"' in b]
        self.assertEqual(len(blocks), 1)
        return blocks[0]

    def test_rebuttal_example_in_the_doc_registers_and_flags(self):
        """文書の cite.rebuttal の例を設定に足すと、型が登録されて走る。退けるために示した説なら印、それ以外なら印なし。"""
        self.write("bridge/bridge.toml", self.read("bridge/bridge.toml") + self._rebuttal_example())
        code, out = self.run_bridge("classify")
        self.assertEqual(code, 0, out)
        self.assertIn("問い 10 件", out)  # 既定の七件に、抜き書き三件の新しい型が足される
        SCRIPT["退けるために示した説か"] = "退けるために示した説"
        try:
            self.assertEqual(self.run_bridge("classify", "--send")[0], 0)
            led = {(e["item"], e["type"]): e for e in self.ledger()}
            e = led[("exc:doe2020#e1", "cite.rebuttal")]
            self.assertEqual((e["label"], e["status"]), ("退けるために示した説", "要確認"))
            self.assertIn("cite.rebuttal", self.run_bridge("classify", "--list")[1])
            # 孫引きの記録があっても印は消えない（cleared_by を持たない。cite.attribution は消える）
            exc = self.read("bridge/excerpts/doe2020.md")
            self.write("bridge/excerpts/doe2020.md", exc.replace("\n記入:", "\n孫引き: 山田（1996）\n記入:", 1))
            self.run_bridge("derive")
            rows = [r for r in json.loads(self.run_bridge("review", "--json", "--all")[1])["citations"][0]["classifier"]
                    if r["item"] == "exc:doe2020#e1"]
            st = {r["type"]: r["status"] for r in rows}
            self.assertEqual((st["cite.rebuttal"], st["cite.attribution"]), ("要確認", "一致"), rows)
            # それ以外と答えれば印は立たない（文面が同じなので、台帳を消して送り直す）
            SCRIPT["退けるために示した説か"] = "それ以外"
            (self.dir / "bridge/judgments.jsonl").unlink()
            self.assertEqual(self.run_bridge("classify", "--send")[0], 0)
            led = {(e["item"], e["type"]): e for e in self.ledger()}
            e = led[("exc:doe2020#e1", "cite.rebuttal")]
            self.assertEqual((e["label"], e["status"]), ("それ以外", "問題なし"))
        finally:
            del SCRIPT["退けるために示した説か"]

    def test_rebuttal_example_leaves_defaults_and_their_judgments(self):
        """cite.rebuttal は例で、既定の型は三つのまま。例を足しても、既定の型の判定は古くならない。"""
        from cite_bridge import judge
        self.assertEqual([c["type"] for c in judge.DEFAULT_CHECKS], ["cite.diff", "cite.attribution", "cite.not_said"])
        self.run_bridge("classify", "--send")
        self.assertEqual(len(self.ledger()), 7)
        self.write("bridge/bridge.toml", self.read("bridge/bridge.toml") + self._rebuttal_example())
        out = self.run_bridge("classify")[1]
        self.assertIn("要求 3 回、問い 3 件", out)  # 送るのは新しい型の三件だけ
        self.assertEqual(self.check_and_list_counts(), (7, 4, 0))  # 既定の型の判定は古くならない

    def test_manifest_has_no_classifier_when_unused(self):
        self.write("bridge/bridge.toml", tb.CONFIG)
        self.run_bridge("approve", "c001", "--by", "tester")
        self.assertEqual(self.run_bridge("checkpoint")[0], 0)
        m = json.loads(next((self.dir / "bridge/checkpoints").glob("*.json")).read_text(encoding="utf-8"))
        self.assertIsNone(m["classifier"])


    def check_and_list_counts(self):
        """check の分類器の数（判定、印、古い）を返す。classify --list の数と一致しなければ試験を落とす（設計 §7.5）。"""
        out = self.run_bridge("check")[1]
        m = re.search(r"分類器: 判定 (\d+) 件のうち印 (\d+) 件.*古い判定 (\d+) 件は数えていない", out)
        self.assertIsNotNone(m, out)
        chk = tuple(int(x) for x in m.groups())
        m = re.search(r"--- 判定 (\d+) 件（古い (\d+) 件を除く）のうち、印 (\d+) 件", self.run_bridge("classify", "--list")[1])
        self.assertIsNotNone(m)
        self.assertEqual(chk, (int(m.group(1)), int(m.group(3)), int(m.group(2))), out)  # 判定、印、古い（check の順）
        return chk

    def test_check_and_list_count_stale_after_a_verbatim_change(self):
        """材料（逐語）を変えると、その抜き書きを使う判定は古くなり、数えない。check と classify --list は同じ数を出す（§7.5）。"""
        self.run_bridge("classify", "--send")
        self.assertEqual(self.check_and_list_counts(), (7, 4, 0))
        exc = self.read("bridge/excerpts/doe2020.md")
        verbatim = "逐語: Participants completed the task in 12 seconds on average."
        self.assertEqual(exc.count(verbatim), 1)
        self.write("bridge/excerpts/doe2020.md", exc.replace(verbatim, verbatim.rstrip(".")))
        n, flagged, stale = self.check_and_list_counts()
        self.assertEqual(stale, 3)  # c001 の diff と、doe2020#e1 の attribution・not_said
        self.assertEqual(n, 4)
        self.assertEqual(flagged, 2)  # 元の印 4 件のうち、古くなった cite.diff（食い違い）と attribution（要確認）を除く

    def test_check_and_list_count_a_citation_that_is_gone_as_stale(self):
        """引用の印を消すと、その引用の判定（単位が無くなった判定）は古いに数える（§7.1）。"""
        self.run_bridge("classify", "--send")
        self.assertEqual(self.check_and_list_counts(), (7, 4, 0))
        self.write("manuscript.md", self.read("manuscript.md").replace("〔c001〕", ""))
        n, flagged, stale = self.check_and_list_counts()
        self.assertEqual((n, stale), (4, 3))  # c001 の diff と、c001 だけが使っていた e1 の attribution・not_said が単位ごと無くなる

    # ---- 測定（classify --eval）

    def _eval_set(self):
        self.run_bridge("approve", "c001", "--by", "tester")
        es = {"format": "cite-bridge-eval/1", "types": ["cite.diff"], "items": [
            {"id": "c001", "split": "tune"},
            {"id": "m1", "base": "c001", "split": "holdout", "flag": ["cite.diff"], "level": 1, "mutation": "結論を足した",
             "claim": "Doe らの実験では、参加者は常に12秒で課題を終え、格子が最良であると証明された（Doe, 2020）。"},
            # 同じ内容を英語で書いた本文。base・split・flag・level は元の件から引き継ぐ
            {"id": "c001.en", "twin": "c001", "claim": "In Doe's experiment, participants finished the task in about 12 seconds (Doe, 2020)."},
            {"id": "m1.en", "twin": "m1",
             "claim": "In Doe's experiment, participants always finished in 12 seconds, and the grid was proven best (Doe, 2020)."},
            # 引用の無い文（実際に見つかった誤り等）を、抜き書きと記録を指定して突き合わせる
            {"id": "r1", "split": "real", "flag": ["cite.diff"], "evidence": ["doe2020#e1"], "record": {"原文との差": "言い換え"},
             "claim": "Doe は、参加者が課題を必ず12秒で終えたと明言している（Doe, 2020）。"}]}
        self.write("eval/set.json", json.dumps(es, ensure_ascii=False))
        self.write("eval/v.toml", '[[checks]]\ntype = "cite.diff"\nversion = 3\nfor = "citation"\n'
                                  'question = "{about} を引いている部分は、どれに当たるか。"\n'
                                  'labels = ["一致", "言い換え", "外挿", "判定できない"]\ncompare = "citation.原文との差"\n'
                                  'about = "citation.出典"\n[checks.materials]\nclaim = "citation.sentence"\nsource = "excerpt.逐語"\n')

    def test_eval_estimates_without_sending(self):
        (self.dir / "eval").mkdir()
        self._eval_set()
        code, out = self.run_bridge("classify", "--eval", "eval/set.json", "--variant", "eval/v.toml", "--reps", "2")
        self.assertEqual(code, 0, out)
        self.assertIn("組 5 件（承認済み 2、改変 3。言語（本文/原典） en/en 2、ja/en 3。うち別の言語で書いた本文 2）", out)
        self.assertIn("案 設定, v", out)
        self.assertEqual(FakeJev.log, [])

    def test_eval_scores_flags_and_does_not_touch_the_ledger(self):
        (self.dir / "eval").mkdir()
        self._eval_set()
        code, out = self.run_bridge("classify", "--eval", "eval/set.json", "--variant", "eval/v.toml", "--send", "--verbose")
        self.assertEqual(code, 0, out)
        self.assertIn("承認済みの誤った印", out)
        self.assertEqual(self.ledger(), [])  # 台帳には書かない
        res = json.loads(next((self.dir / "eval/results").glob("set_*.json")).read_text(encoding="utf-8"))
        self.assertEqual(res["format"], "cite-bridge-eval-result/1")
        rows = {(r["variant"], r["item"], r["type"]): r for r in res["rows"]}
        # 偽のサーバは diff に「外挿」と答える。承認済み（記録 一致）では誤った印、改変では検出になる
        self.assertEqual((rows[("設定", "c001", "cite.diff")]["flagged"], rows[("設定", "c001", "cite.diff")]["ok"]), (True, False))
        self.assertEqual((rows[("設定", "m1", "cite.diff")]["flagged"], rows[("設定", "m1", "cite.diff")]["ok"]), (True, True))
        self.assertEqual(rows[("設定", "m1", "cite.diff")]["lang"], "ja/en")  # 日本語の本文が英語の原典を引く組
        # 英語で書いた本文は en/en になり、元の件の split・flag・level を引き継ぐ
        tw = rows[("設定", "m1.en", "cite.diff")]
        self.assertEqual((tw["lang"], tw["split"], tw["level"], tw["twin"], tw["expected"]), ("en/en", "holdout", 1, "m1", True))
        self.assertIs(rows[("設定", "c001.en", "cite.diff")]["expected"], False)
        r1 = rows[("設定", "r1", "cite.diff")]
        self.assertEqual((r1["split"], r1["record"], r1["flagged"]), ("real", ["言い換え"], True))
        self.assertIn("real", out)  # tune と holdout 以外の分けも表に出る
        self.assertIn("同じ内容の言語違い", out)
        self.assertIn("改変の難しさ", out)
        # 案の文面に出典の名前が入り、本文から出典の括弧が外れている
        mark = "を引いている部分は、どれに当たるか"  # 案（v.toml）の問いだけが持つ句
        sent = [r["body"] for r in FakeJev.log if any(mark in q["instructions"] for q in r["body"]["questions"].values())]
        self.assertTrue(sent)
        q = next(q for q in sent[0]["questions"].values() if mark in q["instructions"])
        self.assertIn("Doe", q["instructions"])
        self.assertNotIn("（Doe, 2020）", sent[0]["state"])
        self.assertIn("外れ", out)  # --verbose


class MaterialTest(unittest.TestCase):
    """分類器へ渡す材料の整え。"""

    def setUp(self):
        from cite_bridge import evaluate, judge
        self.j, self.ev = judge, evaluate

    def test_modules_do_not_import_each_other(self):
        """モジュールの import に循環が無い（関数の中の import も数える）。judge は核で、review を import しない。"""
        import re
        pkg = Path(__file__).resolve().parents[1] / "cite_bridge"
        deps = {f.stem: set(re.findall(r"^\s*from \.(\w+) import", f.read_text(encoding="utf-8"), re.M))
                for f in pkg.glob("*.py")}
        # 例外は一本だけ。check は review を cmd_check の中で import する（設計 §7.3。review が check を import するため、頭では import できない）
        check_src = (pkg / "check.py").read_text(encoding="utf-8")
        self.assertFalse(re.search(r"^from \.review import", check_src, re.M), "check.py の review の import は関数の中に置く（§7.3）")
        self.assertTrue(re.search(r"^\s+from \.review import", check_src, re.M), "check.py に review の import が無い")
        deps["check"].discard("review")

        def walk(n, path):
            for m in deps.get(n, ()):
                self.assertNotIn(m, path, f"import の循環: {' -> '.join(path + [m])}")
                walk(m, path + [m])
        for n in deps:
            walk(n, [n])
        self.assertNotIn("review", deps["judge"])

    def test_citation_parens_are_removed_but_content_parens_stay(self):
        s = "小林は透過性の原則（状態理解容易性・手順連想容易性）を挙げた（小林哲則, 人工知能学会誌 17(3) pp.266-270, 2002）〔c001〕。"
        self.assertEqual(self.j.clean_claim(s), "小林は透過性の原則（状態理解容易性・手順連想容易性）を挙げた。")
        self.assertEqual(self.j.clean_claim("河原（2013）が指摘した難しさ（p.49）。"), "河原が指摘した難しさ（p.49）。")

    def test_source_label(self):
        bib = {"a": {"entry": "小林哲則. (2002). 音声対話. 人工知能学会誌."},
               "b": {"entry": "Clark, L., Doyle, P., & Garaialde, D. (2019). The state of speech in HCI."},
               "c": {"entry": "Smartbox. (n.d.). Getting started."}}
        self.assertEqual(self.j.source_label(["a"], bib), "小林哲則（2002）")
        self.assertEqual(self.j.source_label(["b"], bib), "Clark ら（2019）")
        self.assertEqual(self.j.source_label(["c", "a"], bib), "Smartbox・小林哲則（2002）")

    def test_context_is_capped_on_the_side_away_from_the_verbatim(self):
        long = "あ" * 150 + "い" * 150
        u = {"excerpts": [{"id": "k#e1", "before": long, "after": long}]}
        before = self.j.text_at(u, "excerpt.前")
        after = self.j.text_at(u, "excerpt.後")
        self.assertTrue(before.startswith("…") and before.endswith("い"))  # 前の文は、逐語に近い末尾を残す
        self.assertTrue(after.endswith("…") and after.startswith("あ"))   # 後の文は、逐語に近い先頭を残す
        self.assertEqual(len(before), self.j.CONTEXT_CAP + 1)

    def test_language_pair(self):
        """本文と原典の言語の組。日本語の本文は英語のコマンド名を多く含んでも ja と数える。"""
        self.assertEqual(self.j.lang_of('Word の場合、"delete that"・"bold that"・"go to end of sentence" が解釈される'), "ja")
        self.assertEqual(self.j.lang_of("cells without labels cannot be activated."), "en")
        self.assertEqual(self.j.lang_of("12.5 (3)"), "")
        u = {"sentence": "ラベルの無いセルは選べない。",
             "excerpts": [{"id": "a#e1", "verbatim": "cells without labels cannot be activated."},
                          {"id": "b#e1", "verbatim": "ラベルが無ければ選べない。"}]}
        self.assertEqual(self.j.lang_pair(u), "ja/en+ja")
        self.assertEqual(self.j.lang_pair(dict(u, excerpts=u["excerpts"][:1])), "ja/en")
        self.assertEqual(self.j.lang_pair({"scope": "excerpt", "excerpts": u["excerpts"][:1]}), "en")  # 抜き書きは原典の言語だけ

    def test_order_flags_only_judgments_heavier_than_the_record(self):
        """order を持つ型は、記録より重いと判定したときだけ印にする。軽い判定は印にしない。"""
        c = {"compare": "citation.原文との差", "order": [["一致", "言い換え"], ["限定つき一般化"], ["外挿"]]}
        st = self.j.judge_status
        self.assertEqual(st(c, "言い換え", ["一致"]), "一致")            # 同じ重さ
        self.assertEqual(st(c, "外挿", ["言い換え"]), "食い違い")         # 記録より重い
        self.assertEqual(st(c, "言い換え", ["限定つき一般化"]), "記録より軽い")
        self.assertEqual(st(c, "判定できない", ["一致"]), "判定できない")
        self.assertEqual(st({"compare": "x"}, "言い換え", ["一致"]), "食い違い")  # order が無ければ、ラベルの一致だけを見る
        self.assertNotIn("記録より軽い", self.j.FLAGGED)

    def test_endpoint_warning(self):
        """送る宛先が既定と違うか https でないとき、鍵がその宛先へ送られる注意を出す。"""
        w = self.j.endpoint_warning
        self.assertEqual(w(cl.JevClassifier()), "")
        self.assertIn("既定", w(cl.JevClassifier(endpoint="https://example.com/v1")))
        self.assertIn("https でない", w(cl.JevClassifier(endpoint="http://example.com/v1")))
        self.assertNotIn("https でない", w(cl.JevClassifier(endpoint="http://127.0.0.1:9/v1")))  # 手元の試験用

    def test_expected_flag_and_twin(self):
        self.assertIs(self.ev.expected_flag({"id": "c1"}, "cite.diff"), False)       # 承認済み: 印が立たないのが正しい
        self.assertIs(self.ev.expected_flag({"id": "m1", "flag": ["cite.diff"]}, "cite.diff"), True)
        self.assertIsNone(self.ev.expected_flag({"id": "m1", "flag": ["cite.diff"]}, "cite.x"))  # flag に無い型は数えない
        by = {"m1": {"id": "m1", "base": "c1", "split": "tune", "flag": ["cite.diff"], "claim": "ja"}, "c1": {"id": "c1"}}
        t = self.ev.resolve_twin({"id": "m1.en", "twin": "m1", "claim": "en"}, by)
        self.assertEqual((t["base"], t["split"], t["flag"], t["claim"]), ("c1", "tune", ["cite.diff"], "en"))
        self.assertEqual(self.ev.resolve_twin({"id": "c1.en", "twin": "c1", "claim": "en"}, by)["base"], "c1")

    def test_eval_report_splits_by_language_pair_when_mixed(self):
        import contextlib
        import io
        rows = [{"variant": "設定", "rep": 0, "item": i, "split": "tune", "lang": lang, "type": "cite.diff", "label": "外挿",
                 "status": "食い違い", "margin": 0.5, "flagged": True, "expected": exp, "ok": exp}
                for i, lang, exp in (("c1", "ja/ja", False), ("m1", "ja/en", True))]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.ev._eval_report(rows, [("設定",)])
        out = buf.getvalue()
        self.assertIn("言語の組（本文/原典）ごと", out)
        self.assertIn("tune ja/en", out)
        self.assertIn("tune ja/ja", out)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.ev._eval_report(rows[:1], [("設定",)])
        self.assertNotIn("言語の組", buf.getvalue())  # 一つの組だけなら、分けた表は出さない


class AdapterTest(unittest.TestCase):
    """アダプタの契約。要求の形と応答の読み方。"""

    ASKS = [cl.Ask(type="t.a", labels=("甲", "乙", "判定できない"), question="どれか。 {about}",
                   gloss=(("甲", "こう"),), about="対象の文")]

    def test_payload(self):
        p = cl.jev_payload("m", "state", self.ASKS)
        q = p["questions"]["q1"]
        self.assertEqual(p["state"], "state")
        self.assertEqual(q["type"], "choice")
        self.assertEqual(q["instructions"], "どれか。 対象の文")
        self.assertEqual(q["criteria"], {"1": "甲：こう", "2": "乙", "3": "判定できない"})

    def test_parse_picks_highest_and_ties_keep_order(self):
        v = cl.jev_parse({"answers": {"q1": {"probabilities": {"1": 0.2, "2": 0.5, "3": 0.5}}}}, self.ASKS)[0]
        self.assertEqual(v.label, "乙")
        self.assertEqual(v.score, 0.5)

    def test_parse_unusable_answer_is_none(self):
        self.assertEqual(cl.jev_parse({"answers": {"q1": {"probabilities": {"9": 1.0, "x": 0.1}}}}, self.ASKS), [None])
        with self.assertRaises(cl.ClassifierUnavailable):
            cl.jev_parse({"nope": 1}, self.ASKS)

    def test_unknown_provider_is_refused_and_none_means_unused(self):
        self.assertIsNone(cl.make_classifier({}))
        with self.assertRaises(ValueError):
            cl.make_classifier({"provider": "nope"})

    def test_base_classifier_judges_nothing(self):
        self.assertEqual(cl.Classifier().classify("s", self.ASKS), [None])


if __name__ == "__main__":
    unittest.main()
