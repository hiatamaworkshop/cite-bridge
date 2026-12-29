# -*- coding: utf-8 -*-
"""原本の PDF の抽出（extract）と Web 資料の写し（snapshot）。"""
from pathlib import Path
import datetime
import hashlib
import re
import sys
from . import config as cfg
from .bib import garbled, parse_bib
from .blocks import parse_blocks
from .source import Source, body_sha256, normalize
from .util import _sha256, find_file


def _pdf_body(doc):
    """PDF の本文。頁の区切りは改ページ文字。

    頁の文字の中に改ページ文字を返す PDF があるので（Mac の Quartz で作ったもの）、改行に替えてからつなぐ。
    そのままだと、それより後の所在の頁番号がずれる（C65）。
    """
    return "\f".join(pg.get_text().replace("\f", "\n") for pg in doc)


def cmd_extract(args):
    """書誌が原本の PDF を指す文献について、抽出テキストを作る（頭書きつき）。既にあれば --force のときだけ作り直す。
    --header-only は、頭書きの無い抽出テキストに頭書きを足す（本文は変えない）。--verify は PDF から作り直したものと比べる（書かない）。"""
    import pymupdf
    if args.verify:
        if args.force or args.header_only:
            sys.exit("--verify は --force・--header-only と一緒に使えない")
        return _verify(args.keys)
    if args.header_only and args.force:
        sys.exit("--header-only と --force は一緒に使えない")
    bib = parse_bib()
    keys = args.keys or sorted(bib)
    cfg.TXT_DIR.mkdir(parents=True, exist_ok=True)
    for k in keys:
        if k not in bib:
            print(f"skip {k}: 書誌に無い")
            continue
        for pdf in bib[k]["pdfs"]:
            src, out = find_file(cfg.PDF_DIR, pdf), find_file(cfg.TXT_DIR, Path(pdf).stem + ".txt")
            if args.header_only:
                _add_header(k, pdf, src, out)
                continue
            if not src.exists():
                print(f"skip {k}: {src} が無い")
                continue
            if out.exists() and not args.force:
                continue
            if out.exists() and Source(out).raw.startswith("<!-- ocr"):  # 直した字は PDF から作り直せない（C92）
                print(f"skip {k}: {out.as_posix()} は OCR か人が直したテキスト（作り直さない。作り直すならファイルを消してから）")
                continue
            with pymupdf.open(src) as d:
                body = _pdf_body(d)
                bad = garbled(body)
                if bad:
                    print(f"skip {k}: {pdf}（{bad}。OCR か頁の画像で確かめる）")
                    continue
                head = _header(pdf, src, d, body, f"pymupdf {pymupdf.__version__}", f"extracted: {datetime.date.today().isoformat()}")
                out.write_text(head + body, encoding="utf-8", newline="\n")
                print(f"ok   {k}: {out.as_posix()}（{len(d)} 頁）")


LINES_SHOWN = 3  # --verify で、抽出テキストにだけある行を文献ごとに出す数


def _verify(keys):
    """抽出テキストを、PDF から作り直したものと比べて出す（SPEC §2.4.3、C89）。何も書かない。空白の違いは見ない。

    違いは書き換えとは限らない（cite-bridge の外で作った抽出、pymupdf の版の違いでも出る）ので、判定せず、見る所だけを出す。
    """
    import pymupdf
    bib, same, differ = parse_bib(), 0, 0
    for k in keys or sorted(bib):
        if k not in bib:
            print(f"skip {k}: 書誌に無い")
            continue
        for pdf in bib[k]["pdfs"]:
            src, out = find_file(cfg.PDF_DIR, pdf), find_file(cfg.TXT_DIR, Path(pdf).stem + ".txt")
            if not src.exists() or not out.exists():
                if keys:  # 指定が無いときは、比べるもののある文献だけを出す
                    print(f"skip {k}: {out if src.exists() else src} が無い")
                continue
            old = Source(out)
            if old.raw.startswith("<!-- ocr"):
                print(f"skip {k}: {out.as_posix()} は OCR か人が直したテキスト（比べない）")
                continue
            with pymupdf.open(src) as d:
                body = _pdf_body(d)
            if _packed(old.body()) == _packed(body):
                same += 1
                print(f"ok   {k}: {out.as_posix()}")
                continue
            differ += 1
            only, extra = _lines_missing(old.body(), body), len(_lines_missing(body, old.body()))
            print(f"違い {k}: {out.as_posix()}（抽出テキストにだけある行 {len(only)}、PDF から作り直したものにだけある行 {extra}。{_made_by(old, src)}）")
            for n, line in only[:LINES_SHOWN]:
                print(f"       PDF {n}頁目: {line[:80]}")
            if len(only) > LINES_SHOWN:
                print(f"       ほか {len(only) - LINES_SHOWN} 行")
            lost = _lost_verbatims(k, old.body(), body)
            if lost:
                print(f"       作り直したものに無い逐語: {', '.join(lost)}（原本で確かめる）")
    print(f"--- 比べたもの {same + differ} 件: 同じ {same}、違い {differ}（空白の違いは見ない）")
    if differ:
        print("    違いは書き換えとは限らない。cite-bridge の外で作った抽出と、pymupdf の版の違いでも出る。")


def _lines_missing(text, other):
    """text の行のうち、other のどこにも無い行を [(頁, 行)] で返す。改行の位置の違いを数えないように、行の並びでなく字で比べる。"""
    packed = _packed(other)
    return [(n, " ".join(line.split())) for n, page in enumerate(text.split("\f"), 1) for line in page.splitlines()
            if _packed(line) not in packed]


def _packed(text):
    return re.sub(r"\s", "", text)


def _made_by(old, pdf):
    """違いの理由の手がかり。頭書きの extractor と、PDF が替わっていないか。"""
    import pymupdf
    made, now = old.head.get("extractor", "不明"), f"pymupdf {pymupdf.__version__}"
    parts = [f"抽出 {made}、今 {now}"]
    if old.head.get("sha256") and old.head["sha256"] != _sha256(pdf):
        parts.append("抽出の後に PDF が替わった")
    return "。".join(parts)


def _lost_verbatims(key, old, new):
    """今の抽出テキストにはあり、作り直したものに無い逐語の抜き書きの ID。

    逐語の照合の一番ゆるい正規化（行末のハイフン、字形、句読点と記号の違いを無視する）でそろえて探す。それで当たる逐語も check を通るため（C92）。
    """
    path = cfg.EXC_DIR / f"{key}.md"
    if not path.exists():
        return []
    def flat(text):
        return normalize(text, "alnum")[0]

    old, new, res = flat(old), flat(new), []
    for b in parse_blocks(path)[1]:
        quote = flat(b["fields"].get("逐語", ""))
        if quote and quote in old and quote not in new:
            res.append(f"{key}#{b['id']}")
    return res


def _add_header(key, pdf, src, out):
    """頭書きの無い抽出テキストに、PDF から作った頭書きを足す。本文の字は一字も変えない（バイトのまま残す）。"""
    import pymupdf
    if not out.exists():
        return
    try:
        raw = out.read_bytes().decode("utf-8")
    except UnicodeDecodeError:  # 道具の外で作ったテキストは UTF-8 でないことがある。文字コードは推測も変換もせず、飛ばす
        print(f"skip {key}: {out.as_posix()} は UTF-8 で読めない（頭書きを足さなかった）")
        return
    if raw.startswith("<!--"):
        print(f"skip {key}: {out.as_posix()} は既に頭書きがある")
        return
    if not src.exists():
        print(f"skip {key}: {src} が無い")
        return
    with pymupdf.open(src) as d:
        head = _header(pdf, src, d, raw, "不明（頭書きは後から足した）", f"annotated: {datetime.date.today().isoformat()}")
    out.write_bytes((head + raw).encode("utf-8"))
    print(f"ok   {key}: {out.as_posix()} に頭書きを足した（本文は変えていない）")


def _header(pdf, src, doc, body, extractor, stamp):
    """抽出の頭書き（SPEC §2.4.1）。頭書きの後に改行を一つ置く。"""
    lines = ["<!-- extract", f"pdf: {pdf}", f"sha256: {_sha256(src)}", f"pages: {len(doc)}"]
    ocr = _ocr_text_layer_pages(doc)
    if ocr:
        lines.append(f"ocr_pages: {_page_ranges(ocr)}")
    lines += [f"body_sha256: {body_sha256(body)}", f"extractor: {extractor}", stamp, "-->"]
    return "\n".join(lines) + "\n"


def _ocr_text_layer_pages(doc):
    """OCR の文字の層の頁の集合（設計 §4.2）。見えない文字（描画の型 3）が半分以上で、頁の8割以上を画像が覆う頁。"""
    import pymupdf
    pages = set()
    for pg in doc:
        n = hidden = 0
        for span in pg.get_texttrace():
            n += len(span["chars"])
            if span["type"] == 3:
                hidden += len(span["chars"])
        if not n or hidden * 2 < n:
            continue
        area = abs(pg.rect)
        if any(abs(pymupdf.Rect(im["bbox"]) & pg.rect) / area >= 0.8 for im in pg.get_image_info()):
            pages.add(pg.number + 1)
    return pages


def _page_ranges(pages):
    """頁の集合を「1-7,2,5-6」の形にする（昇順。連続は a-b、単独は a、区切りは「,」）。"""
    runs = []
    for p in sorted(pages):
        if runs and p == runs[-1][1] + 1:
            runs[-1][1] = p
        else:
            runs.append([p, p])
    return ",".join(str(a) if a == z else f"{a}-{z}" for a, z in runs)


class _HTMLText:
    """HTML から本文の文字と見出しを取り出す（標準ライブラリだけで動かす）。"""

    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}
    BLOCK = {"p", "div", "li", "tr", "br", "section", "article", "table", "pre", "blockquote", "dd", "dt", "figure", "figcaption"}

    def __init__(self):
        from html.parser import HTMLParser
        outer = self
        self.out, self.skip, self.head = [], 0, None
        self.text_in_block, self.figure = False, None  # 図の代替テキストは、同じ段落に文字が無い画像だけに出す

        def flush():
            if outer.figure:
                outer.out.append("\n[図: " + outer.figure + "]\n")
            outer.figure, outer.text_in_block = None, False

        class P(HTMLParser):
            def handle_starttag(self, tag, attrs):
                cls = dict(attrs).get("class") or ""
                if tag in outer.SKIP:
                    outer.skip += 1
                elif re.fullmatch(r"h[1-6]", tag):
                    flush()
                    outer.out.append("\n" + "#" * int(tag[1]) + " ")
                    outer.head = tag
                elif not outer.head and (tag == "summary" or (tag == "a" and "zippy" in cls.split())):
                    # 折りたたみの見出し（details の summary、Google のヘルプの a.zippy）。階層は分からないので小見出しとする
                    flush()
                    outer.out.append("\n#### ")
                    outer.head = tag
                elif tag == "img" and not outer.skip and not outer.head and (dict(attrs).get("alt") or "").strip():
                    # 図の代替テキスト。図にしか無い内容（画面の部品の名前等）を、逐語と照合の範囲に入れる（2026-10-16、
                    # Grid 3 の頁で undo と clear が図にだけあり、写しの全文に無いと誤って判断した）。
                    # 文の途中のアイコンやロゴ（"and then" の矢印、"Word Logo"）は図ではないので、同じ段落に文字があれば出さない
                    if not outer.text_in_block:
                        outer.figure = re.sub(r"\s+", " ", dict(attrs)["alt"]).strip()
                elif tag in outer.BLOCK:
                    flush()
                    outer.out.append("\n")

            def handle_endtag(self, tag):
                if tag in outer.SKIP:
                    outer.skip = max(0, outer.skip - 1)
                elif tag == outer.head:
                    outer.out.append("\n")
                    outer.head = None
                elif tag in outer.BLOCK:
                    flush()
                    outer.out.append("\n")

            def handle_data(self, data):
                if not outer.skip:
                    if data.strip():
                        outer.figure, outer.text_in_block = None, True  # 文字と同じ段落にある画像は図にしない
                    outer.out.append(re.sub(r"\s+", " ", data) if outer.head else data)

        self.parser = P(convert_charrefs=True)

    def text(self, html):
        self.parser.feed(html)
        if self.figure:
            self.out.append("\n[図: " + self.figure + "]\n")
        t = "".join(self.out)
        t = re.sub(r"[ \t]+\n", "\n", t)
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip() + "\n"


def cmd_snapshot(args):
    """Web 資料の写しを保存する。生の HTML は <key>.html（追跡しない想定）、本文は <key>.txt（取得日と生の HTML のハッシュつき）。"""
    import urllib.request
    bib = parse_bib()
    if args.key not in bib:
        sys.exit(f"key '{args.key}' が書誌に無い")
    out = cfg.WEB_DIR / f"{args.key}.txt"
    if args.rebuild:
        # 保存した生の HTML から本文を作り直す（取り直さない）。取得日とハッシュは元のまま、作り直した日を足す
        html = cfg.WEB_DIR / f"{args.key}.html"
        if not (html.exists() and out.exists()):
            sys.exit(f"{html.as_posix()} と {out.as_posix()} が要る")
        old = Source(out).web or {}
        raw = html.read_bytes()
        if old.get("sha256") != hashlib.sha256(raw).hexdigest():
            sys.exit("生の HTML のハッシュが写しの頭書きと合わない。取り直す")
        body = _HTMLText().text(raw.decode("utf-8", errors="replace"))
        head = (f"<!-- snapshot\nurl: {old.get('url')}\nretrieved: {old.get('retrieved')}\ntype: html\n"
                f"sha256: {old['sha256']}\nrebuilt: {datetime.date.today().isoformat()}\n-->\n")
        out.write_text(head + body, encoding="utf-8", newline="\n")
        print(f"ok {args.key}: {out.as_posix()} を生の HTML から作り直した（取得 {old.get('retrieved')}）")
        return
    if not args.url:  # 既定は書誌の行の URL
        urls = re.findall(r"https?://[^\s）)]+", bib[args.key]["entry"])
        if not urls:
            sys.exit(f"{args.key} の書誌に URL が無い。URL を引数で渡す")
        args.url = urls[0].rstrip(".")
    req = urllib.request.Request(args.url, headers={"User-Agent": "cite-bridge/0.1 (snapshot for citation checking)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        ctype = r.headers.get_content_type() or ""
        charset = r.headers.get_content_charset() or "utf-8"
    cfg.WEB_DIR.mkdir(parents=True, exist_ok=True)
    if ctype == "application/pdf" or raw[:5] == b"%PDF-":
        # URL が PDF を指すとき（書誌に URL しか無い論文）。PDF を保存し、頁を保って本文を抽出する
        import pymupdf
        (cfg.WEB_DIR / f"{args.key}.pdf").write_bytes(raw)
        d = pymupdf.open(stream=raw, filetype="pdf")
        body, kind = _pdf_body(d), "pdf"
    else:
        (cfg.WEB_DIR / f"{args.key}.html").write_bytes(raw)
        body, kind = _HTMLText().text(raw.decode(charset, errors="replace")), "html"
    today = datetime.date.today().isoformat()
    head = (f"<!-- snapshot\nurl: {args.url}\nretrieved: {today}\ntype: {kind}\n"
            f"sha256: {hashlib.sha256(raw).hexdigest()}\n-->\n")
    out = cfg.WEB_DIR / f"{args.key}.txt"
    out.write_text(head + body, encoding="utf-8", newline="\n")
    print(f"ok {args.key}: {out.as_posix()}（{len(body)} 字、取得 {today}）")
