# 開発の案内

English: [development.en.md](development.en.md)（正本はこの日本語の版で、英語の版は訳である）

道具に手を入れる人のための文書である。使い方と作法は [SKILL.md](../SKILL.md)、データの形は [SPEC.md](../SPEC.md) にある。

## 実装の構成

入口は `bridge.py`（引数を受けて `cite_bridge/cli.py` へ渡すだけ）。実装は `cite_bridge/` に責務ごとに分けてある。

| モジュール | 内容 |
|---|---|
| config | 設定（bridge.toml）の読み込みと、設定で決まる状態（他のモジュールは `cfg.X` で読む）、欄名・値の定数 |
| source | 原典の正規化、照合、見出しと節の検出、前後の文 |
| bib | 書誌のアダプタ（keyline・BibTeX・CSL-JSON）と文献の格 |
| blocks | 抜き書きと引用の md の読み書き |
| derive | 導く欄（所在・照合・前後の文）を作る |
| manuscript | 原稿の印・文・指紋、網羅、承認の状態の計算 |
| check | 整合の検査（check）、網羅の一覧（coverage）、引いた箇所の広がり（spread）、格の一覧（grade） |
| approve / apply | 承認・差し戻し・要約の確認・指摘の書き込みと、判断ファイルの適用 |
| propose | 印の無い出典の候補づくり |
| judge / classifier | 分類器による検査の核（型の登録、材料、台帳、記録との突き合わせ、要求と送信）と、提供元のアダプタ。judge は review を import しない |
| classify / evaluate | 分類器のコマンド（classify と --list）と、文面の測定（classify --eval） |
| review（templates/） | 確認の材料（md・JSON）と承認の HTML。HTML と JavaScript は templates/ に置く |
| fetch | PDF の抽出と Web 資料の写し |
| checkpoint | マニフェスト、道具の版、pre-commit、印の除去 |
| publish | 公開物の書き出し（公開用の JSON、ID、元のファイルの指紋。SPEC §12） |

## 試験

- 道具のフォルダで `python -m pytest -q tests`（pytest が無ければ `python -m unittest discover -s tests`）。
  利用者のデータに依らず、一時フォルダに小さな一式を作って動かす。
- 承認の HTML の JavaScript の試験には node を使う（無ければその試験だけ飛ばす）。
  PDF を作る試験は `pymupdf` が無ければ飛ばす。確かめた `pymupdf` の版は 1.28.2 と 2.0。
- 文書の試験もある。SPEC の欄と形式が実装と合うこと（`tests/test_spec.py`）、始め方の案内が書いてあるとおりに通ること（`tests/test_getting_started.py`）、
  英語の版がコマンド・オプション・コード・リンクで日本語の版と合うこと（`tests/test_translations.py`）。
- 別の実装のための適合試験のファイルが [spec/](../spec/README.md) にある。SPEC.md の §4 か §12.2 の例を直したとき、公開物か review の JSON の形を変えたときは、`python spec/make_examples.py` で作り直す
  （直すまで `tests/test_vectors.py` が落ちる）。

## 文書を直すとき

- 日本語の版が正本である。直したら、同じ場所の英語の版（`*.en.md`）も同じに直す。`tests/test_translations.py` は訳の文の正しさは見ない。
- データの形（SPEC.md §11.1 の範囲）を変えるときは、SPEC.md §11.2 の手順に従い、`cite_bridge/config.py` の `TOOL_VERSION` を上げる。

## 仕組みの覚え書き

使う人の作法ではないが、コードを読む前に知っておくと早いこと。正はコードである。

- 照合は、key に結ばれた抽出テキスト（書誌が指す PDF と同名の `<text_dir>/<名>.txt`、無ければ `<web_dir>/<key>.txt`）の中だけで行う。一致しないときは、他の文献での一致を手がかりとして示す。
- 照合の段階は、一致（空白の違いだけ。和字に接する空白は組版によるものとして無視する）、正規化で一致（NFKC、引用符とダッシュ、小書きの仮名、行末ハイフン。句読点まで違うときはそう示す）、
  近似一致（字の重なり 50% 以上。候補の所在を示す）、照合不能（抽出が無いか化けている）、不一致。
- 頁は抽出テキストの改ページ（`\f`）から数える。書誌に頁範囲があり PDF の頁数と合うときは印刷の頁も示す。
- 抽出テキストは pymupdf で作る（pdftotext は和文の PDF の多くで化けた）。
- 見出しは、番号が順に進むものだけを見出しとし、目次の行は除く（推定である）。
- 写しと OCR の頭書き（`<!-- … -->`）は前後の文から外す。Web の写しでは空行も文の区切りとする。
- snapshot は h1 から h6 に加えて、折りたたみの見出し（details の summary、Google のヘルプの a.zippy）を小見出しとして拾う。
  画像の代替テキスト（alt）は `[図: …]` の行として残す（画面の部品の名前など、図にしか無い内容を逐語と照合の範囲に入れるため）。
  同じ段落に文字がある画像（文の途中の矢印のアイコン、項目の頭のロゴ）は図ではないので出さない（文が切れ、逐語の照合が崩れるため）。
  `--rebuild` で写しを作り直すと、取得日とハッシュは元のまま、作り直した日を足す。本文の頭書きには URL、取得日、生の HTML の sha256 を置く。
- 網羅の印は三段で出典に結ぶ。まず、書誌と引用の key があるとき、同じ文の出典のうち key の候補に印の引用の key があるものに結ぶ（根拠が二つの文献にまたがれば、一つの印が二つの出典を受け持つ）。
  次に、残った出典のうち、括弧の直後の印がまだ使われていないものに付ける（分けた出典が複数なら前のものから一つだけ）。最後に、使われていない印を、残りの印の無い出典へ前から配る。
- 作業票の括弧が受け持つ句は、同じ文の前後の出典の括弧の間である。key の候補は、括弧と直前の語の名前と年から推す。

## 設計と項目

- 設計は [docs/design-0.3.0.md](design-0.3.0.md)（0.3.0 で足した仕組みの設計。日本語だけ）と、[docs/design-publication.md](design-publication.md)（公開物の設計の経緯。今の形の正本は SPEC.md §12。日本語だけ）。
- 開いている項目と、閉じた項目の記録は [docs/roadmap.md](roadmap.md)（日本語だけ）。
