# -*- coding: utf-8 -*-
"""人が確かめるための材料（md・JSON・承認の HTML）。"""
from pathlib import Path
from urllib.parse import quote as url_quote
import datetime
import re
import sys
from . import config as cfg
from .approve import default_approver
from .bib import parse_bib
from .blocks import parse_blocks
from .check import run_check
from .derive import derive_excerpts, human_check_reasons, printed_page
from .manuscript import (
    approval_state,
    approver_family,
    approver_kind,
    approver_label,
    coverage_items,
    evidence_hash,
    fingerprint,
    heading_at,
    independence_problem,
    mark_keys,
    manuscript_marks,
    mask_comments,
    sentence_at,
    source_check_state,
    summary_fingerprint,
    uncounted_approval,
    uncounted_reason,
    unmark,
    verbatim_fingerprint,
    writer_of,
)
from .judge import attach_checks
from .propose import _sources_for, candidate_fp, load_candidates
from .source import context, likely_page, locate, section_at
from .util import find_file

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
REVIEW_FORMAT = "cite-bridge-review/1"  # review --json の形式名（SPEC §5.2）


def template(name):
    """承認の HTML のひな形（templates/review.html と review.js）を読む。"""
    return (TEMPLATE_DIR / name).read_text(encoding="utf-8")


def _pdf_of(key, bib, src):
    """抽出テキスト src の元の PDF。無ければ None。src が無いときは、書誌の PDF が一つならそれ。"""
    names = bib.get(key, {}).get("pdfs", [])
    pdf = None
    for name in names:
        if (len(names) == 1) if src is None else find_file(cfg.TXT_DIR, Path(name).stem + ".txt") == src.path:
            pdf = find_file(cfg.PDF_DIR, name)
    if pdf is None and (cfg.WEB_DIR / f"{key}.pdf").exists():
        pdf = cfg.WEB_DIR / f"{key}.pdf"
    return pdf if pdf is not None and pdf.exists() else None


def _text_fragment(verbatim):
    """Web のページで逐語の箇所へ移る URL の断片（text fragment）。長い逐語は、始めと終わりの語で範囲を指す。"""
    words = verbatim.split()
    parts = [" ".join(words)]
    if len(parts[0]) > 80 and len(words) > 10:
        parts = [" ".join(words[:5]), " ".join(words[-5:])]
    # - , & は断片の書き方の区切りなので、文字として書くときは符号にする
    return ":~:text=" + ",".join(url_quote(p, safe="").replace("-", "%2D") for p in parts)


def source_linker():
    """承認の HTML の根拠に添える、原本へのリンクを作る関数を返す（C97）。

    返す関数は、根拠の辞書から (書誌の一件の文, [(表示, URL), …]) を返す。HTML にだけ出し、review の md と JSON には入れない。
    file: の URL は、HTML を作った PC でだけ開く。保存した生の HTML は、開くとページの script が動くので指さない（写しのテキストを指す）。
    """
    bib = parse_bib()
    cache = {}

    def links(e):
        key = e["id"].split("#")[0].split("（新 ")[0]
        if key not in bib:
            return "", []
        _, src = _sources_for(key, bib, cache)
        verbatim = "" if e.get("searched_terms") else e.get("verbatim", "")  # 不在の抜き書きは、指す箇所が無い
        out = []
        pdf = _pdf_of(key, bib, src)
        if pdf is not None:
            page, guess = None, ""
            if src is not None and verbatim:
                _, a, _ = locate(verbatim, src)
                page = src.page_of(a) if a is not None else likely_page(verbatim, src)
                guess = "" if a is not None else "推定 "
            out.append((f"原本の PDF（{guess}{page} 頁目）" if page else "原本の PDF",
                        pdf.resolve().as_uri() + (f"#page={page}" if page else "")))
        if src is not None and src.kind == "snapshot":
            url = src.head.get("url", "").strip()
            if url.startswith(("https://", "http://")):
                if verbatim and src.head.get("type") == "html":
                    url += ("" if "#" in url else "#") + _text_fragment(verbatim)
                out.append(("今の Web ページ", url))
            out.append((f"保存した写し（取得 {src.head.get('retrieved', '不明')}）", src.path.resolve().as_uri()))
        return bib[key]["entry"], out

    return links


def _page_image(key, bib, src, quote, outdir):
    """根拠の逐語がある頁を PNG にする。PDF が無ければ None。

    照合で見つからない逐語は、断片の当たりがいちばん多い頁（likely_page、C70）を画像にする。その頁も決められなければ None。
    """
    label, a, _ = locate(quote, src)
    page = src.page_of(a) if a is not None else likely_page(quote, src)
    if page is None:
        return None
    pdf = _pdf_of(key, bib, src)
    if pdf is None:
        return None
    import pymupdf
    with pymupdf.open(pdf) as doc:
        if not (1 <= page <= len(doc)):  # 抽出テキストの頁数が PDF とずれているときは落とさず画像なしにする
            return None
        out = Path(outdir) / f"{key}_p{page}.png"
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            doc[page - 1].get_pixmap(dpi=150).save(out)
    return out


UNMATCHED = "照合で見つからない"  # 要ヒューマンチェックの理由の語（derive.human_check_reasons）


def guessed_page_note(path):
    """照合で見つからない逐語の頁の画像に添える文（C70）。頁は画像の名前（<key>_p<頁>.png）から読む。"""
    m = re.search(r"_p(\d+)\.png$", str(path))
    page = f"（PDF {m.group(1)}頁目）" if m else ""
    return f"{UNMATCHED}。断片の当たりが多い頁{page}の画像で、違う頁のこともある"


def summaries_confirmed(evidence):
    """根拠がすべてあり、どの要約も確かめてあるか。承認済の引用を確認待ちから外す条件で、md・JSON・HTML で共通に使う。"""
    return all(not e.get("missing") and e.get("summary_checked") for e in evidence)


def nontext(e):
    """根拠（review の JSON の evidence か、依頼の一件）が、文でない根拠（表・グラフ・図）か。欄の無いものは文。"""
    kind = e.get("evidence_kind", cfg.TEXT_KIND)
    return kind != cfg.TEXT_KIND and kind in cfg.EVIDENCE_KINDS  # 語彙の外の値は check が確認待ちにし、ここでは文と同じに出す


def unconfirmed_source(e):
    """要ヒューマンチェックの印があり、原本での確認が有効でない根拠（抜き書き）か。"""
    return bool(e.get("needs_check")) and not e.get("check_ok")


def source_check_fields(ef, rec, d):
    """要ヒューマンチェックの印と、原本での確認の有効（§5.5 の 1）。原本での確認の判定は C2 の source_check_state を使う。"""
    text = cfg.checked_text(ef)  # 逐語。不在の抜き書きでは探した語（SPEC §4）
    _, problem = source_check_state(ef, rec, text, writer_of(ef.get("記入")))
    return {"needs_check": d.get("要ヒューマンチェック", ""), "check_ok": not problem, "check_problem": problem,
            "check_record": ef.get("原本での確認", ""), "verbatim_fp": verbatim_fingerprint(text)}


def absence_fields(ef, d):
    """不在の抜き書きの探した語と当たり（SPEC §2.1、§2.2）。逐語の抜き書きでは、どちらも空の文字列。"""
    return {"searched_terms": ef.get("探した語", "") if cfg.is_absence(ef) else "", "hits": d.get("当たり", "")}


def needs_review(it):
    """確認待ちか。未承認・要再確認・差し戻しの主張と、承認済でも根拠が欠けるか要約が未確認、または要ヒューマンチェックで有効な確認が無い主張。種類が語彙外の引用も含める。"""
    if it["kind"] == "指示":
        return False
    if it["kind"] != "主張":
        return True
    return it["state"] != "承認済" or not summaries_confirmed(it["evidence"]) or any(unconfirmed_source(e) for e in it["evidence"])


def model_approval_of(f, rec, fp, ev, excerpts):
    """model の承認（一覧で model の者と、書き手と同じモデルの承認）の記録を、人が読む形にする（C33）。model の承認でなければ None。

    承認したときの本文と根拠が今と合うかは、approval_state と同じに記録の指紋で比べる。根拠は指紋しか残らないので、合うかだけを出す。
    """
    words = (f.get("承認") or "").split()
    if not words or words[0] in ("未", cfg.RETURNED, "returned"):
        return None
    by = words[0]
    why = uncounted_reason(by, f, excerpts)
    if not why:
        return None
    # 指紋の記録が無い承認（手で書いたもの等）は、何と比べたかが分からないので「記録が無い」（C35）
    text = "記録が無い" if not rec.get("承認時の指紋") else ("合う" if rec["承認時の指紋"] == fp else "変わった")
    evidence = "記録が無い" if not rec.get("承認時の根拠") else ("合う" if rec["承認時の根拠"] == ev else "変わった")
    return {"by": by, "date": words[1] if len(words) > 1 else "", "note": f.get("承認の理由", ""), "why": why,
            "text": text, "evidence": evidence, "approved_text": rec.get("承認時の本文", "") if text == "変わった" else ""}


def issues_of(issues, cid, line=None):
    """check の指摘のうち、引用 cid（重複ブロックがあるときは行 line）に付くものを {code, text} にする（SPEC §5.2）。"""
    return [{"code": i.code, "text": str(i)} for i in issues
            if getattr(i, "cid", None) == cid and (line is None or getattr(i, "line", None) == line)]


def review_data(cids=None, images=None, include_done=False, all_orphans=False, checked=None):
    """人の確認に要る材料を、引用ごとの辞書の並びで返す（review の md と JSON、外の表示が使う）。

    原稿の順に並べる。cids を渡せばそれだけ、渡さなければ確認待ちのもの（needs_review。承認済でも要約が未確認なら入る）。
    include_done なら、承認済と指示もすべて含める。
    checked は run_check() の結果。渡されればそれを使い（check と checkpoint は走らせた結果を渡す）、無ければ走らせる。
    """
    bib = parse_bib()
    cache = {}
    res = derive_excerpts(bib, cache)
    exc = {}
    for path, (hd, bd) in res.items():
        head, blocks = parse_blocks(path)
        for b in blocks:
            exc[f"{head['title']}#{b['id']}"] = (b["fields"], bd.get(b["id"], {}), hd, b.get("records", {}))
    excerpt_fields = {k: v[0] for k, v in exc.items()}
    head, blocks = parse_blocks(cfg.CIT)
    target = Path(head["fields"].get("対象", ""))
    text = mask_comments(target.read_text(encoding="utf-8"))
    pos = {cid: off for cid, off, _ in manuscript_marks(text)}
    checked = run_check() if checked is None else checked
    tool = Path(sys.argv[0]).as_posix()
    who = default_approver()
    items = []

    def ev_of(r):
        if r not in exc:
            return {"id": r, "missing": True}
        ef, d, hd, rec = exc[r]
        st = d.get("照合", "")
        img = None
        # check と publish と同じく、書き手と独立でない model の確認は確認済に数えない（§2.1 の条件 3、C79）
        ok = bool(ef.get("要約の確認")) and rec.get("要約の確認時の指紋") == summary_fingerprint(ef) \
            and not independence_problem(ef["要約の確認"].split()[0], [writer_of(ef.get("記入"))])
        return {"id": r, "verbatim": ef.get("逐語", ""), "location": d.get("所在", ""), "match": st,
                "grade": hd.get("格", ""), "source_check": ef.get("原本での確認", ""), "secondary": ef.get("孫引き", ""),
                "translation": ef.get("訳", ""), "alternate_location": ef.get("別の所在", ""),
                "evidence_kind": cfg.evidence_kind(ef), **absence_fields(ef, d),
                **source_check_fields(ef, rec, d),
                "image": Path(img).as_posix() if img else None,
                "before": d.get("前", ""), "sentence": d.get("含む文", ""), "after": d.get("後", ""),
                "strength": ef.get("強さ", ""), "summary": ef.get("要約", ""), "not_said": ef.get("言っていないこと", ""),
                "written_by": ef.get("記入", ""), "summary_checked": ef["要約の確認"] if ok else None,
                "summary_fp": summary_fingerprint(ef)}

    def new_ev(key, x, n):
        """候補の新しい抜き書き。所在と前後の文は、既存の抜き書きと同じく道具が導く。要ヒューマンチェックの印も同じ規則で導く。"""
        grade, src = _sources_for(key, bib, cache)
        e = {"id": f"{key}（新 {n}）", "new": True, "verbatim": x["逐語"], "grade": grade, "source_check": "", "secondary": "",
             "strength": x["強さ"], "summary": x["要約"], "not_said": x["言っていないこと"], "summary_checked": None,
             "location": "", "match": "照合不能", "before": "", "sentence": "", "after": "", "image": None}
        a = z = None
        if src:
            label, a, z = locate(x["逐語"], src)
            e["match"] = label
            if a is not None:
                sec, _ = section_at(src, a)
                e["location"] = printed_page(bib[key]["entry"], src.page_of(a), src.pages(), src) + " / " + sec
                e["before"], whole, e["after"] = context(src, a, z)
                e["sentence"] = whole or ""
        reasons = "、".join(human_check_reasons(grade, src, e["match"], a, z, x["逐語"]))
        e.update(source_check_fields(x, {}, {"要ヒューマンチェック": reasons}))
        if e["needs_check"] and images and src:
            img = _page_image(key, bib, src, x["逐語"], images)
            e["image"] = Path(img).as_posix() if img else None
        return e

    def add_image(e):
        """要ヒューマンチェックの根拠に、頁の画像を足す。表示すると決まった引用だけに行う（画像を作るのは重い）。"""
        if not (images and e.get("needs_check")):
            return
        ef, _, hd, _ = exc[e["id"]]
        src = cache.get(Path(hd["抽出"])) if hd.get("抽出") else None
        if src and not cfg.is_absence(ef):  # 不在の抜き書きは、指す頁が無い
            img = _page_image(e["id"].split("#")[0], bib, src, ef.get("逐語", ""), images)
            e["image"] = Path(img).as_posix() if img else None

    for b in sorted(blocks, key=lambda b: pos.get(b["id"], 10 ** 9)):
        cid, f = b["id"], b["fields"]
        if cid not in pos or (cids and cid not in cids):
            continue
        kind = f.get("種類", "")
        refs = [r.strip() for r in f.get("抜き書き", "").split(",") if r.strip()] if kind != "指示" else []
        sent = sentence_at(text, pos[cid])
        # 主張は抜き書きが無くても計る（check と approve の根拠の指紋と同じにする。C84）。指示と種類が不正な引用は、判断の対象でないので空
        ev_fp = evidence_hash(refs, excerpt_fields, f.get("人の読み", "")) if kind == "主張" else ""
        mappr = None
        if kind == "主張":
            fp_now = fingerprint(sent)
            state, extra = approval_state(f, b.get("records", {}), fp_now, ev_fp)
            mappr = model_approval_of(f, b.get("records", {}), fp_now, ev_fp, excerpt_fields)
            uncounted = uncounted_approval(state, extra, f, excerpt_fields)  # check と同じに数える（§3.2、C34）
            if uncounted:
                state, extra = "未承認", f"承認を数えない（{uncounted}）"
        elif kind == "指示":
            state, extra = "指示", f.get("文献", "")
        else:
            state, extra = "未承認", f"種類が不正（{kind}）" if kind else "種類が空"
        evidence = [ev_of(r) for r in refs]
        if not cids and not include_done and not needs_review({"kind": kind, "state": state, "evidence": evidence}):
            continue
        for e in evidence:
            add_image(e)
        ln_a = text.rfind("\n", 0, pos[cid]) + 1
        ln_z = text.find("\n", pos[cid])
        para = re.sub(r"\s{2,}", " ", text[ln_a:ln_z if ln_z >= 0 else len(text)]).strip()
        item = {"id": cid, "kind": kind, "state": state, "state_detail": extra,
                "fingerprint": fingerprint(sent), "evidence_fp": ev_fp, "paragraph": para,
                "line": text.count("\n", 0, pos[cid]) + 1, "section": heading_at(text, pos[cid]), "sentence": sent,
                "fields": {n: f[n] for n in ("理由", "解釈", "人の読み", "人の読みの記入", "原文との差", "引用でない句", "記入", "承認", "承認の理由",
                                             "差し戻しの理由", "指摘") if f.get(n)},
                "errors": issues_of(checked["errors"], cid, b["line"]),
                "notes": issues_of(checked["notes"], cid, b["line"]),
                "evidence": evidence, "model_approval": mappr, "commands": {},
                # 承認済の承認者と種類（C42）。種類と系統は一覧に無ければ null
                "approved_by": {"by": extra, "kind": approver_kind(extra), "family": approver_family(extra)} if state == "承認済" else None}
        if item["kind"] == "主張":
            item["commands"] = {
                "approve": f'python {tool} approve {cid} --by {who} --note "…"',
                "send_back": f'python {tool} approve {cid} --by {who} --send-back --note "…"',
                "confirm": [f"python {tool} confirm {e['id']} --by {who}" for e in item["evidence"]
                            if not e.get("missing") and not e.get("summary_checked")],
                "source": [f"python {tool} confirm {e['id']} --source --by {who} --page \"…\"" for e in evidence
                           if unconfirmed_source(e)]}
        items.append(item)
    cands = []
    if not cids:
        cov = {c["item"]: c for c in coverage_items(text, bib, mark_keys(blocks))}
        for iid, c in load_candidates()["items"].items():
            if c.get("status") != "pending":
                continue
            cur = cov.get(iid)
            line = cur["line"] if cur else c.get("line", 0)
            ln_a = text.rfind("\n", 0, cur["off"]) + 1 if cur else 0
            ln_z = text.find("\n", cur["off"]) if cur else 0
            para = re.sub(r"\s{2,}", " ", text[ln_a:ln_z if ln_z >= 0 else len(text)]).strip() if cur else ""
            ev, n = [], 0
            for x in c.get("excerpts", []):
                if x.get("use"):
                    ev.append(ev_of(x["use"]))
                else:
                    n += 1
                    ev.append(new_ev(c["key"], x, n))
            cands.append({"id": iid, "candidate": True, "kind": c["kind"], "key": c.get("key"),
                          "entry": bib.get(c.get("key"), {}).get("entry", ""), "cfp": candidate_fp(c),
                          "state": "候補" if cur and not cur["marked"] else "原稿が変わった",
                          "line": line, "section": cur["section"] if cur else c.get("section", ""),
                          "sentence": unmark(cur["sentence"]) if cur else c.get("sentence", ""), "paren": c.get("paren", ""),
                          "paragraph": para, "evidence": ev,
                          "fields": {k: c[k] for k in ("理由", "解釈", "原文との差", "引用でない句", "記入") if c.get(k)}})
    # どの引用も根拠にしていない抜き書きで、要約をまだ確かめていないもの。引用のカードに出ないので、別の一覧にして確認できるようにする
    only = []
    if not cids:
        # 指示の引用に書いた抜き書きはカードに出ないので、使っていると数えない（C92）。印の無いブロックは check が ERROR で知らせる
        used = {r.strip() for b in blocks if b["fields"].get("種類") != "指示"
                for r in b["fields"].get("抜き書き", "").split(",") if r.strip()}
        for c in cands:
            used.update(e["id"] for e in c["evidence"])
        # all_orphans は、要約を確かめたものも含める（classify --eval が、引用の無い抜き書きを evidence に使うため）
        only = [e for e in (ev_of(r) for r in sorted(exc) if r not in used)
                if all_orphans or not e.get("summary_checked") or unconfirmed_source(e)]
    res = {"format": REVIEW_FORMAT, "manuscript": target.as_posix(), "date": datetime.date.today().isoformat(),
           "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "citations": items, "candidates": cands,
           "excerpts_only": only}
    attach_checks(res)  # 分類器の判定（台帳にあれば）。確認の材料に添えるだけで、承認の状態は変えない
    return res


INSTRUCTIONS = ("各件の逐語が、原本（頁の画像、無ければ原本の PDF か紙）に、そのとおりあるかを確かめる。"
                "字の違い（OCR の誤読、抜けた字、違う字）があれば結果を「違う」とし、メモに原本の字を書く。"
                "逐語が見つからないときも「違う」とし、メモにそう書く。頁と節が分かれば書く。"
                "根拠の種類（evidence_kind）が文でないもの（表・グラフ・図）は、原本のその表や図を見て確かめ、見た表や図の番号をメモに書く。"
                "別の所在（alternate_location）があれば、その版の頁や節でも探す。"
                "理由に「照合で見つからない」がある件の頁の画像（page_image）は、逐語の断片の当たりが多い頁で、違う頁のこともある。"
                "探した語（searched_terms）がある件は、原本がその話題に触れていないという不在の抜き書きである。"
                "原本の全体でその語と話題を探し、触れていなければ「一致」（当たり hits の箇所が別の意味なら、メモにそう書く）、"
                "触れていれば「違う」とし、メモに箇所を書く。"
                "答えは answer_example の形の判断ファイルに書き、by には承認者の一覧に model として載っている自分の名前を書く。"
                "モデルが書けるのは、抜き書きの書き手（written_by）と名前も系統（提供元）も違うときだけである。")


def source_check_items(images=None):
    """要ヒューマンチェックで有効な確認が無い抜き書きを、引用に使われているかに依らず並べる（§5.5 の 6）。"""
    bib = parse_bib()
    cache = {}
    items = []
    for path, (hd, bd) in derive_excerpts(bib, cache).items():
        head, blocks = parse_blocks(path)
        for b in blocks:
            f = source_check_fields(b["fields"], b.get("records", {}), bd.get(b["id"], {}))
            if not unconfirmed_source(f):
                continue
            eid = f"{head['title']}#{b['id']}"
            img = None
            src = cache.get(Path(hd["抽出"])) if hd.get("抽出") else None
            if images and src and not cfg.is_absence(b["fields"]):
                p = _page_image(head["title"], bib, src, b["fields"].get("逐語", ""), images)
                img = Path(p).as_posix() if p else None
            items.append({"id": eid, "reasons": f["needs_check"], "verbatim": b["fields"].get("逐語", ""),
                          "location": bd.get(b["id"], {}).get("所在", ""), "fingerprint": f["verbatim_fp"],
                          "grade": hd.get("格", ""), "evidence_kind": cfg.evidence_kind(b["fields"]),
                          "alternate_location": b["fields"].get("別の所在", ""),
                          **absence_fields(b["fields"], bd.get(b["id"], {})), "page_image": img, "record": f["check_record"],
                          "problem": f["check_problem"], "written_by": b["fields"].get("記入", "")})
    return items


def source_check_data(images=None):
    """依頼の JSON（cite-bridge-source-checks/1、§5.5 の 6）。外の AI がこれを受け取り、判断ファイルで答える。"""
    head, _ = parse_blocks(cfg.CIT)
    target = Path(head["fields"].get("対象", "")).as_posix()
    generated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {"format": "cite-bridge-source-checks/1", "manuscript": target, "generated": generated,
            "instructions": INSTRUCTIONS,
            "answer_example": {"format": "cite-bridge-decisions/1", "manuscript": target, "generated": generated,
                               "by": "<名前>", "saved": "<ISO 時刻>", "decisions": [], "candidates": [], "confirms": [],
                               "source_checks": [{"id": "<id>", "fingerprint": "<fingerprint>", "result": "一致",
                                                  "page": "", "note": ""}]},
            "items": source_check_items(images)}


def no_location(e):
    """所在が無いときに md に出す語。不在の抜き書きは、もともと所在を持たない。"""
    return "（不在の抜き書き。所在は無い）" if e.get("searched_terms") else "（導けない）"


def quoted_md(e):
    """md に出す、根拠の中身の段。逐語。不在の抜き書きでは、探した語と当たり（原本が触れていないことを確かめる材料）。"""
    if e.get("searched_terms"):
        return ["探した語（不在の抜き書き。原本がこの話題に触れていないことを確かめる）:", "", f"> {e['searched_terms']}", "",
                f"- 当たり: {e['hits'] or 'なし'}", ""]
    return ["逐語:", "", f"> {e['verbatim']}", ""]


def source_checks_md(data):
    """要ヒューマンチェックの原本での確認の一覧（人が読む形）。"""
    tool = Path(sys.argv[0]).as_posix()
    out = [f"# 要ヒューマンチェックの原本での確認（{data['generated']}、{data['manuscript']}）", "", data["instructions"], ""]
    if not data["items"]:
        out.append("原本での確認が残っている抜き書きは無い。")
    for it in data["items"]:
        out += [f"## {it['id']}", "", f"- 理由: {it['reasons']}", f"- 所在: {it['location'] or no_location(it)}",
                f"- 格: {it['grade']}"]
        if nontext(it):
            out.append(f"- 根拠の種類: {it['evidence_kind']}")
        if it["alternate_location"]:
            out.append(f"- 別の所在: {it['alternate_location']}")
        out += [f"- 問題: {it['problem']}", f"- 記入: {it['written_by']}", ""] + quoted_md(it)
        if it["page_image"]:
            note = f"（{guessed_page_note(it['page_image'])}）" if UNMATCHED in it["reasons"] else ""
            out += [f"頁の画像{note}: {it['page_image']}", ""]
        out += [f"確かめた後: `python {tool} confirm {it['id']} --source --by <名前> --page \"…\"`", ""]
    return "\n".join(out) + "\n"


def classifier_line(c):
    """分類器の判定一件を、確認の画面と md に出す一行にする。"""
    rec = f"（記録: {'・'.join(c['record'])}）" if c["record"] else ""
    sc = f"・確からしさ {c['score']:.2f}" if isinstance(c.get("score"), float) else ""
    return f"{c['label']}{rec}　{c['status']}{sc}" + ("" if c["fresh"] else "（本文か材料が変わった。判定し直す）")


MATCH_WORDS = {"合う": "今と合う", "変わった": "今と違う", "記録が無い": "記録が無い（根拠の指紋を残す前の承認）"}
TEXT_MATCH_WORDS = {**MATCH_WORDS, "記録が無い": "記録が無い（承認時の指紋が無い）"}


def model_approval_lines(m):
    """model の承認の記録（review の JSON の model_approval）を、md と HTML で同じ並びの (名前, 値) にする（C33）。"""
    rows = [("承認", f"{m['by']} {m['date']}".strip()), ("数えない理由", m["why"])]
    if m["note"]:
        rows.append(("承認の理由", m["note"]))
    return rows + [("承認したときの本文", TEXT_MATCH_WORDS[m["text"]]), ("承認したときの根拠", MATCH_WORDS[m["evidence"]])]


def review_md(data):
    out = [f"# 引用の確認（{data['date']}、{data['manuscript']}）", "",
           "各件で、本文と根拠の逐語を読み、承認か差し戻しを決める。AI が書いた要約と解釈は、逐語を読んだ後に見る。",
           "前後の文は抽出テキストのままで、誤読を補っていない。", ""]
    for it in data["citations"]:
        st = it["state"] + (f"（{it['state_detail']}）" if it["state_detail"] and it["state"] not in ("承認済", "指示") else "")
        if it.get("approved_by") and cfg.COUNT_MODEL:  # model の承認も数えるときは、誰の承認かを見出しに出す（C42）
            label = approver_label(it["approved_by"]["by"])  # 一覧が無ければ種類は出さない（C44）
            st += f"（{it['approved_by']['by']}" + (f"・{label}" if label else "") + "）"
        out += [f"## {it['id']}　{st}", "", f"節: {it['section']}（原稿 {it['line']} 行）", "", "本文:", "",
                f"> {it['sentence']}", ""]
        out += [f"- 整合の崩れ: {e['text']}" for e in it["errors"]] + ([""] if it["errors"] else [])
        if it["fields"].get("差し戻しの理由"):
            out += [f"差し戻しの理由: {it['fields']['差し戻しの理由']}", ""]
        m = it.get("model_approval")
        if m:
            out += ["### model の承認（承認済には数えない。人の承認の材料）", ""]
            out += [f"- {n}: {v}" for n, v in model_approval_lines(m)] + [""]
            if m["approved_text"]:
                out += ["承認したときの本文:", "", f"> {m['approved_text']}", ""]
        for i, e in enumerate(it["evidence"], 1):
            if e.get("missing"):
                out += [f"### 根拠 {i}: {e['id']}（抜き書きが無い）", ""]
                continue
            out += [f"### 根拠 {i}: {e['id']}", "", f"- 所在: {e['location'] or no_location(e)}", f"- 照合: {e['match']}",
                    f"- 格: {e['grade']}"]
            if nontext(e):
                out.append(f"- 根拠の種類: {e['evidence_kind']}（文でない根拠。逐語の字ではなく、原本の{e['evidence_kind']}を見て確かめる）")
            if e.get("alternate_location"):
                out.append(f"- 別の所在: {e['alternate_location']}")
            if e["secondary"]:
                out.append(f"- 孫引き: {e['secondary']}")
            if e["source_check"]:
                out.append(f"- 原本での確認: {e['source_check']}")
            if e["needs_check"]:
                out.append(f"- 要ヒューマンチェック: {e['needs_check']}（確認済: {e['check_record'] if e['check_ok'] else 'なし'}"
                           f" / 未: {e['check_problem'] or 'なし'}）")
            out += [""] + quoted_md(e)
            if e["needs_check"] and not e.get("searched_terms"):
                guess = f"（{guessed_page_note(e['image'])}）" if e["image"] and e["match"] == "不一致" else ""
                out += ["要ヒューマンチェック。前後の文は頁の画像で読む" + (f"{guess}: {e['image']}" if e["image"] else
                        "（--images で頁の画像を出せる。PDF が無ければ原本を見る）"), ""]
            out += [f"- {n}（抽出テキストのまま）: {e[k]}" for n, k in (("前", "before"), ("含む文", "sentence"), ("後", "after"))
                    if e[k]] + [""]
            who = "確認済: " + e["summary_checked"] if e["summary_checked"] else "AI の候補、記入: " + e["written_by"]
            out += [f"要約と言っていないこと（{who}）:", "", f"- 強さ: {e['strength']}", f"- 要約: {e['summary']}",
                    f"- 言っていないこと: {e['not_said']}"]
            # 訳は書き手（引用者）のもので、照合していない。要約と同じく、逐語と照らして人が確かめる
            out += ([f"- 訳（引用者。照合しない）: {e['translation']}"] if e.get("translation") else []) + [""]
        out += [f"### 引用の欄（記入: {it['fields'].get('記入', '')}）", ""]
        shown = ("承認", "承認の理由") if m else ()  # model の承認は上の節に出した
        out += [f"- {n}: {it['fields'][n]}" for n in ("理由", "解釈", "人の読み", "人の読みの記入", "原文との差", "引用でない句", "承認", "承認の理由", "指摘")
                if it["fields"].get(n) and n not in shown] + [""]
        if it.get("classifier"):
            out += ["分類器の判定（印を立てるだけで、判断は人）:", ""]
            out += [f"- {c['item']} {c['type']}: {classifier_line(c)}" for c in it["classifier"]] + [""]
        if it["commands"]:
            c = it["commands"]
            out += ["判断:", "", f"- 承認: `{c['approve']}`", f"- 差し戻し: `{c['send_back']}`"]
            out += [f"- 要約を確かめた: `{x}`" for x in c["confirm"]]
            out += [f"- 原本で確かめた: `{x}`" for x in c["source"]] + [""]
    if not data["citations"]:
        out.append("確認待ちの引用は無い。")
    if data.get("candidates"):
        out += ["", f"候補 {len(data['candidates'])} 件（受け入れと却下は review --html で行う）:", ""]
        out += [f"- {c['id']} {c['kind']} {c.get('key') or ''} {c['paren']}（{c['line']} 行）" for c in data["candidates"]]
    return "\n".join(out) + "\n"


def review_page(data, links=None):
    """承認の HTML（単体で開ける一枚）。表示と判断の入力だけで、書き込まない。判断はファイルに書き出し、apply で書き込む。

    links は source_linker() の関数。渡されれば、根拠に原本へのリンクと書誌の一件の文を添える。

    件数が増える前提で、一件を詰めて描く。逐語を AI の候補より先に置く順は md の review と同じである。
    """
    import base64
    import json
    from html import escape as E

    images = {}  # 同じ頁の画像は一度だけ埋め込み、カードからは名前で指す

    def img_ref(path):
        name = Path(path).name
        if name not in images:
            try:
                images[name] = "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode("ascii")
            except OSError:
                return None
        return name

    def short(t, n=40):  # 長い記入は切り、全文はマウスを載せると出す
        return t if len(t) <= n else t[:n] + "…"

    uses = {}  # 抜き書きごとに、根拠にしている引用
    for it in data["citations"]:
        for e in it["evidence"]:
            uses.setdefault(e["id"], []).append(it["id"])

    def ev_html(i, e, owner, label="根拠"):
        eid = E(e["id"])
        if e.get("missing"):
            return f'<div class="ev"><p class="evh">{label} {i} {eid}（抜き書きが無い）</p></div>'
        h = []
        others = [c for c in uses.get(e["id"], []) if c != owner]
        h.append(f'<div class="ev"><p class="evh">{label} {i} <b>{eid}</b> <span class="mut">'
                 f'{E(e["location"] or ("所在は無い" if e.get("searched_terms") else "所在を導けない"))}・{E(e["match"])}・{E(e["grade"])}'
                 + (f'・他に {E("・".join(others))} の根拠' if others else "") + "</span></p>")
        entry, found = links(e) if links else ("", [])
        if entry or found:
            h.append('<p class="sm">'
                     + "　".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a>' for t, u in found)
                     + (f'<details class="inline"><summary>書誌</summary><span class="para">{E(entry)}</span></details>' if entry else "")
                     + "</p>")
        if nontext(e):
            h.append(f'<p class="hc sm">根拠の種類：{E(e["evidence_kind"])}（文でない根拠。原本の{E(e["evidence_kind"])}を見て確かめる）</p>')
        if e.get("alternate_location"):
            h.append(f'<p class="mut sm">別の所在：{E(e["alternate_location"])}</p>')
        if e["secondary"]:
            h.append(f'<p class="mut sm">孫引き：{E(e["secondary"])}</p>')
        if e["source_check"]:
            h.append(f'<p class="mut sm">原本での確認：{E(e["source_check"])}</p>')
        if e["needs_check"]:
            h.append(f'<p class="hc sm">要ヒューマンチェック：{E(e["needs_check"])}・'
                     + (f'確認済：{E(e["check_record"])}' if e["check_ok"] else f'未：{E(e["check_problem"])}') + "</p>")
        absent = bool(e.get("searched_terms"))  # 不在の抜き書き。逐語の代わりに、探した語と当たりを出す
        if absent:
            h.append(f'<p class="mut sm">不在の抜き書き（原本がこの話題に触れていないことを確かめる）。探した語：</p>'
                     f'<blockquote>{E(e["searched_terms"])}</blockquote>'
                     f'<p class="{"hc" if e["hits"] else "mut"} sm">当たり：{E(e["hits"] or "なし")}</p><div class="tools">')
        else:
            h.append(f'<blockquote>{E(e["verbatim"])}</blockquote><div class="tools">')
        ref = img_ref(e["image"]) if e.get("image") else None
        if e["needs_check"] and not absent:
            guess = f"。{guessed_page_note(e['image'])}" if ref and e["match"] == "不一致" else ""
            h.append(f'<details><summary>頁の画像（要ヒューマンチェック{E(guess)}）</summary><img data-img="{E(ref)}" alt="{eid} の頁"></details>'
                     if ref else '<span class="mut sm">要ヒューマンチェック。前後は原本で読む</span>')
        ctx = [(n, e[k]) for n, k in (("前", "before"), ("含む文", "sentence"), ("後", "after")) if e[k]]
        if ctx:
            h.append('<details><summary>前後の文（抽出のまま）</summary><dl>'
                     + "".join(f"<dt>{n}</dt><dd>{E(v)}</dd>" for n, v in ctx) + "</dl></details>")
        h.append("</div>")
        if unconfirmed_source(e) and not e.get("new"):  # 原本での確認の入力。候補の新しい抜き書きには出さない（まだ抜き書きの ID が無い）
            name = f"sc-{E(owner)}-{eid}"
            h.append(f'<div class="scheck" data-scheck="{eid}"><span class="k">原本で確かめる</span>'
                     f'<label><input type="radio" name="{name}" value="" checked>未</label>'
                     f'<label><input type="radio" name="{name}" value="一致">{"触れていない" if absent else "原本どおり"}</label>'
                     f'<label><input type="radio" name="{name}" value="違う">{"触れている" if absent else "原本と違う"}</label>'
                     f'<input type="text" data-scheck-page="{eid}" placeholder="頁と節（例 p.49 §4・3）">'
                     f'<input type="text" data-scheck-note="{eid}" placeholder="'
                     + ("メモ（触れているなら箇所を書く）" if absent else "メモ（違うでは原本の字を書く）") + '"></div>')
        done = bool(e["summary_checked"])
        if e.get("new"):  # 候補の新しい抜き書き。受け入れると要約の確認も記録されるので、確認の印は置かない
            who = '<span class="mut sm">AI の候補（受け入れると要約の確認も記録する）</span>'
        elif done:
            who = f'<span class="mut sm">確認済（{E(e["summary_checked"])}）</span>'
        else:
            who = (f'<span class="mut sm" title="{E(e["written_by"])}">AI の候補（{E(short(e["written_by"]))}）</span>'
                   f'<label class="cf"><input type="checkbox" data-confirm="{eid}"> 原文と照らして確かめた</label>')
        h.append(f'<div class="ai{" done" if done else ""}"><p class="aih"><span class="tag">{E(e["strength"])}</span>{who}'
                 f'</p><p><span class="k">要約</span>{E(e["summary"])}</p>'
                 f'<p><span class="k">言っていない</span>{E(e["not_said"])}</p>'
                 + (f'<p><span class="k">訳（引用者）</span>{E(e["translation"])}</p>' if e.get("translation") else "")
                 + '</div></div>')
        return "".join(h)

    def cand_card(it):
        iid = E(it["id"])
        f = it["fields"]
        sent = E(it["sentence"])
        if it["paren"]:
            sent = sent.replace(E(it["paren"]), f'<mark>{E(it["paren"])}</mark>', 1)
        stale = it["state"] != "候補"
        h = [f'<article class="card cand s-{"miss" if stale else "info"}" id="{iid}" data-id="{iid}" data-cand="1" data-done="0" tabindex="-1">',
             f'<header><b>候補 {iid}</b><span class="st s-{"miss" if stale else "info"}">{E(it["state"])}・{E(it["kind"])}</span>'
             + (f'<span class="tag">{E(f["原文との差"])}</span>' if f.get("原文との差") else "")
             + f'<span class="mut">{E(it["section"])}・{it["line"]} 行</span>'
             f'<button class="fold" type="button" title="畳む・開く">▾</button></header><div class="body">']
        if stale:
            h.append('<p class="err">候補を作った後に原稿の文が変わったか、印が置かれた。受け入れても書かれない（propose をやり直す）</p>')
        h.append(f'<div class="sent">{sent}' + (f'<details class="inline"><summary>段落</summary><span class="para">{E(it["paragraph"])}</span></details>'
                                               if it["paragraph"] else "") + "</div>")
        if it.get("key"):
            h.append(f'<p class="mut sm">文献 <b>{E(it["key"])}</b>：{E(it["entry"])}</p>')
        for i, e in enumerate(it["evidence"], 1):
            h.append(ev_html(i, e, it["id"]))
        rows = [(n, f[n]) for n in ("理由", "解釈", "引用でない句") if f.get(n)]
        h.append('<dl class="cf-rows">' + "".join(f"<dt>{n}</dt><dd>{E(v)}</dd>" for n, v in rows) + "</dl>"
                 + f'<p class="mut sm" title="{E(f.get("記入", ""))}">記入：{E(short(f.get("記入", ""), 60))}</p></div>')
        what = {"主張": "受け入れると、抜き書きと引用を書き、原稿に印を置き、承認と要約の確認を記録する",
                "指示": "受け入れると、指示の引用を書き、原稿に印を置く",
                "引用でない": "受け入れると、この括弧を引用でないと記録し、網羅の数から外す"}.get(it["kind"], "")
        h.append(f'<div class="decide" data-choice=""><span class="opts">'
                 f'<label><input type="radio" name="d-{iid}" value="" checked>保留</label>'
                 f'<label><input type="radio" name="d-{iid}" value="accept">受け入れる</label>'
                 f'<label><input type="radio" name="d-{iid}" value="reject">却下</label></span>'
                 f'<textarea data-note="{iid}" rows="1" placeholder="理由（却下では必須。受け入れでは承認の理由になる）"></textarea></div>'
                 f'<p class="mut sm what">{E(what)}</p></article>')
        return "".join(h)

    def invalid_card(it):
        """種類が語彙の外の引用。エラーと根拠だけを出し、判断と指摘の入力は置かない（C84）。

        review.js は article.card を判断のカードとして扱うので、section にする。根拠の要約の確認と原本での確認は、画面の全体から集まる。
        """
        cid = E(it["id"])
        h = [f'<section class="card s-miss" id="{cid}" data-done="0">',
             f'<header><b>〔{cid}〕</b><span class="st s-miss">{E(it["state"])}（{E(it["state_detail"])}）</span>'
             f'<span class="mut">{E(it["section"])}・{it["line"]} 行</span></header><div class="body">']
        h += [f'<p class="err">整合の崩れ：{E(e["text"].split(": ", 1)[-1])}</p>' for e in it["errors"]]
        h.append('<p class="mut sm">種類を直すまで、承認も差し戻しもできない。</p>'
                 f'<div class="sent">{E(it["sentence"])}<details class="inline"><summary>段落</summary>'
                 f'<span class="para">{E(it["paragraph"])}</span></details></div>')
        h += [ev_html(i, e, it["id"]) for i, e in enumerate(it["evidence"], 1)]
        h.append("</div></section>")
        return "".join(h)

    cards, meta = [], []
    invalid_excerpts = {}  # 種類が不正な引用の根拠の要約の指紋。判断の対象でないので meta に入れず、要約の確認のためにここで持つ
    for it in data["citations"]:
        if it["kind"] == "指示":
            continue
        if it["kind"] != "主張":
            cards.append((it["line"], invalid_card(it)))
            invalid_excerpts.update({e["id"]: e["summary_fp"] for e in it["evidence"] if not e.get("missing")})
            continue
        cid = E(it["id"])
        sev = "ok" if it["state"] == "承認済" else ("miss" if it["errors"] else ("warn" if it["state"] != "未承認" else "info"))
        sent = E(it["sentence"])
        para = E(it["paragraph"]).replace(sent, f"<mark>{sent}</mark>", 1)
        f = it["fields"]
        detail = f'（{E(it["state_detail"])}）' if it["state_detail"] and it["state"] != "承認済" else ""
        if it.get("approved_by") and cfg.COUNT_MODEL:  # C42
            label = approver_label(it["approved_by"]["by"])  # 一覧が無ければ種類は出さない（C44）
            detail = f'（{E(it["approved_by"]["by"])}' + (f'・{E(label)}' if label else "") + '）'
        h = [f'<article class="card s-{sev}" id="{cid}" data-id="{cid}" data-done="{int(not needs_review(it))}" tabindex="-1">',
             f'<header><b>〔{cid}〕</b><span class="st s-{sev}">{E(it["state"])}{detail}</span>'
             + (f'<span class="tag">{E(f["原文との差"])}</span>' if f.get("原文との差") else "")
             + f'<span class="mut">{E(it["section"])}・{it["line"]} 行</span>'
             f'<button class="fold" type="button" title="畳む・開く">▾</button></header><div class="body">']
        for e in it["errors"]:
            h.append(f'<p class="err">整合の崩れ：{E(e["text"].split(": ", 1)[-1])}</p>')
        if f.get("差し戻しの理由"):
            h.append(f'<p class="back">差し戻しの理由：{E(f["差し戻しの理由"])}</p>')
        h.append(f'<div class="sent">{sent}<details class="inline"><summary>段落</summary><span class="para">{para}</span></details></div>')
        m = it.get("model_approval")
        if m:  # 点線の枠は AI が出したもの。承認済には数えず、人の承認の材料として見せる（C33）
            h.append('<div class="ai mappr"><p class="sm"><b>model の承認</b>（承認済には数えない。人の承認の材料）</p>'
                     '<dl class="cf-rows">' + "".join(f"<dt>{n}</dt><dd>{E(v)}</dd>" for n, v in model_approval_lines(m)) + "</dl>"
                     + (f'<p class="sm mut">承認したときの本文：</p><blockquote>{E(m["approved_text"])}</blockquote>'
                        if m["approved_text"] else "") + "</div>")
        for i, e in enumerate(it["evidence"], 1):
            h.append(ev_html(i, e, it["id"]))
        rows = [(n, f[n]) for n in ("理由", "解釈", "人の読み", "人の読みの記入", "引用でない句", "承認の理由", "指摘")
                if f.get(n) and not (m and n == "承認の理由")]
        rows += [("分類器 " + c["type"], f'{c["item"].split(":", 1)[-1]}　{classifier_line(c)}') for c in it.get("classifier", [])]
        h.append('<dl class="cf-rows">' + "".join(f"<dt>{n}</dt><dd>{E(v)}</dd>" for n, v in rows) + "</dl>"
                 + f'<p class="mut sm" title="{E(f.get("記入", ""))}">記入：{E(short(f.get("記入", ""), 60))}</p></div>')
        h.append(f'<div class="decide" data-choice=""><span class="opts">'
                 f'<label><input type="radio" name="d-{cid}" value="" checked>保留</label>'
                 f'<label><input type="radio" name="d-{cid}" value="approve">承認</label>'
                 f'<label><input type="radio" name="d-{cid}" value="send_back">差し戻し</label></span>'
                 f'<textarea data-note="{cid}" rows="1" placeholder="理由（差し戻しでは必須）"></textarea></div>'
                 f'<div class="remark"><textarea data-remark="{cid}" rows="1" '
                 f'placeholder="指摘（原稿への気づき。判断とは別に、引用の「指摘」の欄へ残る）"></textarea></div></article>')
        cards.append((it["line"], "".join(h)))
        meta.append({"id": it["id"], "fingerprint": it["fingerprint"], "evidence": it["evidence_fp"],
                     "excerpts": {e["id"]: e["summary_fp"] for e in it["evidence"] if not e.get("missing")}})
    for it in data.get("candidates", []):  # 候補も原稿の行の順に、引用のカードの間に並べる
        cards.append((it["line"], cand_card(it)))
        meta.append({"id": it["id"], "candidate": True, "cfp": it["cfp"],
                     "excerpts": {e["id"]: e["summary_fp"] for e in it["evidence"] if not e.get("missing") and not e.get("new")}})
    cards = [c for _, c in sorted(cards, key=lambda x: x[0])]
    # どの引用にも使われていない抜き書き。引用のカードには出ないので、要約の確認だけをここで行う（判断のカードではない）
    only = [e for e in data.get("excerpts_only", []) if not e.get("missing")]
    if only:
        cards.append(f'<section class="orphans"><h2>引用に使われていない抜き書き（{len(only)} 件）</h2>'
                     '<p class="note">原稿のどの引用も根拠にしていない。要約の確認か、要ヒューマンチェックの原本での確認が残るものを、ここで確かめる。'
                     '引用に使うときは、その引用の承認で改めて見る。</p>'
                     + "".join(f'<div class="orphan">{ev_html(i, e, "", "抜き書き")}</div>' for i, e in enumerate(only, 1))
                     + "</section>")
    # 要ヒューマンチェックで有効な確認が無い抜き書き（原本での確認の入力の対象）。新しい抜き書き（候補）は ID が無いので入れない
    vfp = {}
    for e in [e for it in data["citations"] + data.get("candidates", []) for e in it["evidence"]] + only:
        if unconfirmed_source(e) and not e.get("new") and not e.get("missing"):
            vfp[e["id"]] = e["verbatim_fp"]
    pending = sum(1 for it in data["citations"] if needs_review(it))
    n_cand = len(data.get("candidates", []))
    payload = json.dumps({"manuscript": data["manuscript"], "generated": data["generated"], "citations": meta,
                          "orphans": {**invalid_excerpts, **{e["id"]: e["summary_fp"] for e in only}}, "vfp": vfp, "images": images},
                         ensure_ascii=False).replace("</", "<\\/")
    by_html = ('<select id="by">' + "".join(f'<option value="{E(k)}">{E(k)}（{"人" if v == "human" else "モデル"}）</option>'
                                             for k, v in cfg.APPROVERS.items()) + "</select>") if cfg.APPROVERS else \
        '<input type="text" id="by" value="人">'
    values = {
        "BY": by_html,
        "TITLE": E(f"引用の承認：{data['manuscript']}"),
        "HEAD": E(f"{data['manuscript']}・{data['generated']} 作成・確認待ち {pending} 件"
                  + (f"・候補 {n_cand} 件" if n_cand else "")
                  + (f"・引用に使われていない抜き書き {len(only)} 件" if only else "")
                  + (f"・要ヒューマンチェック {len(vfp)} 件" if vfp else "")),
        "CARDS": "\n".join(cards) or '<p class="mut">主張の引用も候補も無い。</p>',
        "DATA": payload,
        "SCRIPT": template("review.js"),
    }
    # 一度の置換で差し込む（差し込んだ本文の中の {{…}} は、もう一度置換しない）
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), template("review.html"))


def cmd_review(args):
    """人が引用を確かめるための材料を出す。md（既定）は逐語を先に、AI の候補（要約・解釈）を後に置く。

    前後の文は抽出テキストのまま出し、補わない。近似一致・照合不能・OCR の根拠には頁の画像を添える（--images）。
    既定は確認待ちの引用だけ（needs_review。承認済でも根拠が欠けるか要約が未確認なら入る）で、--all ならすべての引用を含める。
    --json は外の表示（差分のレビュー等）へ渡す形で、各引用の state で承認済かを見分ける（並びに入っていても承認済はありうる）。
    表示の側は bridge を読むだけで、承認・差し戻し・確認の書き込みは approve と confirm を通す。
    """
    import json
    if args.source_checks:  # 要ヒューマンチェックで有効な確認が無い抜き書きの一覧（md、または外の AI への依頼の JSON）
        data = source_check_data(args.images)
        doc = json.dumps(data, ensure_ascii=False, indent=1) + "\n" if args.json else source_checks_md(data)
        if args.out:
            Path(args.out).write_text(doc, encoding="utf-8", newline="\n")
            print(f"ok review --source-checks: {args.out}（{len(data['items'])} 件）")
        else:
            print(doc, end="")
        return
    if args.html:  # 承認の HTML は承認済も含めて作る（画面で表示を切り替える）。頁の画像は一時フォルダに作って埋め込む
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            data = review_data(args.cids, args.images or tmp, include_done=True)
            doc = review_page(data, source_linker())
        out = args.out or "review.html"
        Path(out).write_text(doc, encoding="utf-8", newline="\n")
        print(f"ok review: {out}（主張の引用 {sum(1 for c in data['citations'] if c['kind'] == '主張')} 件）")
        return
    data = review_data(args.cids, args.images, include_done=args.all)
    doc = json.dumps(data, ensure_ascii=False, indent=1) + "\n" if args.json else review_md(data)
    if args.out:
        Path(args.out).write_text(doc, encoding="utf-8", newline="\n")
        print(f"ok review: {args.out}（{len(data['citations'])} 件）")
    else:
        print(doc, end="")
