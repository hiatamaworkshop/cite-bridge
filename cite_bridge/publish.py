# -*- coding: utf-8 -*-
"""公開物の書き出し（publish）。チェックポイントの地点から、公開用の JSON を書く（SPEC §12）。元のファイルは指紋だけを残して添えない。

作業中のファイルは変えない。書くのは -o のフォルダだけである。
"""
from pathlib import Path
import datetime
import hashlib
import json
import re
import sys
from . import config as cfg
from .bib import doi_of, grade_of, parse_bib
from .blocks import parse_blocks
from .check import run_check
from .checkpoint import tool_version
from .derive import derive_excerpts
from .manuscript import (
    SOURCE_CHECK_RE,
    approval_state,
    approver_key,
    approver_kind,
    evidence_hash,
    family_label,
    fingerprint,
    heading_at,
    independence_problem,
    manuscript_marks,
    mask_comments,
    parse_source_check,
    sentence_at,
    source_check_state,
    summary_fingerprint,
    uncounted_approval,
    unmark,
    verbatim_fingerprint,
    writer_of,
)
from .source import Source, locate, normalize, sentence_bounds
from .util import _sha256

FORMAT = "cite-bridge-publication/2"  # 番号を上げる条件は SPEC §12.6
SPEC = {"fingerprint": "sha1-8", "identity": "sha256-jcs"}  # 指紋（SPEC §4）と ID（§12.2）の定義の名前。定義を変えたら名前を変える
RESULT_WORDS = {"一致": "match", "違う": "differs"}  # 原本での確認の結果。作業中のファイルの読み方は変えず、対応表にだけ持つ
PLACE = "<公開物の DOI か URL>"  # 論文に書く文の置き場所。書き出すときには決まっていないので、書く人が埋める
SPEC_URL = "https://github.com/hiatamaworkshop/cite-bridge/blob/v{version}/SPEC.md"  # main でなく版のタグを指す。開けるのはタグを公開した後
SETTINGS = {"reference", "published_by", "license", "withhold_verbatim", "names", "notes", "replaces", "people"}


def canonical(obj):
    """ID にかける前の直列化（RFC 8785 のうち、この形で効く範囲）。鍵を整列し、空白を入れず、UTF-8 のまま書く。数は整数だけ。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def publication_id(doc):
    """公開物の ID（SPEC §12.2）。format・spec・content・records だけから作る。"""
    core = {k: doc[k] for k in ("format", "spec", "content", "records")}
    return "sha256-" + hashlib.sha256(canonical(core).encode("utf-8")).hexdigest()


def verbatim_sha256(verbatim):
    """逐語から空白（SPEC §4）を除いた文字列の SHA-256 の全桁（SPEC §12.3）。"""
    return hashlib.sha256(re.sub(r"\s", "", verbatim).encode("utf-8")).hexdigest()


def settings():
    """設定の [publication] を読み、検査して返す。"""
    s = dict(cfg.PUBLICATION)
    unknown = sorted(set(s) - SETTINGS)
    if unknown:
        sys.exit(f"[publication] に知らない鍵がある: {unknown}（{sorted(SETTINGS)}）")
    for k in ("names", "notes"):
        s.setdefault(k, "show")
        if s[k] not in ("show", "hide"):
            sys.exit(f"[publication] {k} は show か hide（{s[k]!r}）")
    s.setdefault("withhold_verbatim", [])
    if not isinstance(s["withhold_verbatim"], list) or not all(isinstance(x, str) for x in s["withhold_verbatim"]):
        sys.exit("[publication] withhold_verbatim は、文献の key か抜き書きの ID（key#e1）の並び")
    s.setdefault("people", {})
    if not s.get("published_by"):
        sys.exit("[publication] published_by（公開する者）が要る")
    return s


def find_manifest(path):
    """(マニフェストの Path, 中身)。path を省くと、チェックポイントの置き場の最新のもの。"""
    if path:
        p = Path(path)
    else:
        found = sorted(cfg.CKPT_DIR.glob("*.json")) if cfg.CKPT_DIR.is_dir() else []
        if not found:
            sys.exit(f"マニフェストが無い（{cfg.CKPT_DIR.as_posix()}）。checkpoint で書いてから publish する")
        p = found[-1]
    if not p.is_file():
        sys.exit(f"マニフェスト {p.as_posix()} が無い")
    m = json.loads(p.read_text(encoding="utf-8"))
    if m.get("format") != "cite-bridge-manifest/1":
        sys.exit(f"{p.as_posix()} はマニフェスト（cite-bridge-manifest/1）でない")
    return p, m


def manifest_mismatches(m, texts):
    """マニフェストの files と、今のファイルの指紋の食い違い（文の並び）。空なら合っている。"""
    def sha(path):
        return _sha256(path) if Path(path).is_file() else None
    out = []
    files = m.get("files", {})
    now = {"config": str(cfg.CONFIG_USED), "bibliography": str(cfg.BIB), "citations": str(cfg.CIT)}
    for k in ("config", "bibliography", "manuscript", "citations"):
        rec = files.get(k)
        if not rec:
            continue
        if k in now and Path(rec["path"]) != Path(now[k]):
            out.append(f"{k}: マニフェストは {rec['path']}、今の設定は {now[k]}")
        elif sha(rec["path"]) != rec["sha256"]:
            out.append(f"{k}: {rec['path']} がマニフェストの後に変わった" if sha(rec["path"]) else f"{k}: {rec['path']} が無い")
    for name, cur in (("excerpts", {p.as_posix(): _sha256(p) for p in sorted(cfg.EXC_DIR.glob("*.md"))}),
                      ("texts", {t: _sha256(t) for t in texts})):
        old = files.get(name, {})
        for p in sorted(set(old) | set(cur)):
            if p not in cur:
                out.append(f"{name}: {p} が無い")
            elif p not in old:
                out.append(f"{name}: {p} はマニフェストに無い")
            elif old[p] != cur[p]:
                out.append(f"{name}: {p} がマニフェストの後に変わった")
    return out


def _masked(value, hide):
    """記入の値。名前を出さないときは、先頭の名前（書き手）の種類と日付だけにする（SPEC §12.4、C80）。

    名前の後の字には姓より後ろの名前や括弧の中の名前が残りうるので出さない。先頭の名前が読めない値も、元の字を出さない。
    """
    if not hide or not value:
        return value or ""
    date = _date(value)
    kind = approver_key(writer_of(value))
    return f"{kind} {date}" if date else kind


def _who(by, hide):
    """記録の by・kind・family。名前を出さないときは by を null にする。一覧に無い者の kind は unlisted。

    family はマニフェストの decided_by と同じく正規化した系統（family_label。C79）。並んだ記録から承認の内訳を検算できるようにする。
    """
    return {"by": None if hide else by, "kind": approver_kind(by) or "unlisted", "family": family_label(by)}


def _date(value):
    m = re.search(r"\d{4}-\d{2}-\d{2}", value or "")
    return m.group(0) if m else None


def _source_entry(key, bib, grade, txt, withheld):
    entry = (bib.get(key) or {}).get("entry", "")
    urls = [u.rstrip(".,;") for u in re.findall(r"https?://[^\s（）()<>\[\]]+", entry)]
    url = next((u for u in urls if not re.match(r"https?://(?:dx\.)?doi\.org/", u)), None)  # DOI の URL は doi の欄に持つ
    src = Source(txt) if txt else None
    head = src.head if src else {}
    file = None
    if src and src.kind in ("extract", "snapshot") and head.get("sha256"):
        file = {"sha256": head["sha256"], "pages": int(head["pages"]) if head.get("pages", "").isdigit() else None,
                "ocr_pages": head.get("ocr_pages") or None}
    return {"key": key, "entry": entry, "doi": doi_of(entry), "url": url, "accessed": (bib.get(key) or {}).get("accessed"),
            "retrieved": head.get("retrieved") if src and src.kind == "snapshot" else None,
            "grade": grade, "file": file, "verbatim_published": not withheld}


def part_of_sentence(derived, verbatim, src):
    """逐語が原典の文の一部か（SPEC §12.1、C88）。分からなければ None。

    所在が無いとき（照合できない、不在の抜き書き）と、近似一致のとき（字が違い、当たった範囲が確かでない）は分からない。
    含む文のうち逐語の外に残る字が、箇条書きの記号や空白だけなら、文の全体とみなす。
    導く欄の @含む文 は 600 字で切るので使わず、抽出テキストの文の全体を見る（C92）。
    """
    if src is None or "所在" not in derived or derived.get("照合", "").startswith("近似一致"):
        return None
    _, a, b = locate(verbatim, src)
    _, s0, e1, _ = sentence_bounds(src, a, b)
    return bool(normalize(src.raw[s0:a] + src.raw[b:e1], "alnum")[0])


def build(manifest, conf, published_at, coverage):
    """公開用の JSON（辞書）を作る。書き込まない。coverage は今の検査の網羅の数（前の版のマニフェストには無い欄がある。C86）。"""
    hide = conf["names"] == "hide"
    notes = conf["notes"] == "show"
    withhold = set(conf["withhold_verbatim"])
    bib = parse_bib()
    exc = {}       # key#e1 -> (書く欄, 導く欄, 記録の欄, 文献の導く欄)
    cache = {}     # 抽出テキストの Path -> Source
    for path, (hd, bd) in derive_excerpts(bib, cache).items():
        head, blocks = parse_blocks(path)
        for b in blocks:
            exc[f"{head['title']}#{b['id']}"] = (b["fields"], bd.get(b["id"], {}), b.get("records", {}), hd)
    fields = {k: v[0] for k, v in exc.items()}

    head, blocks = parse_blocks(cfg.CIT)
    target = Path(head["fields"].get("対象", ""))
    text = mask_comments(target.read_text(encoding="utf-8"))
    pos = {cid: off for cid, off, _ in manuscript_marks(text)}
    citations, approvals, used, pointer_keys = [], [], [], []
    seen = set()
    for b in sorted(blocks, key=lambda b: pos.get(b["id"], 10 ** 9)):
        cid, f = b["id"], b["fields"]
        if cid not in pos or cid in seen:
            continue
        seen.add(cid)
        sent = sentence_at(text, pos[cid])
        fp = fingerprint(sent)
        refs = [r.strip() for r in f.get("抜き書き", "").split(",") if r.strip()] if f.get("種類") == "主張" else []
        ev = evidence_hash(refs, fields, f.get("人の読み", "")) if refs else ""
        citations.append({
            "id": cid, "kind": f.get("種類", ""), "sentence": unmark(sent).strip(), "sentence_fingerprint": fp,
            "excerpts": refs, "source": f.get("文献", ""), "reason": f.get("理由", ""), "interpretation": f.get("解釈", ""),
            "human_reading": f.get("人の読み", ""), "human_reading_by": _masked(f.get("人の読みの記入", ""), hide),
            "diff": f.get("原文との差", ""), "not_quotes": f.get("引用でない句", ""),
            "written_by": _masked(f.get("記入", ""), hide), "evidence_fingerprint": ev,
            "section": heading_at(text, pos[cid])})
        if f.get("種類") != "主張":
            if f.get("文献"):
                pointer_keys.append(f["文献"])
            continue
        used += [r for r in refs if r in exc and r not in used]
        state, by = approval_state(f, b.get("records", {}), fp, ev)
        if state == "承認済" and not uncounted_approval(state, by, f, fields):  # 数えた承認だけを並べる
            approvals.append({"citation": cid, **_who(by, hide), "date": _date(f.get("承認", "")),
                              "note": (f.get("承認の理由") or None) if notes else None,
                              "sentence_fingerprint": fp, "evidence_fingerprint": ev})

    excerpts, summary_checks, source_checks = [], [], []
    for eid in used:
        f, d, rec, hd = exc[eid]
        key = eid.split("#")[0]
        out = key not in withhold and eid not in withhold
        absent = cfg.is_absence(f)  # 不在の抜き書き。逐語は無く、指紋は探した語から作る（SPEC §4、§12.1）
        verbatim = cfg.checked_text(f)
        src = cache.get(Path(hd["抽出"])) if hd.get("抽出") else None
        excerpts.append({
            "id": eid, "verbatim": verbatim if out and not absent else None, "verbatim_fingerprint": verbatim_fingerprint(verbatim),
            "verbatim_sha256": None if absent else verbatim_sha256(verbatim),
            "searched_terms": f["探した語"] if absent else "", "strength": f.get("強さ", ""), "summary": f.get("要約", ""),
            "not_said": f.get("言っていないこと", ""), "secondary_source": f.get("孫引き", ""), "translation": f.get("訳", ""),
            "alternate_location": f.get("別の所在", ""), "evidence_kind": cfg.evidence_kind(f),
            "written_by": _masked(f.get("記入", ""), hide), "summary_fingerprint": summary_fingerprint(f),
            "derived": {"match": d.get("照合", ""), "location": d.get("所在", ""), "section_kind": d.get("節の種類", ""),
                        "human_check": d.get("要ヒューマンチェック", ""), "hits": d.get("当たり", ""),
                        "part_of_sentence": part_of_sentence(d, verbatim, src)}})
        writer = writer_of(f.get("記入"))
        if f.get("要約の確認"):
            name = f["要約の確認"].split()[0]
            if rec.get("要約の確認時の指紋") == summary_fingerprint(f) and not independence_problem(name, [writer]):
                summary_checks.append({"excerpt": eid, **_who(name, hide), "date": _date(f["要約の確認"]),
                                       "summary_fingerprint": summary_fingerprint(f)})
        checker, problem = source_check_state(f, rec, verbatim, writer)
        if f.get("原本での確認") and checker and not problem:
            _, result, page, note = parse_source_check(f["原本での確認"])
            source_checks.append({"excerpt": eid, **_who(checker, hide), "date": SOURCE_CHECK_RE.match(f["原本での確認"]).group(2),
                                  "result": result, "page": page, "note": (note or None) if notes else None,
                                  "verbatim_fingerprint": verbatim_fingerprint(verbatim)})

    sources = []
    hds = {k.split("#")[0]: v[3] for k, v in exc.items()}
    for key in dict.fromkeys([e.split("#")[0] for e in used] + pointer_keys):
        grade, txt = grade_of(key, bib)
        withheld = any(e == key or e.startswith(key + "#") for e in withhold)
        sources.append(_source_entry(key, bib, hds.get(key, {}).get("格", grade), txt, withheld))

    mfile = manifest.get("files", {}).get("manuscript") or {}
    title = re.search(r"^# (.+)$", text, re.M)
    doc = {
        "format": FORMAT, "id": None, "spec": dict(SPEC), "tool": tool_version(),
        "vocabulary": {"strength": {v: k for k, v in cfg.VALUE_ALIASES["強さ"].items()},
                       "diff": {v: k for k, v in cfg.VALUE_ALIASES["原文との差"].items()},
                       "kind": {v: k for k, v in cfg.VALUE_ALIASES["種類"].items()},
                       "evidence_kind": {v: k for k, v in cfg.VALUE_ALIASES["根拠の種類"].items()},
                       "result": dict(RESULT_WORDS)},
        "content": {"manuscript": {"title": title.group(1).strip() if title else None,
                                   "file": {"path": mfile.get("path"), "sha256": mfile.get("sha256")}},
                    "sources": sources, "excerpts": excerpts, "citations": citations},
        "records": {"approvals": approvals, "summary_checks": summary_checks, "source_checks": source_checks,
                    "decided_by": manifest.get("decided_by", {}), "coverage": coverage,
                    "classifier": manifest.get("classifier")},
        # 発表した論文の指し方は ID に入れない（論文に ID を書いてから DOI が決まるので、中身に入れると順序が循環する）
        "publication": {"published_by": conf["published_by"], "published_at": published_at, "license": conf.get("license") or None,
                        "reference": conf.get("reference") or None,
                        "checkpoint": manifest.get("checkpoint"), "replaces": conf.get("replaces") or None,
                        "people": {} if hide else {str(k): {"orcid": (v or {}).get("orcid")} for k, v in conf["people"].items()},
                        "files": {}},
    }
    doc["id"] = publication_id(doc)
    return doc


def _source_path(path):
    """publication.files に元のファイルを書くときの名前（source/ の下のパス）。作業フォルダの外や絶対パスは、名前だけにする。"""
    p = Path(path)
    parts = [x for x in p.parts if x not in ("..", ".", p.anchor)]
    return "source/" + ("/".join(parts) if not p.is_absolute() and ".." not in p.parts else p.name)


def statement(doc):
    """論文か保管庫の説明の欄に書く文。数・ID・版は公開物の値を写す（書き写しの誤りを防ぐ。C85）。置き場所は書く人が埋める。"""
    cov, version = doc["records"]["coverage"], doc["tool"]["version"]
    excluded = f"、引用でないと除いたのは {cov['excluded']} 件" if cov["excluded"] else ""  # 書かないと、足しても全体にならない
    return (f"この論文の引用の一部について、根拠と突き合わせた記録を、cite-bridge {version} の公開物として公開している"
            f"（置き場所 {PLACE}、ID {doc['id']}）。"
            f"本文の出典 {cov['total']} 件のうち、内容を、著者が用意した根拠（原典から写した逐語か、原典で語を探した結果）と突き合わせたのは {cov['content_checked']} 件、"
            f"文献が書誌にあることだけを見たのは {cov['source_only']} 件{excluded}で、"
            f"残る {cov['unmarked']} 件については何も確かめていない。"
            f"記録の形と確かめ直し方は、cite-bridge の仕様（{SPEC_URL.format(version=version)}）の §12 と §4 にある。")


def cmd_publish(args):
    """チェックポイントの地点から、公開物を書き出す（SPEC §12）。マニフェストと今のファイルが合うときだけ書く。"""
    conf = settings()
    if args.reference:  # 論文の DOI は提出の後に決まる。設定を変えるとマニフェストと合わなくなるので、引数で渡せる（C81）
        conf["reference"] = args.reference
    out = Path(args.out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        sys.exit(f"{out.as_posix()} は空のフォルダでない（公開物は書き換えない。新しいフォルダへ書き出す）")
    mpath, manifest = find_manifest(args.checkpoint)
    r = run_check()
    bad = manifest_mismatches(manifest, r["texts"])
    if bad:
        for b in bad:
            print("違い ", b)
        sys.exit(f"--- 公開物を書かなかった（マニフェスト {mpath.as_posix()} と今のファイルが合わない {len(bad)} 件。checkpoint を書き直す）")
    if r["errors"] or r["notes"]:  # マニフェストの後に道具を替えたなど、ファイルは同じでも今の検査を通らない場合
        sys.exit(f"--- 公開物を書かなかった（今の検査で整合の崩れ {len(r['errors'])} 件、確認待ち {len(r['notes'])} 件。check で確かめる）")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = build(manifest, conf, now, r["coverage"])

    # 元のファイル（引用・抜き書き・設定・マニフェスト）は、名前と指紋だけを残して添えない。
    # 前後の文、引用の無い抜き書き、指摘、名前など、公開物に出さないもの（§12）を含むため（C80）
    files = manifest.get("files", {})
    listed = [files[k]["path"] for k in ("citations", "config") if files.get(k)]
    # 抜き書きのファイル名は文献の key なので、content.sources に無い文献のファイルは載せない（C83）
    public = {s["key"] for s in doc["content"]["sources"]}
    listed += [p for p in files.get("excerpts", {}) if parse_blocks(Path(p))[0]["title"] in public] + [mpath.as_posix()]
    for path in listed:
        doc["publication"]["files"][_source_path(path)] = {"sha256": _sha256(path), "included": False}
    out.mkdir(parents=True, exist_ok=True)
    (out / "publication.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    c = doc["content"]
    kept = sum(1 for e in c["excerpts"] if e["verbatim"] is None and not e["searched_terms"])  # 不在の抜き書きは逐語を持たない
    print(f"ok publish: {(out / 'publication.json').as_posix()}")
    print(f"  ID: {doc['id']}")
    print(f"  引用 {len(c['citations'])} 件、抜き書き {len(c['excerpts'])} 件（逐語を外したもの {kept} 件）、文献 {len(c['sources'])} 件")
    cov = r["coverage"]
    print(f"  網羅: 原稿の出典らしきもの {cov['total']} 件 = 内容を根拠と突き合わせたもの {cov['content_checked']} + 文献の存在だけ {cov['source_only']}"
          f" + 引用でないと判断したもの {cov['excluded']} + 受け持っていないもの {cov['unmarked']}"
          + ("" if cov["declared_total"] is None else f"（著者が数えた全体 {cov['declared_total']}）"))
    no_doi = [s["key"] for s in c["sources"] if not s["doi"]]
    print(f"  DOI: 文献 {len(c['sources'])} 件のうち、書誌に DOI があるもの {len(c['sources']) - len(no_doi)}"
          + (f"、無いもの {len(no_doi)}（{', '.join(no_doi)}）。DOI のある文献は、書誌に書いてから書き出し直す" if no_doi else ""))
    print("  論文の本文か補足資料と、保管庫の説明の欄に書く文（置き場所を埋め、仕様の URL が開けるかを確かめる）:")
    print(f"  {statement(doc)}")
