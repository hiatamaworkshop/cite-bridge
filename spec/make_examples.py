# -*- coding: utf-8 -*-
"""spec/vectors.json、公開物の例三つ（spec/publication*.example.json）、review の JSON の例（spec/review.example.json）を作る（C58、C62、C82）。

使い方: python spec/make_examples.py（SPEC.md の例を直したとき、公開物の形を変えたときに走らせる）
公開物と review の例は、日付（承認と確認の日、書き出しの時刻）が走らせた日になるので、走らせるたびに ID も変わる。
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "tests"))
import test_bridge as tb  # noqa: E402
import test_spec  # noqa: E402
from test_publish import APPROVERS  # noqa: E402

out = root / "spec"
out.mkdir(exist_ok=True)


def block(prefix):
    return json.loads(re.search(r"```json\n(.*?)\n```", test_spec.section(prefix), re.S).group(1))


vectors = {
    "about": "cite-bridge の SPEC.md の例の、機械で読める写し。正本は SPEC.md の §4 と §12.2。",
    "fingerprint": "sha1-8", "identity": "sha256-jcs",
    "whitespace": [f"{ord(c):04X}" for c in test_spec.SPEC_WHITESPACE],
    "fingerprints": block("## 4."),
    "publication": block("### 12.2"),
}
(out / "vectors.json").write_text(json.dumps(vectors, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

# ---- 公開物の例。試験の小さな一式に DOI と承認者の一覧を足し、承認と確認を記録して書き出す。
# 三つ書く。最小の例（publication.example.json）と、境界の例二つ（SPEC §12 で別の実装が踏みやすい点。C62）。
# names = "hide" は公開物全体の設定で、names = "show" と同居できないので、境界の例は二つに分ける。
SUMMARY = "応答の遅延には触れていない。"
NO_HIT = "latency、遅延、レイテンシ"
HIT = "noise、雑音"  # 試験の原典の 3 頁目（§4 Discussion）に noise が一度ある
PUBLICATION = ('[publication]\npublished_by = "Example Lab"\nlicense = "CC-BY-4.0"\n'
               'reference = "https://doi.org/10.9999/example.paper"\n')


def build(conf, patch, steps, output=None):
    """一時フォルダに一式を作り、steps（bridge.py の引数の並び）を走らせて、publish の公開物を返す。patch は {パス: 文字列}。

    output（bridge.py の引数の並び）を渡せば、公開物を書かずに、その標準出力の JSON を返す。
    """
    d = Path(tempfile.mkdtemp())
    try:
        doe = "Doe, J. (2020). A study of things. *Journal of Things*, 1(1), 1–3."
        files = {"bridge/bridge.toml": conf, "bib.md": tb.BIB.replace(doe, doe + " https://doi.org/10.9999/JT.2020.001"),
                 "refs/_txt/doe2020.txt": tb.PAPER, "refs/_txt/yamada2002.txt": tb.JA_PAPER,
                 "bridge/excerpts/doe2020.md": tb.EXCERPTS, "manuscript.md": tb.MANUSCRIPT, "bridge/citations.md": tb.CITATIONS}
        files.update(patch)
        for name, text in files.items():
            p = d / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")

        def run(*args):
            r = subprocess.run([sys.executable, "-X", "utf8", str(tb.BRIDGE), *args], cwd=d, capture_output=True, text=True,
                               encoding="utf-8", env=tb.BridgeTest.clean_env())
            assert r.returncode == 0, (args, r.stdout + r.stderr)
            return r.stdout

        for args in steps:
            run(*args)
        if output:
            return json.loads(run(*output))
        run("checkpoint", "--by", "tester")
        run("publish", "-o", "pub")
        doc = json.loads((d / "pub/publication.json").read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # 道具の指し方は、作った手元の状態（コミット、未コミットの変更）を持たせない
    doc["tool"]["commit"], doc["tool"]["dirty"] = None, False
    return doc


def write(name, doc):
    (out / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


BASIC = [("derive",), ("approve", "c001", "--by", "tester", "--note", "原文のとおり"), ("confirm", "doe2020#e1", "--by", "tester"),
         ("confirm", "doe2020#e1", "--source", "--by", "tester", "--page", "p.2 §3")]

# 最小の例: 通常の逐語の抜き書き 1 件、human の承認 1 件、要約の確認と原本での確認
basic = build(tb.CONFIG + APPROVERS + PUBLICATION, {}, BASIC)
write("publication.example.json", basic)

# 境界の例 1（names = "show"）: 逐語を外した抜き書き（§12.3）、不在の抜き書きの探した語と当たり（§12.1）、別の所在、
# 指示の引用（§12.1）、model の承認を数えた内訳（approval.count_model = true。§12.5）
absent = "\n## {}\n探した語: {}\n要約: " + SUMMARY + "\n記入: test\n"
excerpts = tb.EXCERPTS.replace("記入: test\n", "別の所在: 訳書 p.5\n記入: test\n", 1) + absent.format("e4", NO_HIT) + absent.format("e5", HIT)
conf = (tb.CONFIG + '[approvers]\ntester = "human"\ntest = "model:acme"\nreviewer = "model:other"\n[approval]\ncount_model = true\n'
        + PUBLICATION + 'withhold_verbatim = ["doe2020#e1"]\n')
patch = {"bridge/excerpts/doe2020.md": excerpts,
         "manuscript.md": tb.MANUSCRIPT + "\nYamada らの研究もある（山田, 2002）〔c002〕。\n",
         "bridge/citations.md": tb.CITATIONS.replace("抜き書き: doe2020#e1", "抜き書き: doe2020#e1, doe2020#e4, doe2020#e5")
         + "\n## c002\n種類: 指示\n文献: yamada2002\n"}
steps = [("derive",), ("approve", "c001", "--by", "reviewer", "--note", "別の系統の model の確認")]
steps += [("confirm", f"doe2020#{e}", *opt, "--by", "tester") for e in ("e1", "e4", "e5") for opt in ((), ("--source",))]
boundaries = build(conf, patch, steps)
write("publication.boundaries.example.json", boundaries)

# 境界の例 2（names = "hide"）: 記録の by が null、記入が種類と日付だけになる（§12.4）
patch = {"bridge/excerpts/doe2020.md": tb.EXCERPTS.replace("記入: test\n", "記入: test 2026-01-02\n", 1)}
hidden = build(tb.CONFIG + APPROVERS + PUBLICATION + 'names = "hide"\n', patch, BASIC)
write("publication.hidden.example.json", hidden)
# review の JSON の例: 未承認の主張の引用（notes）と、書誌に無い文献を指す指示の引用（errors）
patch = {"manuscript.md": tb.MANUSCRIPT + "\nほかの研究もある（佐藤, 2001）〔c002〕。\n",
         "bridge/citations.md": tb.CITATIONS + "\n## c002\n種類: 指示\n文献: sato2001\n"}
review = build(tb.CONFIG + APPROVERS, patch, [("derive",)], output=("review", "--json", "--all"))
for it in review["citations"]:  # 道具の指し方（作った手元のパス）は持たせない
    it["commands"] = {k: [c.replace(tb.BRIDGE.as_posix(), "bridge.py") for c in v] if isinstance(v, list)
                      else v.replace(tb.BRIDGE.as_posix(), "bridge.py") for k, v in it["commands"].items()}
write("review.example.json", review)

print("ok", basic["id"], boundaries["id"], hidden["id"], len(vectors["fingerprints"]), len(vectors["publication"]))
