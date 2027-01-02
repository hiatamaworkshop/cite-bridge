# ロードマップ

開いている項目は末尾の「項目」に `### C<n>. 題` の節で書く。
- 見出しの直後に、例外の状態だけ `状態: 提案 | 保留(理由) | ブロック(理由)` を字下げせずに 1 行書く。行がなければ決定 (着手してよい)。
- 決定の項目は `#### 完了条件` (チェックボックスの並び) を持つ。依頼の `DONE WHEN` はここから写す。文言を変えるのは約束の変更なので、実装中は変えず、報告で提案する。
- 決定の項目は `## 予定` に、取りかかる順で `- [ ] C<n>` と並べる。提案と保留は載せない。
- 番号は使い回さない。終わったら節を消し、版の行を `[x] C<n> …` にして、確かめた記録をその下に書く。その項目を待つ `ブロック(C<n> の後)` の行も同じ片付けで外す (状態は進捗で、約束ではない)。
- 却下したら節を消し、`[-] C<n> 題 (却下 YYYY-MM-DD、理由 1 行)` を残す。
- 規則の検査は agent-hub の `npm run docs:check -- <この文書の絶対パス>`。

## 0.3.0: 要ヒューマンチェック、抽出の頭書き、孫引き、出典ごとの網羅

設計は [design-0.3.0.md](design-0.3.0.md)。項目の順は C1 → C2 → C3、C4 → C5、C6、最後に C7。

- [x] propose の `--key` と `--checkable` (設計 §8.2。c75ec03)
- [x] Web 資料の書誌の参照日と写しの取得日を check で比べる (設計 §8.3。c358d27)
- [x] C1 抽出の頭書きと抽出の診断 (2026-10-22、設計 §4)
  - 確かめた記録（2026-10-22）:
    - 試験: `python -m pytest -q tests` が 84 件すべて通る（既存の 72 件と、tests/test_extraction.py の 12 件。§4.6 の 1〜7 を含む）。
    - 実データ（利用者の原稿のリポジトリ、読むだけ）: check は ERROR 7 件がすべて「導く欄（文献）が古い」（derive を走らせていないため。頭に抽出の診断の欄が増えた）。NOTE 7 件は「頭書きが無い」。grade は 105 件のうち機械で照合できるもの 45 件（前と同じ）。coverage・classify --list・review -o は最後まで走り、数は前と同じ。
    - OCR の文字の層: references の PDF 56 件を §4.2 の規則で走査し、当たったのは 7 件（設計の 7 件と一致）。
    - 未確認: `extract --header-only` を実データに当てること。原稿のリポジトリでは extract を走らせない決まりで、コピーで試す手は権限の判定で止まった。
    - 設計の変更: §4.4 の 2（頁の区切り）は、頭書きの pages が Source.pages() とも、改ページ文字 `\f` の数 + 1 とも違うときに診断する規則に書き直した（利用者が 2026-10-22 に承認）。最後の頁が空の PDF（work_efficiency）が、Source.pages() だけで比べると extract --force でも直らない NOTE になるため。
- [x] C2 要ヒューマンチェックと原本での確認の記録 (2026-10-22、設計 §5.1〜§5.4、§5.6、§5.8)
  - 確かめた記録（2026-10-22）:
    - 試験: `python -m pytest -q tests` が 96 件すべて通る（既存の 84 件と、tests/test_human_check.py の 12 件。§5.10 の 1〜5・8・9、§5.8 の承認と候補の受け入れを含む）。
    - 実データ（読むだけ）: check は ERROR 11 件がすべて「導く欄（文献）が古い」（derive を走らせていないため）。要ヒューマンチェックの印は 4 件（kawahara2013 の近似一致、確認済 0）。NOTE 15 件は、抽出の診断の頭書き 7、kawahara2013 の 0.2.0 の自由文の記録 4（形でない）、根拠の NOTE 4。OCR の文字の層の印はまだ出ない（頭書きを足す移行の後に出る）。grade・coverage・classify --list・review -o は最後まで走り、数は前と同じ。
    - 未確認: confirm・apply・checkpoint を実データに当てること（確認のコマンドは読むだけの範囲で走らせない決まり）。
    - 設計の解釈（報告で確認）: §5.3-1 の 違う の問題の文は、「原本と違うと報告された。逐語を直して確かめ直す」とする（設計どおり。利用者が 2026-10-22 に承認）。INFO の「review --source-checks」は C3 で作ったコマンドを指す。
- [x] C3 review で要ヒューマンチェックを確かめる材料と依頼の JSON (2026-10-23、設計 §5.5)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 110 件すべて通り、スキップは無い（前の 96 件、tests/test_source_review.py の 9 件、tests/test_review_js.py の JS の 5 件。node あり）。§5.10 の 6（依頼の JSON の形）と 7（JS の原本での確認）を含む。
    - 実データ（読むだけ、出力は一時フォルダ）: check は ERROR 11 件がすべて「導く欄（文献）が古い」。要ヒューマンチェックの印は 4 件（kawahara2013 の近似一致、確認済 0）。`review --source-checks` の md と JSON、`review -o` の md、`review --html` が最後まで走る。md の要ヒューマンチェックの行と `confirm … --source` の命令は 4 件、HTML の入力は 4 件。grade・coverage・classify --list は前と同じ数。
    - 未確認: 承認の HTML を画面で開いて操作すること。JS の画面の部分（クリックと同じ抜き書きの同期）は、構文の確認（node --check）だけで、動かしていない。
    - 設計の解釈（報告で確認）: module.exports に missingSourceNotes と isStaleSource を足した（既存の名前は変えていない）。依頼の JSON の answer_example は、原稿と作った時刻だけ実値、by・saved・id・fingerprint は `<…>` のまま。候補の新しい抜き書きには原本での確認の入力を出さない（抜き書きの ID が無いため）。
- [x] C4 孫引きの欄 (2026-10-23、設計 §6)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 123 件すべて通る（前の 110 件、tests/test_secondary_source.py の 13 件。§6.6 の 1〜6 を含む）。
    - 実データ（読むだけ、出力は一時フォルダ）: check は ERROR 0 件で exit 0、NOTE 33 件、関連研究の INFO は 2 件（harada2006#e2、hua2026_typing_dissolution#e7。どちらも孫引きは無い）。grade・coverage・classify --list（--all を含む）・`review --source-checks -o` の md が最後まで走る。原稿の抜き書きには孫引きが無いので、孫引きの INFO と cite.attribution の一致は実データでは出ない（試験で確かめた）。
    - 未確認: 承認の HTML を画面で開き、「孫引き」の行を見ること（HTML は文字列の試験だけ）。原稿に孫引きを書いて実データで確かめること（原稿のデータは変えない決まり）。check の ERROR が 0 件になった理由（C3 の記録の「導く欄が古い」11 件は今は出ない）は確かめていない。derive は走らせていない。（後に確かめた: 原稿のリポジトリの 0b93ca9 で derive が走り、抽出の頭書きも足されていた。C7 の記録を参照。）
    - 設計の解釈（報告で確認）: 台帳に書く status は、孫引きを使わない今までの式のまま。一覧と review は今の記録から決める。値の中の語は「、」で分け、書誌の key と完全に一致するものだけを拾う（複数なら「元の文献は書誌にある（a、b）」）。cleared_by と compare は同じ型に置けない（_validate で断る）。候補の新しい抜き書きの 孫引き は空。tests/test_source_review.py の根拠の形に secondary を足した（既存の試験の形を review_data に合わせた）。
- [x] C5 check の分類器の数を classify --list とそろえる (2026-10-23、設計 §7)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 125 件すべて通る（前の 123 件と、tests/test_classifier.py の新しい 2 件。材料（逐語）を変えた後と、引用が消えた後に、check と classify --list の判定・印・古い件数が一致する。§7.5 を含む。マニフェストの件数も check と一致する）。
    - 実データ（読むだけ、出力は一時フォルダ）: check は ERROR 0 件。分類器は 判定 8 件のうち印 2 件、古い判定 8 件（classify --list も同じ 8・2・8）。check で run_check は一度だけ走る（呼び出しを数えて確かめた）。grade・coverage は HEAD と同じ出力。`review --source-checks -o` の md が最後まで走る。
    - 未確認: checkpoint で run_check が二度走らないことは、コードを読んだことと試験（checkpoint の試験で件数が一致する）で確かめた。実データの checkpoint は、マニフェストを書くので走らせていない。
    - 設計の解釈（報告で確認）: 単位が無くなった判定に加えて、型が登録から外れた判定（cite.strength の 3 件）も古いに数える。以前は黙って飛ばしていた。試験の import の規則は、check から review への関数の中の import だけを例外にした（§7.3 の形を固定するため）。classify --list --cids で絞ると、絞り外の判定が古いに数えられる。
- [x] C6 出典ごとの網羅 (2026-10-23、設計 §8.1、§8.2 の 2)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 138 件すべて通る（前の 125 件、tests/test_coverage.py の 13 件。§8.1 の 9 の 1〜8 と、--checkable で repeat の件が外れる試験、除外の part の試験を含む）。
    - 実データ（読むだけ、出力は一時フォルダ）: check は ERROR 0 件で exit 0。網羅の INFO は「出典らしきもの 92（括弧 85）のうち、印のあるもの 24、印の無いもの 68」（前は括弧 79 のうち 18・61）。増えた分は、出典ごとに分けた 7 件（DSCR、StepWrite、W3C、Smartbox、緒方・後藤、WISS、Zhu の「（…; …）」）と、頁だけ・同書の括弧 6 件（いずれも直後に印があり、印ありになる）。Smartbox の括弧は、印の key が二つ目の出典なので、一つ目が印の無いものになる。grade・classify --list は前と同じ出力。`review --source-checks -o` の md が最後まで走る。
    - 未確認: propose --checkable を実データに当てること（作業票を原稿のリポジトリに書くため、走らせていない）。checkpoint の manifest の parens は試験で確かめた（実データの manifest は書いていない）。
    - 設計の解釈（報告で確認）: 出典の番号 part は 0 から。表示は k/n（k = part + 1）。一件の括弧の source は括弧の中身。書誌を渡さないときも、括弧の分けと repeat は働く（印の判定だけが今と同じ）。実データでは、一件の括弧の印の有無と除外が HEAD と一致する（分けた括弧を除く）。propose は --checkable 以外では repeat の件も作業票に出す（§8.2 の 2 のとおり）。作業票の見出しは、同じ括弧の出典どうしで括弧が同じ文字列になる（item の ID で区別する。作業票の形は変えていない）。
    - 今の実装のまま採り、記録だけ残した判断（2026-10-23、利用者）:
      - 頁だけ・同書の括弧（repeat）を --checkable なしの propose の作業票にも出す。key の候補は括弧の前の 30 字から取るので外れやすい。作業票は人が見て選ぶ候補なので、外れても害は小さいとみた。外れが目立てば、repeat の件を作業票から外すか、候補の取り方を見直す。
      - 括弧の直後の印が文の外（「。」の後）にある形で、余った印の数え方が以前と変わった（設計の文言に合わせた）。実データに当たる例はない。例が出たら数え方を見直す。
- [x] C7 0.3.0 の文書と版 (2026-10-23、設計 §9、§5.7)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 138 件すべて通る。この項目で試験は足していない（TOOL_VERSION を固定する試験も、文書の文言を見る試験も無い）。
    - 実データ（読むだけ、出力は一時フォルダ）: check は ERROR 0 件で exit 0。網羅は C6 と同じ（出典らしきもの 92（括弧 85）、印のあるもの 24、印の無いもの 68）。grade・coverage・classify --list は C6 と同じ出力。`review --source-checks -o` の md と `review --source-checks --json -o` の依頼（cite-bridge-source-checks/1、13 件）が最後まで走り、依頼の鍵と answer_example の鍵が SPEC §5.1 の形と一致する。
    - 基準線: 原稿のリポジトリの 0b93ca9（2026-10-23）で、derive と抽出の頭書きの移行（SPEC §11 の 0.3.0 の移行の手順 1〜2）が済んでいた。check の ERROR が「導く欄（文献）が古い」11 件から 0 件になったのは、これによる。
    - 未確認: checkpoint の manifest の新しい鍵（by、source_checks、coverage.parens）を実データで書くこと（原稿のリポジトリに書くため走らせていない）。鍵の並びはコードを読んで SPEC §8 と合わせた。外部の AI に依頼を回して判断ファイルを受け取る流れは、まだ一度も回していない。
    - 設計の解釈・違えた点（報告で確認）: (1) SPEC §8 の例に、設計 §5.6 の by と §5.3 の source_checks を足した。(2) §11 の版の方針は、設計 §9-3 のとおり、1.0 より前は既存のファイルの状態が変わる変更でも副版を上げる、に書き換えた（前の「主版を上げる」の文を替えた）。(3) 依頼の JSON の節は SPEC §5.1 に置いた（設計は節の場所を決めていない）。(4) SKILL の試験の段落の「70件」は古いので外した。(5) README と SKILL に、0.2.0 までの論文固有の記述が残っている（README の「この道具を作った論文では」の二文、thesis のパス、SKILL の 2026-10-16 の例など）。CLAUDE.md の規則 7 に照らして別途判断する。この項目では触れていない。

## 0.3.0 の後: 文書の掃除と抽出の文字コード

項目の順は C8 → C9。

- [x] C8 README・SPEC・SKILL から論文に固有の記述を除く (2026-10-23)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 138 件すべて通る。文書だけの変更で、試験は変えていない。
    - 確認: README・SPEC・SKILL を `thesis`・`構想`・`この道具を作った論文`・`§16`・`§18`・`Grid 3`・`stepwrite`・`2026-10-16` で探して 0 件。残る「論文」は、道具の目的や一般の語としての使い方だけ。
    - 実データ（読むだけ、出力は一時フォルダ）: check の出力は C7 と同じ（ERROR 0 件、exit 0）。文書だけの変更で、道具の動きは変えていない。
    - 消した記述と書き換え（規則や理由は残した）: (1) 設計の経緯を指す行（README・SPEC・SKILL の冒頭付近と、README の文書の節）→ `docs/design-0.3.0.md` を指す。(2) 構想メモの節番号（§16.2 の 6・7、§16.6、§16.7、§18、§6 の 7、§13）→ 番号を外した。規則の文（要約に誤読を補わない、指摘を承認の理由から分ける、書き手と役割を分ける）は残した。(3) README の「この道具を作った論文では、書誌全体の約 4 割」→ 「PDF も Web の写しも無い文献は、照合できない格になる」（件数は消し、限界の文は残した）。(4) README の「実際に見つかった誤り 7 件のうち 2 件」→ 件数を消し、「実際に見つかった誤りの多くを見逃した」にした。(5) SKILL の 2026-10-16 の事例（Grid 3 の頁）→ 事例を消し、図にしか無い内容を照合の範囲に入れる理由だけを残した。(6) 例の論文の実パス（`notes/書誌リスト.md`）→ `bib/bibliography.md`。(7) 例に使っていた論文の文献（StepWrite）→ 架空の key `smith2020` と英文の例に替えた。記入の日付も 2026-01-01 にした。(8) 分類器の台帳の例の時刻（SPEC §6.4）→ 2026-01-01。
    - 未確認: 人が読んで文の流れを確かめていない（置き換えた文が前後と続くかは見ていない）。
    - 設計の解釈（報告で確認）: 0.2.0 までの設計の経緯は、この repo には無い（構想メモは論文のリポジトリにある）。そのため、設計の行は 0.3.0 の設計書だけを指す。
- [x] C9 extract --header-only が UTF-8 でない抽出テキストで止まらない (2026-10-23)
  - 確かめた記録（2026-10-23）:
    - 試験: `python -m pytest -q tests` が 139 件すべて通る（前の 138 件と、tests/test_extraction.py の新しい 1 件）。新しい試験は、Shift_JIS の抽出テキストと UTF-8 の抽出テキストを並べて `--header-only` を走らせ、飛ばす理由（`skip paper2020: refs/_txt/paper2020.txt は UTF-8 で読めない（頭書きを足さなかった）`）が出て、次の文献に頭書きが足され、Shift_JIS のバイトが変わらないことを確かめる。
    - 実データ（読むだけ）: check の出力は C8 と同じ（ERROR 0 件、exit 0）。extract --header-only は原稿のリポジトリでは走らせていない（決まり）。
    - 未確認: 実データに UTF-8 でない抽出テキストがあるか、あればその扱い。extract を実データで走らせていないため、確かめていない。
    - 設計の解釈（報告で確認）: 飛ばすのは UTF-8 として読めないときだけで、文字コードの推測も変換もしない。check と Source の読み方（置換文字で読む）は変えていない。README と SKILL は、飛ばす場合を並べていないので変えていない。

## 0.3.0 の後: 2026-10-31 のレビューで見つけた穴

道具の全体を読み、一時フォルダの小さな一式で動かして見つけたもの（0971124 の時点）。どれも提案で、決めてから着手する。
先に指紋の照合を素通りできる穴（C10、C11）と、確認待ちを黙って通す穴（C12、C13）を塞ぐ。

- [x] C10 判断ファイルの指紋が空か無いものを断る (2026-11-05、apply で SKIP にする)
  - 確かめた記録（2026-11-05）:
    - cite_bridge/apply.py: 件を書く前に `_gap` で照合に要る欄を見る。空か無い件は書かず、`SKIP <id>: 判断ファイルの <欄> が空か無い。書かなかった` を出して次の件へ進む。欄は decisions が `id`・`fingerprint`・`evidence`（action も remark も無い件は従来どおり何もしない）、candidates（action が accept か reject の件のみ）が `id`・`cfp`、confirms と source_checks が `id`・`fingerprint`。`seen` の falsy 判定には頼らない。件が辞書でない、または id が無いときは SKIP の ID を `?` で出す。
    - 直した前は、decisions の空の `fingerprint` は write_approval の照合で「本文が変わった」の文で断り、空の `cfp` は apply_candidate で「候補が変わった」の文で断っていた（どちらも誤った理由の文）。confirms と source_checks の空の `fingerprint` は `if seen and` の falsy 判定で照合を飛ばして書いていた。鍵の欠けた件は KeyError で apply が止まっていた。直接の `confirm` コマンドは変えていない。
    - 試験: tests/test_bridge.py の test_apply_skips_empty_fingerprints（decisions・candidates・confirms・source_checks の指紋が空。同じファイルの指紋の合う要約の確認は書く）と test_apply_skips_missing_keys_and_goes_on（decisions の evidence、candidates の cfp、confirms の id、source_checks の fingerprint の欠け。KeyError が出ず、候補の却下は書く）。`python -m pytest -q tests`: 141 passed（前は 139）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。`apply`（`--dry-run` を含む）は、この項目の共通の確かめ方で「derive・extract・confirm・apply は走らせない」と決まっているので走らせていない。
    - SPEC.md は変えていない。§5 の「fingerprint が今と合わなければ書かず、理由を出す」に空と欠けが入るため。
- [x] C11 承認の HTML が、要約が変わった後の要約の確認を戻さない (2026-11-06、印に要約の指紋を持たせ、違う印と前の形の印を戻さない)
  - 確かめた記録（2026-11-06）:
    - cite_bridge/templates/review.js: `summaryFp(D, e)`（引用の根拠の excerpts、無ければ orphans から、この HTML での要約の指紋を引く。どちらにも無ければ undefined）と `isStaleConfirm(v, fp)`（印が無い、オブジェクトでない、今の指紋が無い、指紋が違う、のどれかで古い）を足し、module.exports に加えた（既存の名前は変えていない）。
    - localStorage の形の変更（SPEC の形式には入っていない）: `confirms` は、前は抜き書きの ID の文字列の並び、今は `{id, fingerprint}` の並び。fingerprint は印を付けた HTML での要約の指紋。collect はこの形で残し、restore は `isStaleConfirm` が真の印（指紋の違う印と、前の形の文字列の印）を戻さない。前の形の印は一度だけ外れ、人が付け直す。
    - buildOutput は、前と同じく今の HTML の要約の指紋を判断ファイルに付ける（判断ファイルの形 cite-bridge-decisions/1 は変えていない）。`confirms` の要素は文字列と `{id, …}` のどちらも受ける。どちらにも無い ID は前と同じく落とす。
    - 試験: tests/test_review_js.py に test_summary_fingerprint_comes_from_citations_or_orphans、test_summary_confirm_with_other_or_no_fingerprint_is_not_restored（同じ指紋は戻す、違う指紋・前の形・無い ID は戻さない）、test_summary_confirm_in_output_has_the_current_fingerprint。`python -m pytest -q tests`: 150 passed（前は 147。node あり、スキップ無し）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。`review --html -o <一時フォルダ>` も走り（主張の引用 23 件、要約の確認の入力 22）、出た HTML の script は `node --check` を通る。thesis の git status は前後とも空。derive・extract・confirm・apply は走らせていない。
    - 未確認: 承認の HTML をブラウザで開き、印を付けて作り直した後の戻り方を画面で見ること（DOM の部分は構文の確認だけ）。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C12 apply が一件の失敗で途中で止まらない (2026-11-05、失敗の件を SKIP にして続ける)
  - 確かめた記録（2026-11-05）:
    - approve.py の `_citation_now` は、印がちょうど一つ無い件とブロックが無い件を `(None, 理由)` で返す（前は `sys.exit`）。`write_approval` と `write_remark` はこれを `(False, "<id>: 理由")` にする。`write_remark` は、印の無い ID の指摘を書かない（前は、ブロックさえあれば印が無くても書いていた）。`write_confirm`・`write_source_check`・`apply_candidate` は、もとから `sys.exit` を使っていない（確かめた）。
    - apply.py: 書き込みの関数が返した失敗は `skipped` に入り、`SKIP` の行になる。confirms と source_checks の失敗の文は、ID で始まらないので `_tag` で `<id>: ` を付けた。decisions と candidates の文は、もとから ID で始まる。書いた件と書かなかった件の数を出し、`applied.json` を記録する（書かなかった件があるときは終了コード 1）。
    - approve と confirm のコマンドは、失敗の文を `sys.exit(文)` で出すので、終了コードは 1 のまま。approve の失敗の文は、ID の頭つき（`c009: 原稿に〔c009〕がちょうど一つ無い（0 箇所）`）になった（前は頭無し）。
    - 試験: tests/test_bridge.py の test_apply_skips_absent_ids_and_goes_on（印の無い c009 とブロックの無い c003 を、有効な件に挟む。applied.json の written 2・skipped 3、再適用は「適用済み」）、test_apply_skips_absent_entries_of_other_kinds（候補の文が変わった件、抜き書きの無い confirm と source_check を挟み、後ろの要約の確認は書く）、test_approve_and_confirm_absent_ids_still_exit_1（approve と confirm が理由を出し、終了コード 1）。`python -m pytest -q tests`: 144 passed（前は 141）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。`apply` は、共通の確かめ方で「derive・extract・confirm・apply は走らせない」と決まっているので走らせていない。
    - SPEC.md と README.md は変えていない。apply の挙動の文（§5 の「合わなければ読み飛ばして理由を出す」）はそのまま正しい。
    - 閉じた時点の確認（leader）: git diff を確かめ、`python -m pytest -q tests` は 144 passed。レビュアーは接続していなかったので、この項目はレビューを受けていない。後で統制のセッションが差分を読んで確かめた（2026-11-05。apply から呼ぶ書き込みの関数に `sys.exit` が残らないこと、propose の受け入れの `write_approval` は印とブロックを書いた直後に呼ぶので失敗しにくく、前より悪くならないこと、指摘も原稿に印の無い ID では SKIP になること）。
- [x] C13 引用のファイルが無いとき check を確認待ちにする (2026-11-05、無いとき NOTE を出して --strict と checkpoint を止める)
  - 確かめた記録（2026-11-05）:
    - cite_bridge/check.py の run_check: 引用のファイルが無い枝（`cfg.CIT` が存在しない）で、`notes` に `<cfg.CIT のパス>: 引用のファイルが無い（設定の citations か --citations のパスを確かめる）` を足す。ERROR は増やしていない（CLAUDE.md の規則 4）。引用のファイルが有る枝は変えていない。
    - 出力は既存の NOTE と同じ経路（cmd_check の `print("NOTE ", n)`）なので、行は `NOTE  <パス>: …` になり、NOTE の前後に空白が二つ入る（既存の NOTE も同じ）。
    - `check --strict` は既存の NOTE と同じく、確認待ちとして exit 1。`checkpoint` は notes があれば書かず exit 1。普通の `check` は NOTE だけなら exit 0 のまま（既存と同じ）。SPEC・README・SKILL は NOTE の全部の一覧を書いていないので、変えていない。
    - 試験: tests/test_bridge.py の test_missing_citations_file_is_a_note。引用の有る一式（承認済み）では、check --strict が exit 0 で NOTE は出ない。設定を `bridge/citation.md` に打ち間違えると、check は exit 0 で NOTE を出し、check --strict と checkpoint は exit 1、bridge/checkpoints は作られない。`--citations bridge/none.md` も同じ。正しい `--citations` に戻すと check --strict と checkpoint は exit 0。
    - `python -m pytest -q tests`: 145 passed（前は 144）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件、「引用のファイルが無い」の NOTE は 0 件（thesis の bridge/citations.md は有る）。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。checkpoint・apply・derive・extract・confirm は走らせていない。
    - `--citations` は全体の選択肢なので、サブコマンドの前に置く（`bridge.py --citations X check`）。試験もその形を使う。
    - 閉じた時点の確認（leader）: git diff を確かめ、`python -m pytest -q tests` は 145 passed。レビュアーは接続していなかったので、この項目はレビューを受けていない。
- [x] C14 --citations で写しを指したときの記録の置き場 (2026-11-08、設定で明示していない applied・candidates・excluded・judgments を --citations のフォルダに置く)
  - 決めたこと（2026-11-08、利用者）: 4 つとも、設定で置き場を明示していなければ `--citations` で指した引用のファイルのフォルダに置く。判定の台帳も追わせる（引用の ID で引くので、原稿が複数あって共有すると同じ ID の判定が互いを古くする）。設定で明示した置き場は動かさない（台帳を写しと共有したいときは judgments を明示する）。
  - 確かめた記録（2026-11-08）:
    - cite_bridge/config.py の load_config が citations（--citations の値）を受け、引用のファイルを差し替えてから既定の置き場を決める。cli.py は設定を読んだ後に CIT だけを替えるのをやめ、値を load_config に渡す。
    - SPEC.md と SPEC.en.md: §9 の表の bridge に judgments を足し（設定は前から読んでいたが表に無かった）、省いた置き場の既定と --citations のときの置き場、明示した置き場は動かないことを書いた。README.md と README.en.md の「最小の使い方」に --citations の段を足した（前は README に説明が無かった）。SKILL.md と SKILL.en.md の [bridge] の補足に judgments と --citations のときの置き場を足した。
    - 版は上げていない。§7 の記録は §11.1 で固めない範囲で、欄・形式名・指紋・ファイルの状態は変わらない。
    - 試験: tests/test_bridge.py の test_apply_to_copy_keeps_original_log（写しを指して apply すると記録は trial/applied.json に入り、bridge/applied.json は作られず、同じ判断ファイルを本物に当てても「適用済み」で断られない）と test_record_paths_follow_citations_unless_set（既定、--citations のとき、applied と judgments を明示したときの 4 つの置き場）。直す前のコードでは 2 つとも落ちることを確かめた。`python -m pytest -q tests`: 185 passed（前は 183）。
    - 実データでの確認（読むだけ）: check は exit 1 で、ERROR は許してある「ms_dictate_word_web#e3: 導く欄が古い」だけ、NOTE 35、承認済 23。grade・coverage・classify --list・review --source-checks -o（一時フォルダ）が exit 0。原稿の設定は 4 つを明示しておらず、--citations を使わないので置き場は前と同じ。原稿のリポジトリの git status は空のまま。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C15 引用のブロックの ID の重複を確認待ちにする (2026-11-06、重複は NOTE にして書き込みを断る)
  - 確かめた記録（2026-11-06）:
    - cite_bridge/check.py の run_check: 引用のブロックの loop で、同じ ID の二つ目以降に `notes` を足す（先の行は最初のブロックの行）。ERROR は増やしていない（CLAUDE.md の規則 4）。出力は既存の NOTE と同じ経路なので、行は `NOTE  <パス>:<行> <ID>: …` になり、NOTE の後に空白が二つ入る。
    - cite_bridge/approve.py の `_citation_now`: 同じ ID のブロックが二つ以上なら `(None, "<パス> に <ID> のブロックがちょうど一つ無い（<n> 個）")` を返す。n = 0 の「ブロックが無い」の文言は変えていない。`write_approval` は `<ID>: ` を付け、`write_remark` は `_citation_now` を通るので同じ理由になる。apply は decisions の approve と remark をそれぞれ SKIP に入れ、残りを処理する。`_replace_block_lines` で引用のブロックを書くのは `write_approval` と `write_remark` だけで、どちらも `_citation_now` の後に走る（確かめた）。候補の受け入れは新しい ID のブロックを末尾に足すだけなので、重複を作らず、この変更の対象外（確かめた）。
    - 試験: tests/test_bridge.py の test_duplicate_citation_block_is_a_note_and_writers_refuse（check が NOTE を出し、--strict は exit 1、approve と指摘の apply が理由つきで断り、引用のファイルは変わらない）と test_apply_skips_duplicate_block_and_writes_the_rest（重複した c001 は SKIP、別の ID の c002 は承認を書く、applied.json は written 1・skipped 1）。
    - `python -m pytest -q tests`: 147 passed（前は 145）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件、「ID の重複」の NOTE は 0 件（thesis の引用に同じ ID のブロックは無い）。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。checkpoint・apply・derive・extract・confirm は走らせていない。
    - SPEC.md と README.md は変えていない。NOTE の全部の一覧はどちらにも無い（C13 と同じ）。
    - 閉じた時点の確認（leader）: git diff を確かめ、`python -m pytest -q tests` は 147 passed。レビュアーは接続していなかったので、この項目はレビューを受けていない。
- [x] C16 指示の引用の欄と承認を SPEC とそろえる (2026-11-07、SPEC を実装に合わせ、指示で要るのは書誌の key だけにした)
  - 確かめた記録（2026-11-07）:
    - SPEC.md §3.1: 表の 理由・記入・承認 を「主張のとき要」にし、表の下に、指示の引用で要るのは `文献` の key（書誌にあるもの）だけで、理由・記入・承認は求めない（書けば review の材料に出るが確認待ちにしない）と書いた。§3.2 の頭に、承認の状態は主張の引用に付くと足した。
    - README の「構成」に主張と指示の二種類の段を、SKILL.md の引用の節に指示で要るものの二行を足した。
    - 実装は変えていない（check.py は指示の引用で 文献 の key と印の key だけを見て、承認の状態を数えない。review は欄があれば材料に出し、確認待ちに入れない）。版は上げない。
    - SPEC §6.2 の下書き（`propose --load`）は、指示にも 理由・記入 を求めたまま。書き手の作業票の形で、引用のブロックの必須ではないので変えていない。
    - 試験: tests/test_bridge.py の test_pointer_needs_only_a_bibliography_key（承認者の一覧あり。種類と文献だけの指示 c002 で `check --strict` が 0 で c002 の行を出さず、集計が「指示 1」、checkpoint も通る。文献を書誌に無い key にすると今の ERROR）。`python -m pytest -q tests`: 158 passed（前は 157）。
    - 実データでの確認は、コードを変えていないので走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C17 試験が pymupdf の有無と版で落ちない (2026-11-05、無い環境ではスキップ、2.0 でも通る)
  - 確かめた記録（2026-11-05）:
    - pymupdf の無い環境の再現: 利用者の環境は触らず、一時フォルダ（scratchpad の nopymupdf）に pymupdf.py と fitz.py を置き、ImportError だけを投げる偽物にした。`PYTHONPATH` の先頭に置いて `python -m pytest -q tests` を走らせた（子プロセスの bridge にも効く）。修正前は、test_snapshot_pdf_url と test_source_checks_images_option_writes_page_image の 2 件が失敗し、他の PDF の試験は飛んでいた（この 2 件が失敗したのは、偽物の ImportError による。実際に無い環境では ModuleNotFoundError になる）。
    - 修正: tests/test_bridge.py に `HAS_PYMUPDF`（pymupdf の import の成否）を置き、test_snapshot_pdf_url に `skipUnless`。tests/test_source_review.py の test_source_checks_images_option_writes_page_image に `tb.HAS_PYMUPDF` の `skipUnless`。tests/test_extraction.py は、もとの `skipIf`（モジュールの pymupdf）のまま。
    - pymupdf の無い環境: `python -m pytest -q tests` は 129 passed、15 skipped（飛んだのは test_extraction の 13 件と、上の 2 件）。
    - 縦横比の確認: 正方形の画像を頁に `insert_image` すると、pymupdf 2.0 では既定で頁の 70.7% を覆い、`keep_proportion=False` で 100%。1.28.2 では既定でも 100%。tests/test_extraction.py の make_pdf と tests/test_source_review.py の make_pdf に `keep_proportion=False` を入れた。2.0 で修正前の 4 件が落ちることは、この比で確かめた（修正前の試験は 2.0 で走らせていない）。
    - pymupdf の版: 1.28.2（この環境の既定、Python 3.12.10）で `python -m pytest -q tests` は 144 passed。2.0 は `pip install --target` で一時フォルダに入れ、`PYTHONPATH` で先頭に置いて走らせた（利用者の環境は変えていない）。2.0 でも 144 passed。
    - README の「動かすのに要るもの」: 試験で確かめた版として 1.28.2 と 2.0 を書いた。2.1 は版の一覧にあるが、試していない。
    - 実データ（読むだけ）: 変えたのは tests と README だけなので、実データへの影響は無い。`check`・`grade`・`coverage`・`classify --list`・`review --source-checks -o <一時フォルダの md>` は、cwd を thesis にして exit 0。`check` の ERROR は 0 件。`apply`・`derive`・`extract`・`confirm` は走らせていない。
    - 閉じた時点の確認（leader）: git diff を確かめ、`python -m pytest -q tests` は 144 passed（pymupdf 1.28.2）。レビュアーは接続していなかったので、この項目はレビューを受けていない。pymupdf 2.1 は試していない。
- [x] C18 model の承認と、README の「人の承認が保証する」をそろえる (2026-11-07、一覧で model の者の引用の承認を確認待ちにし、版を 0.4.0 にした)
  - 確かめた記録（2026-11-07）:
    - cite_bridge/manuscript.py に `model_approval_problem(by)` を足した（承認者の一覧で model なら理由の文、一覧が無いか human なら None）。cite_bridge/check.py の run_check は、承認済の引用で、書き手と同じ model の規則（§5.8）に当たらず、この理由があるとき `NOTE <パス>:<行> <ID>: 承認を数えない（model '<名前>' の承認は記録に残るが、承認済には人（human）の承認が要る）` を出し、状態を未承認として数える（既存の「承認を数えない（書き手と同じモデル …）」と同じ形。続けて「未承認（節）」の NOTE も出る）。承認者の数（approvers）には入らない。ERROR は増やしていない。
    - approve と apply は変えていない（model の承認は今までどおり書け、記録に残る）。原本での確認と要約の確認も変えていない。
    - 道具の版: cite_bridge/config.py の TOOL_VERSION を 0.4.0 に。SPEC の頭の形式の版と §8 のマニフェストの例も 0.4.0 に。
    - SPEC.md §3.2（承認済の条件に、一覧があるときは human の承認であること）、§9 の approvers の行、§11 の 0.4.0 の項と移行の手順。README の「何をする道具か」に一行、SKILL.md の承認者の一覧の段に三行。
    - 試験: tests/test_bridge.py の test_model_approval_is_kept_but_pending（一覧あり。model の承認は書けて記録に残り、check が NOTE を出して未承認 1、approvers は空、`check --strict` と `checkpoint --by alice` が止まり checkpoints を書かない。人が承認すると承認済 1 で --strict が通る）と test_approval_without_approver_list_is_unchanged（一覧が無いと同じ名前の承認は承認済 1 で --strict が通る）。human の承認が変わらないことは、前者の後半と既存の試験で見る。`python -m pytest -q tests`: 160 passed（前は 158）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `check` は exit 0、ERROR 0 件、NOTE 33 件（C21 のときと同じ）、「承認を数えない」は 0 件、集計は「主張 承認済 23 / 要再確認 0 / 未承認 0、指示 5」で変わらない（承認者の一覧は human の一名だけ）。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` も exit 0。thesis の git status は前後とも空。derive・extract・confirm・apply・checkpoint は走らせていない。
    - 残したこと: review は model の承認の引用を今も「承認済」として扱い、既定の確認待ち（`review` と `review --html`）に出さない。完了条件の外なので変えていない。SPEC §11 の移行の手順では、ID か `--all` で指すと書いた。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [-] C19 レビューで見つけた小さな崩れ (却下 2026-11-05、1 項目 1 依頼にするため C21〜C25 に分けた)
- [x] C20 短い逐語の照合と、確認者の名前の比べ方 (2026-11-07、欧文 3 語以下・和文 10 字以下の逐語を要ヒューマンチェックにし、名前を正規化して比べる)
  - 決めたこと（2026-11-07、利用者）: 短い逐語は、和文の字を含めば空白を除いた字数が 10 字以下、含まなければ空白で区切った語数が 3 語以下。扱いは要ヒューマンチェックの理由「逐語が短い」（原本での確認で解ける）。名前は NFKC・大文字と小文字の無視・前後の空白の除去をしてから比べる。
  - 確かめた記録（2026-11-07）:
    - cite_bridge/derive.py に `is_short_verbatim` と上限の定数（SHORT_WORDS 3、SHORT_CHARS 10）を足した。`human_check_reasons` は逐語を受け取り、逐語が抽出テキストに見つかって短いとき「逐語が短い」を足す（見つからないものは前から「照合で見つからない」）。derive と review の新しい抜き書き（候補）の両方から逐語を渡す。和文の字の判定は cite_bridge/source.py の `is_cjk`（かな・漢字・全角の字）。
    - cite_bridge/manuscript.py に `same_name` を足し、`self_check_problem` が書き手と確認者をこれで比べる。原本での確認・要約の確認・承認・候補の受け入れはどれも `self_check_problem` を通るので、四つとも同じ比べ方になる。承認者の一覧の引きは前と同じく完全一致（一覧に無い名前は前から断る）。記録の文字は変えない。
    - SPEC.md §2.1 の条件 3（名前の比べ方）、§2.2（理由「逐語が短い」と長さ）、§11 の 0.4.0 の項と移行の手順 4・5。README と SKILL.md の要ヒューマンチェックの理由と記録が有効な条件。版は C18 で上げた 0.4.0 のまま（まだ push していない）。
    - C18 の直し漏れ: SKILL.md の「保証と持ち主」が「承認者は役割で、人か、書き手と別のモデル」と書いていたので、人の承認が保証し、model の承認は確認待ちになると直した。
    - 試験: tests/test_human_check.py の test_short_verbatim_boundaries（3 語と 4 語、10 字と 11 字、和文の字を含む欧文混じり）、test_short_verbatim_needs_source_check（3 語の逐語は照合が一致でも印が付き、4 語には付かない、check が NOTE を出し `confirm --source` で消える）、test_names_are_compared_after_normalizing（全角・大文字・空白の違い。書き手が Reviewer-Model の抜き書きを reviewer-model が原本で確認しようとすると断る。前のコードでは書けた）。`python -m pytest -q tests`: 163 passed（前は 160）。
    - 実データ（読むだけ。thesis のフォルダ）: `check` は exit 1 で、ERROR は「ms_dictate_word_web#e3: 導く欄が古い」の 1 件だけ（逐語 `bold that` が短く、derive すると印が付くため。台帳の共通の確かめ方で認めた ERROR）。NOTE は 33 から 35 に増えた。増えた 2 件は、その抜き書きの「要ヒューマンチェック（逐語が短い）」と、それを根拠にする c008 の NOTE。集計は「主張 承認済 23 / 要再確認 0 / 未承認 0、指示 5」で変わらない。名前の正規化で新しく出た NOTE は無い（記入は Claude、承認は hiatama で、書き違いは無かった）。`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` は exit 0。thesis の git status は前後とも空。derive は走らせていない（利用者が走らせると e3 に印が付き、原本での確認が要る）。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C21 判定の台帳の読めない行で止まらない (2026-11-07、読めない行は飛ばし、check が INFO で行番号を出す)
  - 確かめた記録（2026-11-07）:
    - cite_bridge/judge.py の read_ledger: 読めない行（UTF-8 でない・JSON でない・item・type・label が文字列でない・json.loads が RecursionError になる行）を飛ばす。load_ledger はその辞書を返す。check・checkpoint・classify は最後まで走る。
    - cite_bridge/check.py の run_check: 飛ばした行があると `INFO <パス>: 判定の台帳の読めない行を <n> 行飛ばした（<行番号>）` を出す。NOTE と ERROR は増やしていない。SPEC.md の判定の台帳の節に規則を書いた。
    - 試験: tests/test_bridge.py の test_unreadable_ledger_lines_are_skipped_and_noted（UTF-8 でない行、JSON でない行、item が数の行、100000 個の `[` の行を含む台帳で、derive・check（INFO の行番号 2、4、5、6）・checkpoint（承認して通す）・classify --list が exit 0）。前の読み方では UnicodeDecodeError と RecursionError で止まることを確かめた。
    - `python -m pytest -q tests`: 155 passed（前は 154）。
    - 実データ（読むだけ。thesis のフォルダ）: check と classify --list の出力は前後で cmp 同一（check は NOTE 33・ERROR 0、飛ばした行は無し）。checkpoint は未承認が残るので exit 1 で前と同じ（書いていない）。
    - 閉じた時点の確認（leader）: レビューの指摘は一件（RecursionError の行で止まる）で、直した。
- [x] C22 keyline の書誌で、先頭の key の行を読み違えない (2026-11-06、先頭の key: の entry は空・accessed は None)
  - 確かめた記録（2026-11-06）:
    - cite_bridge/bib.py の bib_keyline: `key:` が 1 行目のとき、書誌の行を `lines[i - 1]`（最後の行）にせず、entry は空文字、accessed は None にする。注記と PDF の読みは前と同じ。
    - 試験: tests/test_bridge.py の test_keyline_key_on_first_line_reads_no_entry（entry は空、accessed は None、注記の PDF は読む）。前のコードでは落ちることを確かめた。
    - `python -m pytest -q tests`: 151 passed（前は 150）。
    - 実データ（読むだけ。thesis のフォルダを作業フォルダにして `python <cite-bridge>/bridge.py <cmd>`）: `grade` と `coverage` の出力は、変更の前後で cmp 同一。`check` は exit 0、ERROR 0 件。thesis の最初の key: は 40 行目で、先頭の場合は実データに無い。
    - 閉じた時点の確認（leader）: レビュアーは指摘なし（entry 空を読む他のコードも壊れない）。
- [x] C23 書誌の key の重複を確認待ちにする (2026-11-06、二つ目からごとに NOTE。keyline・BibTeX は行、CSL-JSON は何件目)
  - 確かめた記録（2026-11-06）:
    - cite_bridge/bib.py の bib_occurrences と cite_bridge/check.py の run_check: 書誌の見出しの並びで、同じ key の二つ目からごとに `NOTE <パス>:<行> <key>: 書誌の key の重複（先は <行> 行）` を出す（CSL-JSON は行の代わりに何件目）。ERROR は増やしていない。辞書は前と同じく後のものが残る。
    - 試験: tests/test_bridge.py の test_duplicate_key_is_a_note_keyline（三つ目まで NOTE）、_bibtex、_csl_json。重複の無い版と比べて ERROR が増えないことを確かめ、前のコードでは落ちることを確かめた。
    - `python -m pytest -q tests`: 154 passed（前は 151）。
    - 実データ（読むだけ。thesis のフォルダで `python <cite-bridge>/bridge.py check`）: 前後で同一（NOTE 33・ERROR 0、重複の NOTE 0）。
    - 閉じた時点の確認（leader）: レビュアーは指摘なし。
- [x] C24 apply が件ごとにすべての抜き書きを導き直さない (2026-11-07、apply は書き終えてから、書いた抜き書きのファイルごとに一度だけ導き直す)
  - 確かめた記録（2026-11-07）:
    - cite_bridge/derive.py: `derive_excerpts` の一件分を `derive_excerpt_file` に分け、書いた抜き書きのファイルをまとめて導き直す `rederive_files` を足した。cite_bridge/approve.py・propose.py・apply.py: 要約の確認・原本での確認・候補の受け入れは、件ごとに導き直さず、書いたファイルの集合に入れる。cmd_apply は書き終えてから `rederive_files` を一度だけ呼ぶ。単独の approve・confirm はその場で一ファイル分を導き直す（前と同じ）。dry-run は導き直さない。
    - 試験: tests/test_bridge.py の test_apply_rederives_each_written_file_once（5 件の書き込み・2 ファイルで導き直しは 2 回だけ。書いた後に derive を走らせても導く欄は変わらない）。
    - 比較（同じ apply の場面を HEAD の道具と作業中の道具で走らせた）: 導き直しは 5 回から 2 回。書いた結果と apply の出力は前の道具と同一。
    - 実データ（読むだけ。apply は原稿では走らせていない）: `check`・`grade`・`coverage` は前後で cmp 同一。
    - `python -m pytest -q tests`: 157 passed。
    - 閉じた時点の確認（leader）: レビューの指摘なし。
- [x] C25 check.py の潰れた行と、SPEC §6.4 の鍵の受け方 (2026-11-07、Web の写しの取得日を読む行を一行に一つの文にした。SPEC §6.4 の鍵の受け方を、環境変数→bridge.toml の場所の .env→作業フォルダの .env、git に無視されていない .env は止める、の実装に合わせた)
  - 確かめた記録（2026-11-07）:
    - cite_bridge/check.py の run_check（Web の写しの取得日）: 読む行を `src`・`copy_text`・`wm` の一行ずつに分けた。出力は前後で cmp 同一（thesis の check、exit 0）。振る舞いは変えていない。
    - SPEC §6.4: 鍵の受け方を実装（cite_bridge/classifier.py の jev_key）に合わせた。環境変数 TYPESAFE_API_KEY → JEV_API_KEY、次に bridge.toml と同じフォルダの .env（既定 bridge/）→ 作業フォルダの .env。git のリポジトリの中で無視されていない .env があれば鍵を読まずに止める。鍵を読むのは classify --send のときだけ。
    - 試験: `python -m pytest -q tests`: 156 passed。Web の写しの経路は test_accessed_date_info が通ることで確かめた。
    - 閉じた時点の確認（leader）: レビュアーは指摘なし。
- [x] C26 引用のブロックの ID が重複すると、check の集計が二つ目も数える (2026-11-07、二つ目からの重複ブロックは集計と承認者の数に入れない。欄の ERROR と NOTE は出る)
  - 確かめた記録（2026-11-07）:
    - cite_bridge/check.py の run_check: 同じ ID の二つ目からのブロックは、counts（指示を含む）と approvers に入れない。欄の ERROR と NOTE は前と同じく出る。ERROR は増やしていない。
    - 試験: tests/test_bridge.py の test_duplicate_block_is_left_out_of_the_counts（承認済のブロックを写して二つ目にし、理由の欄を空にする。承認済 1、承認者は {alice: 1} のまま、二つ目の欄の ERROR と重複の NOTE が出る）。修正の前は承認済 2 と数えて落ちることを確かめた。
    - `python -m pytest -q tests`: 156 passed。
    - 実データ（読むだけ。thesis のフォルダで `python <cite-bridge>/bridge.py check`）: 変更の前後で cmp 同一（exit 0、INFO「引用: 主張 承認済 23 / 要再確認 0 / 未承認 0、指示 5」、重複の NOTE 0）。
    - 閉じた時点の確認（leader）: レビュアーは指摘なし。

## 公開に向けて: AI と論文を書く人向けの実験的な道具（0.x）

使い手を絞って 0.x として出す（2026-11-06 に利用者と合意）。汎用性は機能の数ではなく、データの形と作法が中立であることで満たす。毎週使わない機能は作らない。
公開の段階で約束するのは「データの形」と「保証の文」の二つだけで、機能は約束しない。出力の文と欄の名前は、使う人がローカライズや調整をする前提とする（翻訳の仕組みは作らない）。
重要な文書（README・SPEC・作法の文書・始め方の案内）は英語にしてから公開する。

順の案: 保証の約束を決める（C18・C16、続いて C20）→ データの形を固める（C27）→ 他人のデータで壊れる穴（C21〜C26）→ ライセンス（C28）→ ベンダーに縛られない形（C29）→ 写さずに指す（C30）→ 始め方の案内（C31）→ 英語の文書（C32）。

- [x] C27 データの形を正本として固め、版の方針を書き換える (2026-11-07、SPEC §11 に固める範囲と変えるときの手順を書き、SPEC と実装を試験で突き合わせる)
  - 決めたこと（2026-11-07、利用者）: 固める範囲は人と他の道具が読み書きするもの（抜き書きと引用の書く欄・記録の欄、指紋、判断ファイル、原本での確認の依頼、判定の台帳、マニフェスト）。導く欄の文言、作業票・下書き・候補、出力の文は外す。変えるときは副版を上げ、移し方を書き、古い形は次の副版まで読む。
  - 確かめた記録（2026-11-07）:
    - SPEC.md §11 を §11.1 約束する範囲、§11.2 変えるときの手順、§11.3 版の履歴に分けた。§11.1 は決めた範囲と外すもの（上に挙げないほかのファイル、§6.4 の測定の組と §7 の記録も固めない）。§11.2 は副版を上げる・状態が変わるものは移し方を書く・欄の名前と形式名の番号を変えたら前のものを次の副版まで読む。前の「形を変えたら番号を上げ、古い番号は断る」の行は消し、固めない形式は「番号を上げる。前の番号を読み続けるとは約束しない」とした。0.4.0 の項に、この版から §11.1 と §11.2 に従うと足した。冒頭の形式の版の行も §11 を指す形に直した。
    - SPEC.md §10: 固める欄のうち表に無かった `対象` と記録の欄 6 つ（承認時の指紋・本文・根拠、差し戻し時の指紋・根拠、要約の確認時の指紋）の英語の別名を表に足した（実装の FIELD_ALIASES にはもとからある）。導く欄の対応は config.py にあり固めないと書いた。
    - README の「何をする道具か」に、約束はデータの形と保証の文の二つで、コマンドと機能は約束しないと書いた。C18 で足した model の承認の一行が「そのため『検証ツール』とは呼ばない」の前に割り込んでいたので後ろへ移した。
    - 実装は変えていない。今の形式名はすべて `/1` なので、「前の番号も読む」に当たる形式はまだ無い。
    - 試験: tests/test_spec.py を足した。確かめる範囲は、SPEC §2.1 と §3.1 の書く欄の表と §2.3・§3.3 の記録の欄の名前（RECORD_FIELDS と一致）、§2.1 の必須の欄（EXC_REQUIRED と順も一致）、値の語彙（強さ・原文との差・種類）、§10 の別名の対がすべて FIELD_ALIASES と一致し、固める欄（書く欄・記録の欄・対象）がすべて §10 にあること、値の別名、SPEC と実装（cite_bridge と templates と bridge.py）の形式名の集合が一致すること、一時フォルダの一式で道具が書いた原本での確認の依頼（頭と items の鍵）と答えの例（判断ファイルの鍵と source_checks の鍵）の鍵が §5.1・§5 にあること、マニフェストの頭と tool の鍵が §8 にあり version が TOOL_VERSION と §8 の例に合うこと。判定の台帳の欄（§6.4）と判断ファイルの decisions・candidates・confirms の欄は、この試験では見ていない（読み手の規則は既存の試験が見る）。`python -m pytest -q tests`: 170 passed（前は 163）。
    - SKILL.md の試験の説明に test_spec.py の一文を足した。
    - 実データでの確認は、コードを変えていないので走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C28 ライセンスを置く（MIT） (2026-11-06、agent-hub と同じ MIT の LICENSE、README に節)
  - 確かめた記録（2026-11-06）:
    - `LICENSE`: agent-hub の `LICENSE` と `cmp` で同一（21 行、MIT の標準の全文、著作権の行 `Copyright (c) 2026 Hiatama Workshop`）。
    - README: 末尾に「ライセンス」の節（MIT であることと `LICENSE` へのリンク）。
    - 試験: `python -m pytest -q tests` が 150 passed。
    - 閉じた時点の確認（leader）: レビューは指摘なし（no findings）。
- [x] C29 特定のエージェントに縛られない置き場所と作法 (2026-11-07、既定の置き場所を tools/cite-bridge/ にし、hook は前の既定も探す)
  - 決めたこと（2026-11-07、利用者）: 既定の置き場所は `tools/cite-bridge/`（submodule のまま）。hook は新しい既定に無ければ前の既定 `.claude/skills/cite-bridge/` も探す。作法の文書は SKILL.md の名前と頭の name/description を残し、本文から特定のエージェントの前提を外す。
  - 確かめた記録（2026-11-07）:
    - hooks/pre-commit: `CITE_BRIDGE` があればそれ、無ければ `tools/cite-bridge/bridge.py`、そこに無ければ `.claude/skills/cite-bridge/bridge.py` を使う。どれも無ければ、既定の `tools/cite-bridge/bridge.py` の名前で「無いので検査を飛ばした」と出して exit 0（前と同じくコミットは止めない）。改行は LF のまま。
    - SKILL.md: 置き場所の段を `tools/cite-bridge/` に直し、別の場所ではパスを読み替えて `CITE_BRIDGE` を使うこと、この文書は普通の Markdown で、頭の name と description は skill として置くとき（例 `.claude/skills/cite-bridge/`）の入口で置き方の一つであることを書いた。コマンド例 29 行と試験の実行の例を `tools/cite-bridge/` にした。hook の節の既定値の説明を hook の探し方に合わせた。
    - README の文書の表の SKILL.md の行から「Claude Code のスキルとしての入口を兼ねる」を外し、普通の Markdown で、頭は skill として置くときの入口と書いた。tests/test_bridge.py の docstring の実行の例も直した。
    - 残した `.claude/skills/cite-bridge/` は、前の既定として明示した箇所（SKILL.md の 2 か所、hook）だけ。SKILL.md と SPEC.md の例の記入者の名前 `Claude` は欄の値の例で、エージェントの機能の前提ではないので変えていない。
    - 試験: tests/test_bridge.py の test_hook_finds_the_tool（sh があるとき。どこにも無ければ既定の名前で警告して exit 0、前の既定だけなら前の既定、両方あれば tools/cite-bridge、CITE_BRIDGE があればそれ。偽の bridge.py で確かめる）。前の hook では「両方ある」で落ちる。`python -m pytest -q tests`: 171 passed（前は 170）。
    - 原稿のリポジトリは `.claude/skills/cite-bridge` に submodule を置き、pre-commit の hook は入れていない（読むだけで確かめた）。hook を入れても前の既定を探すので、そのまま動く。道具の本体は変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C30 使う側の指示ファイルには、写さずに指す短いブロックだけを置かせる (2026-11-07、README に「AI に使わせるとき」の節と写すブロックを置いた)
  - 決めたこと（2026-11-07、利用者）: ブロックの文面は README の節に置く。置き先は AGENTS.md・CLAUDE.md・GEMINI.md などを例として並べ、使う人が選ぶ（特定のものを勧めない）。
  - 確かめた記録（2026-11-07）:
    - README の「最小の使い方」の後に「AI に使わせるとき」の節を足した。作法の文書は写さずに指す理由（版が進むと写しがずれる）、置き先の例（AGENTS.md、CLAUDE.md、GEMINI.md など）と選ぶのは使う人であること、パスは既定の置き場所と設定のものなので替えていれば読み替えることを書き、写すブロックを一つ置いた。
    - ブロックは三行だけ: 読む文書（tools/cite-bridge/SKILL.md、形は SPEC.md）、確かめるコマンド（derive と check、提出前は check --strict）、正本（設定 bridge/bridge.toml が指す抜き書きと引用のファイル。`@` の行は手で直さない）。パスは C29 の `tools/cite-bridge/`。
    - 試験: tests/test_spec.py の ReadmeBlockTest.test_paths_and_commands_exist（README のブロックから、指す md が SKILL.md と SPEC.md で道具にあること、三つのコマンド（derive、check、check --strict）が `--help` で exit 0 になること、箇条が三つだけであること）。`python -m pytest -q tests`: 172 passed（前は 171）。
    - 道具の本体は変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C31 一件の引用を最初から最後まで通す始め方の案内と、準備の確認の手順 (2026-11-07、docs/getting-started.md と examples/first-citation/ を置き、試験が案内のとおりに通す)
  - 決めたこと（2026-11-07、利用者）: 案内は別の一本 `docs/getting-started.md` にし、README の「最小の使い方」から指す。例の一式を `examples/first-citation/` に同梱する（自作の短い文で作る。PDF は使わず、抽出テキストを同梱する）。
  - 確かめた記録（2026-11-07）:
    - examples/first-citation/: 設定（承認者の一覧に human の hanako）、書誌（keyline、key は tanaka2024）、架空の短い英語の研究の抽出テキスト（2 頁）、印の無い出典の括弧が一つある日本語の原稿、見出しと 対象 だけの引用のファイル。.gitattributes に `examples/** text eol=lf` を足し、Windows の clone でも LF のままにした。
    - docs/getting-started.md: 0 置く（submodule と写す sh の例、写したものの表）、1 準備の確認（`grade` と `check`。どちらも読むだけで、期待する出力つき）、2 抽出（PDF があれば extract。例では飛ばす）、3 抜き書き、4 引用と印、5 derive と check と check --strict（終了コード 1）、6 承認（review c001、confirm、approve。ふだんは review --html と apply だと書いた）、7 check --strict（終了コード 0）。コマンドの塊には、どれも期待する出力と終了コードを書いた。
    - README の「最小の使い方」の頭と文書の表、CLAUDE.md の地図から案内を指す。
    - 試験: tests/test_getting_started.py。一時フォルダに道具（tools/cite-bridge/）と例の一式を写し、案内を上から読んで、ファイルの塊を書き、期待する出力つきのコマンド 9 本を走らせて、終了コードと期待する行を確かめる。bridge.py を打つ sh の塊がすべて期待する出力を持つこと、0 の表が例の一式のファイルをすべて挙げることも見る。最初の版の案内は要約の確認の集計を「確認済 1」と書いていて、試験が実際の「hanako 1」との違いを見つけた（直した）。0 の置く段（git submodule と cp）は試験で走らせていない。`python -m pytest -q tests`: 174 passed（前は 172）。
    - 見つけた小さな崩れ（直していない）: 抜き書きが 0 件のとき、check が「INFO  抜き書きの要約の確認: 」と後ろが空の行を出す。
    - 道具の本体は変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C32 重要な文書を英語にする (2026-11-07、4 本の英語の版を *.en.md に置き、日本語の版と試験で突き合わせる)
  - 決めたこと（2026-11-07、利用者）: 英語にするのは README・SPEC・SKILL・始め方の案内の 4 本。日本語を正本とし、英語の版は訳として同じフォルダの `*.en.md` に置く（今のファイルの名前・試験・リンクは変えない）。両方の頭に正本と相手へのリンクを書く。README に言語の短い節を置く。英語の案内は同じ例の一式（日本語の欄名）を使い、説明だけを英語にする。
  - 確かめた記録（2026-11-07）:
    - README.en.md・SPEC.en.md・SKILL.en.md・docs/getting-started.en.md を足した。英語の版の頭に「Japanese original: …。the Japanese version is authoritative」、日本語の版の頭に「English: …（正本はこの日本語の版で、英語の版は訳である）」を置いた。
    - 訳し方: 欄の名前と値は、正の日本語に英語の別名を括弧で添えた（例 逐語 (verbatim)）。道具が読み書きする JSON・設定の例・期待する出力・抜き書きと引用の例は日本語のまま写し、括弧で英語の意味を添えた。SKILL.en.md は頭の name と description も英語にし、skill として使うときは SKILL.md の代わりに置けると書いた。設計書 docs/design-0.3.0.md は訳していない（日本語だけと書いた）。
    - README（両方の版）に「言語」の節を置いた: 文書の正本は日本語、出力の文はいまは日本語だけで翻訳の仕組みは持たない、替えたい人は cite_bridge/ の中の文を直す（出力の文は §11.1 の約束の外で、場所と文言は変わりうる）、欄の名前と値は英語の別名で書け、導く欄の名前は `[output] language = "en"` で英語になる、英語の原稿は sentence_end を替える。README の文書の表の後に英語の版があることを書いた。
    - README.en.md の「Using it with an AI agent」の写すブロックは、正本の SKILL.md と SPEC.md を指す（日本語のまま AI が読む。英語の版を指したければ替えてよいと書いた）。
    - 英語の案内は、期待する出力を道具が出す日本語のまま載せ、各塊の後に英語の意味を添えた。英語の別名でも書けると冒頭に書いた。
    - CLAUDE.md の地図に、英語の版は訳で、日本語の版を直したら英語の版も直すと書いた。SKILL.md の試験の説明に test_getting_started.py と test_translations.py を足した。
    - 試験: tests/test_translations.py（4 組で、頭が正本と相手へのリンクを持つ、日本語の版の欧字だけのインラインのコードがすべて英語の版にある、コードの中のコマンドの名前とオプションの集まりが同じ、json・text・sh の囲みの塊が同じ、地の文の相対のリンクが実在する）。tests/test_getting_started.py は英語の案内も同じように通し、日本語の案内と同じファイルの中身・コマンド・期待する出力を持つことを見る。tests/test_spec.py の README のブロックの試験は英語の README にも当て、コマンドが日本語のブロックと同じことを見る。オプションを一つ消す、パスのコードを外す、の食い違いを試験が拾うことを確かめた（文書は変えずに、その場の文字列で）。`python -m pytest -q tests`: 181 passed（前は 174）。
    - 訳の文が正しいかは試験で見ていない（見るのはコマンド・オプション・コード・リンク・塊）。
    - 道具の本体は変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C33 model の承認の理由と根拠を、人が閲覧できるようにする（公開の条件ではない） (2026-11-08、review の JSON の model_approval から md の節と承認の HTML の点線の枠に出す)
  - 決めたこと（2026-11-08、利用者）: 見せる場所は review の md と承認の HTML の両方で、review の JSON の引用に欄を一つ（`model_approval`）足して、そこから出す。見せる中身は、承認した者と日付、承認の理由、承認したときの本文と根拠が今と合うか（根拠は指紋しか残らないので合うかだけ）、本文が変わっていれば `@承認時の本文`。出すのは model の承認（承認者の一覧で model の者の承認と、書き手と同じモデルの承認）だけで、本文が変わって要再確認になったものも含む。新しい記録の欄は足さない。review の JSON は固める範囲の外（§11.1）なので、C27 との順の問題は無い。
  - 確かめた記録（2026-11-08）:
    - cite_bridge/review.py に model_approval_of を足した。`承認` の先頭の者が、書き手と同じモデル（self_check_problem）か一覧で model（model_approval_problem）なら、`{by, date, note, why, text, evidence, approved_text}` を返す。text と evidence は approval_state と同じに記録の指紋で比べ「合う／変わった」（根拠の記録が無い古い承認は evidence が「記録が無い」）、approved_text は本文が変わったときだけ `@承認時の本文`。ほかの承認と未承認・差し戻しは None。状態の決め方（approval_state・uncounted_approval）は変えていない。
    - md: 本文の後に「### model の承認（承認済には数えない。人の承認の材料）」の節（承認・数えない理由・承認の理由・承認したときの本文・承認したときの根拠）。本文が違えば承認したときの本文を引用の形で並べる。この節を出すときは、引用の欄の並びから `承認` と `承認の理由` を外して重ねない。
    - 承認の HTML: 本文の後に、AI が出したものの点線の枠（既存の `.ai`、class に `mappr`）で同じ並びを出す。承認したときの本文は blockquote。この枠を出すときは、カードの下の欄の並びから `承認の理由` を外す。ひな形（review.html・review.js）は変えていない。
    - SPEC.md §3.2 に、数えない承認は人の承認の材料として何を見せるかと、`model_approval` の欄の名前を書いた。SKILL.md の承認者の一覧の段に、そこで model の承認の理由と合うかが見えること、承認の理由は人が読んで判断できるように書くことを足した。英語の版（SPEC.en.md・SKILL.en.md）も同じに直した。
    - 版は上げていない（固める範囲のデータは変わらず、review の JSON に欄を足しただけ）。
    - 試験: tests/test_bridge.py の test_model_approval_record_is_shown（model が理由つきで承認すると、JSON の model_approval が者・理由・数えない理由・合う・合う、md に節と並び、理由は一度だけ、HTML に点線の枠と理由。本文を直すと要再確認で text が変わった、approved_text が前の文、md に「今と違う」と前の文、HTML に「今と違う」。人が承認すると model_approval は None で、md に節が出ない）。`python -m pytest -q tests`: 186 passed（前は 185）。
    - 実データでの確認（読むだけ）: check は exit 1 で、ERROR は許してある「ms_dictate_word_web#e3: 導く欄が古い」だけ、NOTE 35、承認済 23。grade・coverage・classify --list・review --source-checks -o（一時フォルダ）が exit 0。review --json -o と review --html -o（一時フォルダ）が exit 0 で、既定の確認待ち 13 件に model_approval の付く引用は無い（原稿に model の承認は無い）。原稿のリポジトリの git status は空のまま。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C34 model の承認の引用を、review の確認待ちに出す (2026-11-07、review と承認の HTML も check と同じに数え、未承認として既定の確認待ちに出す。0.4.1)
  - 決めたこと（2026-11-07、利用者）: 数えない承認（承認者の一覧で model の者の承認、書き手と同じモデルの承認）の引用は、review の JSON・md・承認の HTML で `state` を「未承認」にし、`state_detail` に「承認を数えない（<check と同じ理由>）」を入れる。新しい状態の値は足さない。review の JSON は固める範囲に入れず、SPEC §3.2 に一文書く。版を 0.4.1 に上げる。
  - 確かめた記録（2026-11-07）:
    - cite_bridge/manuscript.py に uncounted_approval（approval_state が承認済とした承認を数えない理由。書き手と同じモデル §5.8、次に model の承認 §3.2）を足し、check と review が共通に使う。check の NOTE の文と数え方は前と同じ。review は数えない承認の引用を未承認にし、補足に理由を入れるので、needs_review が確認待ちとし、md（「## c001　未承認（承認を数えない（…））」）・JSON・承認の HTML（data-done="0"、状態の横に補足）の既定に出る。
    - 外の表示 md2docx の review_html.py（原稿のリポジトリにある。読むだけで確かめた）は state の値ごとに印の重さを決め、集計を 5 つの状態の並びで出す。「未承認」なので直さずに動き、集計にも入る。
    - SPEC.md と SPEC.en.md: 版を 0.4.1 に（冒頭と §8 の例）。§3.2 に review と承認の HTML も check と同じに数えると書いた。§11.3 に 0.4.1 の項（欄・形式名・指紋・ファイルの状態は変わらず、移行の手順は要らない。外の表示には未承認として渡る）を足し、0.4.0 の移行の手順 2 の回り道に「0.4.1 からは既定の確認待ちに未承認として出る」と書き足した。SKILL.md と SKILL.en.md の承認者の一覧の段に、review と承認の HTML も同じに数えると足した。config.py の TOOL_VERSION を 0.4.1 にした。
    - C31 で見つけた崩れも直した: 抜き書きが 0 件のとき、check は後ろの空いた「抜き書きの要約の確認: 」の行を出さない。
    - 試験: tests/test_bridge.py の test_model_approval_is_pending_in_review（model だけの承認で、review --json の既定に c001 が未承認と理由つきで出る、md の見出しに理由が出る、承認の HTML のカードが data-done="0" で補足が出る、人が承認すると既定から外れ --all で承認済になる）と test_check_has_no_empty_summary_line。`python -m pytest -q tests`: 183 passed（前は 181）。
    - 実データでの確認（読むだけ）: check は exit 1 で、ERROR は許してある「ms_dictate_word_web#e3: 導く欄が古い」だけ、NOTE 35、承認済 23、「承認を数えない」0（原稿に model の承認は無い）。grade・coverage・classify --list・review --source-checks -o（一時フォルダ）が exit 0。review --json -o（一時フォルダ）の既定の確認待ちは 13 件で、数えない承認の引用は無い。原稿のリポジトリの git status は空のまま。
    - 書き手と同じモデルの承認は approve が断るので、review の試験は model の承認だけで見た（書き手と同じモデルの理由は check の既存の試験が見る）。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。
- [x] C35 公開の前に、レビューを受けずに閉じた変更をまとめてレビューする (2026-11-08、/code-review を 2 回かけ、不具合 6 件を直し、--citations の文書を実際に合わせた)
  - 決めたこと（2026-11-08、利用者）: 範囲は 17 項目の差分ではなく、道具の今のコード全体（`cite_bridge/`・`bridge.py`・`hooks/`）。17 項目は互いに触れ合っているので、全体のほうが漏れにくい。やり方はこのセッションの /code-review。指摘の直しもこの項目に含める。
  - 決めたこと（2026-11-08、利用者。レビューの指摘を見て）:
    - 既に決めたことに合わせて直す 5 件: 抜き書きの ID が重なるときは要約の確認と原本での確認を書かずに断る（C15 の引用のブロックと同じ）。`@承認時の本文` は改行を空白にして一行で書く。承認者の一覧の種類は same_name で引く（C20）。承認時の指紋が無い model の承認は、本文を「記録が無い」と見せる。候補の受け入れで承認か要約の確認が書けなかったら、失敗として返す。
    - 今数えている人の承認（本文も根拠も今と合う）がある引用には、model の者の承認を書かずに断る。要再確認・差し戻し・未承認の引用には今のまま書ける。差し戻しは変えない。
    - `--citations` は文書を実際に合わせる。替わるのは引用のファイルと、明示していない 4 つの記録だけ。抜き書き（要約の確認と原本での確認を含む）とチェックポイントは元のものを使い、候補を受け入れたときの印は引用のファイルの `対象` が指す原稿に書く。写しで試すときは原稿も写して `対象` を写しに向ける。コードは変えない。
    - 整理の指摘は、model の承認を数えない理由を決める処理の二重（review の model_approval_of と manuscript の uncounted_approval）だけを一つにする。ほかは直さない（下の一覧に理由）。
  - 確かめた記録（2026-11-08）:
    - レビューは /code-review（high）を 2 回。1 回目は `cite_bridge/`・`bridge.py`・`hooks/` の全体を指したが、直近の C14・C33・C34 が中心になった。2 回目は、コードを変えた C11・C12・C13・C15・C18・C20 のコミットが触れたファイル（approve・apply・check・manuscript・derive・config・review.js）を指した。C29 は hooks/ で 1 回目に入る。C16・C17・C27・C30〜C32 は文書と試験だけ。指摘はどれもコードを読んで確かめた。
    - 指摘の一覧:
      1. 直した: 承認者の一覧で model の者が承認すると、人の承認の行が消えた（approve.py の write_approval）。今数えている人の承認がある引用には断る。
      2. 直した: 抜き書きの ID が重なると、要約の確認と原本での確認が先のブロックに入り、後のブロックの同じ記録の行が黙って消えた（write_confirm・write_source_check）。重なりがあれば断る。
      3. 直した: `paragraph = "blank"` で二行にまたがる文が、改行のまま `@承認時の本文` に書かれ、ブロックが壊れた（sentence_at は二つ以上の空白だけを詰める）。記録は空白を詰めて一行にする。指紋は前と同じ文から計る。
      4. 直した: 承認者の一覧の種類を名前でそのまま引いていたので、手で書いた `claude` は一覧の `Claude`（model）に当たらず承認済に数えた。manuscript.py に approver_kind を足し、same_name で引く。self_check_problem と model_approval_problem が使う。一覧に有るかの検査（approver_problem、check の「一覧に無い」）は前のまま名前でそのまま比べる。
      5. 直した: 承認時の指紋が無い model の承認を、review が本文「今と違う」と出した。「記録が無い（承認時の指紋が無い）」と出す。状態（要再確認）は前と同じ。
      6. 直した: 候補の受け入れで、承認と要約の確認の書き込みの失敗を捨てていた（propose.py の apply_candidate）。ブロックと印を書いた後なので候補は受け入れ済みにし、apply は失敗として数える（終了コード 1）。
      7. 文書を合わせた: `--citations` は、抜き書き（要約の確認と原本での確認）・チェックポイント・候補の印の原稿を替えない。SPEC §9 の「写しで試した記録が元の記録に入らない」は 4 つの記録に限り、替わらないものと、写しで試すときは原稿も写して `対象` を向けることを書いた。README・SKILL と英語の版も同じに。
      8. 直した（整理）: model の承認を数えない理由を、review の model_approval_of と uncounted_approval が別に決めていた。manuscript.py の uncounted_reason に寄せた。
      9. 直さない: review_data が同じ文の指紋を二度計る（結果は同じで、小さな無駄だけ）。
      10. 直さない: hooks/pre-commit の既定のパスが二行にある（test_hook_finds_the_tool が既定の名前を見る）。
      11. 直さない: 同じ引用の ID のブロックが二つあると、mark_keys は後のブロックの key を使う（ID の重複は check の NOTE で `--strict` が止まり、重複を直せば消える）。
      12. 直さない: derive の human_check_reasons の quote の既定が空で、渡さないと「逐語が短い」になる（今の呼び手はどちらも渡す）。
      13. 直さない: write_remark と write_approval が引用のファイルと抜き書きを読み直す（速さだけ）。
    - 差し戻しは model の者でも今のまま書ける（1 は承認だけ）。
    - SPEC §3.2 に 1 と 4 を書き、SKILL の承認者の一覧の段に 1 を足した（英語の版も）。版は上げていない（固める範囲のデータと形式は変わらない）。
    - 試験: tests/test_bridge.py に test_model_approval_does_not_replace_counted_human_approval（1）、test_confirm_refuses_duplicate_excerpt_id（2）、test_approver_kind_ignores_case（4）、test_model_approval_without_fingerprint_says_no_record（5）、test_candidate_accept_reports_failed_record（6。重なった抜き書きで要約の確認を断らせる）を足し、test_latex_cite_with_id_comment に 3 を足した。コードの直しを外すと 6 つとも落ちる。`python -m pytest -q tests`: 191 passed（前は 186）。
    - 実データでの確認（読むだけ）: check は exit 0、ERROR 0、NOTE 36、承認済 22 / 要再確認 1（c008 の本文が承認の後に変わった。直す前のコードでも同じ数）。grade・coverage・classify --list・review --source-checks -o・review --json -o・review --html -o（一時フォルダ）が exit 0。原稿のリポジトリの git status は前後とも空。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。直しの差分はレビューを受けていない。利用者の指示で閉じた。
- [-] C36 公開するリポジトリに残す開発の記録を決める (却下 2026-11-08、台帳の記録はそのまま残すと利用者が決めた。原稿での確認の件数と ID だけで、どのみち git の履歴に残る)
- [x] C38 README を、何のための道具かがわかる短い入口にする (2026-11-08、249 行を 128 行にし、分類器と開発の段を docs/ の 2 本に移し、例を置いた)
  - 背景: README は 249 行で、目的の段（約 34 行）の後に、使い方の手引き、原本での確認の細かい規則、分類器（約 98 行。任意の機能）、実装の構成が積み重なり、版の経緯（「0.2.0 までの…」）、測った結果、試した pymupdf の版などの実装の記録も混じる（2026-11-08、利用者と読んだ）。項目を閉じるたびに該当の段へ書き足してきたため。公開すると最初に読まれる。
  - 決めたこと（2026-11-08、利用者）: 各文書はコンパクトで目的がはっきりしていること。役割は 5 つに分ける。README は何のため・誰向け・短い例・始め方・限界・文書の地図。始め方の案内（docs/getting-started.md）は今のまま。SKILL は使う AI の作法とコマンド（C39）。SPEC はデータの形だけ（C40）。新しく docs/classifier.md（分類器の使い方と文面の測り方）と docs/development.md（実装の構成、試験、設計書と台帳への案内。道具に手を入れる人向け）を置く。README に、原稿の一文と印・抜き書きのブロック・引用のブロック・本文を直すと要再確認に戻ることの短い例を置く（examples/first-citation/ から取る）。新しい 2 本にも英語の版を置く。順は C38 → C39 → C40 → C37。
  - 確かめた記録（2026-11-08）:
    - README は 249 行から 128 行に（英語の版は 131 行）。段は 何をする道具か・例・始め方・AI に使わせるとき・限界・文書・動かすのに要るもの・言語・ライセンス。「何をする道具か」の見出しは SPEC §11 が名前で指すので変えていない。128 行のうち、例と写すブロックのコードの塊が約 35 行。
    - 例: 原稿の一文と印、抜き書きの e1、引用の c001（案内の 3 と 4 の中身の一部）と、承認の後に本文を直したときの check の行「c001: 承認の後に本文が変わった。要再確認」。英語の版は塊を日本語のまま置き、地の文で欄の意味を添えた。
    - 移した先: 分類器の段は docs/classifier.md（設定・既定の型・型を足す・文面を測る・提供元を足す）。「それはまだ実装していない」は「承認の状態を下げる動作は持たない」に、`cite.strength` の測った結果は一文にした。実装の構成と試験の走らせ方（確かめた pymupdf の版を含む）、文書を直すときの決まり、設計書と台帳への案内は docs/development.md。原本での確認の段（委ねる決まりを含む）は SKILL の「要ヒューマンチェック」に同じ文があるので README から外し、限界の段から指す。構成の表、`--citations` の段、`extract --header-only`・`propose --key`・`--checkable` は SKILL にあるので外した。承認者の一覧で model の者の承認を数えない一行も SKILL にあるので外した。
    - 指し先を直した: SKILL の分類器のコマンドの注と委ねる決まりの見出し（README を指していた）、始め方の案内の「次に読むもの」、CLAUDE.md の地図（英語の版も）。
    - 試験: tests/test_getting_started.py の test_readme_example_matches_the_example_set（案内を最後まで通し、README と README.en の例の三つの塊が案内で作るファイルの中身にあること、本文を直すと check --strict が 1 で、例の text の行が出ること）。tests/test_translations.py の組に classifier と development を足した。`python -m pytest -q tests`: 192 passed（前は 191）。
    - 道具の本体は変えていないので、実データでの確認は走らせていない。
    - 完了条件の「100 行前後」は 128 行で、利用者がこのままでよいとした（例と写すブロックのコードの塊が約 35 行）。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。利用者の指示で閉じた。
- [x] C39 SKILL を、使う AI の作法とコマンドだけにする (2026-11-08、315 行を 275 行にし、試験の段と仕組みの説明を外し、SPEC と重なる段は指すだけにした)
  - 背景: SKILL は 315 行。道具に手を入れる人向けの「試験」の段や、README と同じ文の段（原本での確認を委ねる決まり）がある。何を外すかは、読んでからこの項目で利用者に訊く（2026-11-08、利用者）。
  - 決めたこと（2026-11-08、利用者。SKILL を読んで）: 道具の仕組みの説明と設計の理由（照合の段階の定義、頁の数え方、snapshot が拾う見出しと alt、網羅の印の三段の配り方、pdftotext を使わない理由など）は docs/development.md の「仕組みの覚え書き」に短く移し、使う人に効く事実はその規則の一行に残す。「まだ決めていない」は消す。SPEC と同じことを書いた段（承認の状態、model の承認を数えない規則の詳細、下書きの JSON の形、マニフェストの中身）は、SKILL に守ることを一行で書いて SPEC の節を指す。md2docx の行は、利用者の原稿の側の道具なので（CLAUDE.md の 7）、外の表示一般の言い方に替え、cite_bridge/review.py の docstring も同じにする。試験の段の一覧は捨てる（試験の名前と docstring が正で、development.md に走らせ方と文書の試験がある）。
  - 確かめた記録（2026-11-08）:
    - 段の並びを 保証と持ち主・書く欄と導く欄・要ヒューマンチェック・確認と承認・印の無い出典・hook・設定・コマンド・AI が守ること にした（「確認と承認」「印の無い出典」は、コマンドの後に並んでいた箇条を分けた見出し）。英語の版も同じ。
    - 外したもの: 試験の段（一覧は捨てた。走らせ方と文書の試験は docs/development.md にある）、設計書への一行（development.md にある）、「0.2.0 までの自由文の記録は有効でない」（SPEC §11.3 の範囲）、「サーバで判断を受ける形にするかは、まだ決めていない」、承認の HTML のカードの欄の並び、マニフェストの中身の列挙（SPEC §8 を指す）、下書きの JSON の要素の列挙（SPEC §6.2 を指す）、承認の五つの状態の列挙（SPEC §3.2 を指す）、model の承認を数えない規則の詳細（守ることの一行と SPEC §3.2）。
    - docs/development.md と英語の版に「仕組みの覚え書き」を足し、照合の範囲と段階、頁の数え方、pymupdf を使う理由、見出しの検出、頭書きと空行、snapshot が拾う見出しと alt と --rebuild、網羅の印の三段、作業票の句と key の候補の推し方を移した。
    - 使う人に効く事実は規則の一行に残した: 「含む文」を見て要約と言っていないことを書く（書く欄の段）、節が誤ったら抽出テキストの見出しを確かめる、snapshot の保存先、OCR のテキストの置き方、網羅は出典ごとで頁だけ・同書は繰り返し。
    - md2docx の行は「外の表示（差分のレビューなど）は review --json を読んで、本文の印に状態を出せる。依存は表示 → bridge の一方向」に替え、既定の名前 cite_review.html の話は外した。cite_bridge/review.py の docstring も「外の表示（差分のレビュー等）」にした（動きは変えていない）。
    - `python -m pytest -q tests`: 192 passed。道具の動きは変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。利用者の指示（commit and continue）で閉じた。
- [x] C40 SPEC を、データの形だけにする (2026-11-08、使い方・画面・設計の理由の文を外し、分類器のアダプタの契約と鍵の読み方を docs/classifier.md へ移した)
  - 背景: SPEC は 512 行で、データの形の正本。使い方や設計の理由の文が混じる。何を外すかは、読んでからこの項目で利用者に訊く（2026-11-08、利用者）。固める範囲（§11.1）の欄と形式は変えない。
  - 決めたこと（2026-11-08、利用者。SPEC を読んで）: 使い方・画面・設計の理由の文は外す（SKILL か docs/classifier.md に同じことがあり、無いものは移す）。データの定義（数え方、欄の意味、review の JSON の model_approval の欄）は残す。§6.4 のアダプタの契約と鍵を読む順は docs/classifier.md へ移す。移行の手順（0.4.0・0.3.0）は §11.2 が §11.3 に書くと決めているので SPEC に残す。
  - 確かめた記録（2026-11-08）:
    - SPEC は 512 行から 498 行。もともとデータの形に絞れていたので、減りは小さい。
    - 外した文: 冒頭の設計書への指し先、§2.4.1 の `extract --header-only` が飛ばす場合と `--force` との組（コマンドの振る舞い。道具が理由を出す）、§3.2 の model の承認を md の節と HTML の点線の枠で見せることと、人の承認を model の承認で書き換えないこと（SKILL の確認と承認の段にある）、§4.1 の人の読みを独立の欄とする理由、§9 の「写しで試したこの 4 つの記録が元のものに入らない」と「写しで試すときは原稿も写す」（SKILL の設定の段にある）。
    - §3.2 の model の承認の見せ方は、review の JSON の `model_approval` の欄の定義に書き直した（`{by, date, note, why, text, evidence, approved_text}`、text と evidence は 合う / 変わった / 記録が無い、数える承認と未承認・差し戻しでは null）。
    - §6.4 の「アダプタの契約」と鍵を読む順を docs/classifier.md の「提供元を足す」と「設定」へ移し、§6.4 の末尾と §9 の表の classifier の行から指す。分類器の文書の前の設定の段落は環境変数の順が SPEC と逆（JEV_API_KEY が先）に書いてあったので、SPEC の順（TYPESAFE_API_KEY が先。実装の jev_key と同じ）にそろえた。
    - 欄・指紋・形式の表は変えていない。tests/test_spec.py は通る。英語の版（SPEC.en.md、docs/classifier.en.md）も同じに直した。`python -m pytest -q tests`: 192 passed。
    - 道具の動きは変えていないので、実データでの確認は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで実装した。レビューは受けていない。利用者の指示（commit and continue）で閉じた。
- [x] C37 実験的な 0.x として公開する (2026-11-08、v0.4.2 を付けて公開し、ログインせずに clone して始め方の案内を通した)
  - 背景: GitHub のリポジトリ hiatamaworkshop/cite-bridge は今 PRIVATE（2026-11-08、gh で確かめた）。始め方の案内の「0. 置く」は公開のリポジトリを submodule にするので、公開するまで他人は通せず、試験でも走らせていない（C31）。「公開に向けて」の段で「使い手を絞った 0.x の実験的な道具」と決めたが、README にその一文は無い。タグは一つも無い。
  - 決めたこと（2026-11-08、利用者）: 版は 0.4.1 のままで（0.4.1 からデータの形は変わっていない）、タグは `v0.4.1`。その後、C35 で承認者の一覧の種類の引き方（数え方）を直したので、config.py の「数え方の直しでも上げる」に従い 0.4.2 に上げ、タグは `v0.4.2` にすると決め直した（同じ日、利用者）。可視性は利用者が GitHub の設定で切り替える。このセッションは切り替える前の準備（README の一文、タグ）と、切り替えた後の確かめ（clone と案内）をする。README の一文の文面は、書いたものを利用者が差分で確かめる。GitHub の説明（今は日本語だけ）は決めていないので、この項目では触れない。
  - 確かめた記録（2026-11-08）:
    - README と README.en.md の説明の一行の後に、実験的な 0.x で AI と一緒に論文を書く人に向けていること、約束はデータの形と保証の文の二つだけで（「何をする道具か」の段を指す）、コマンドと出力の文は版ごとに変わりうることを書いた。
    - 版を 0.4.2 に上げた: config.py の TOOL_VERSION、SPEC と SPEC.en の冒頭と §8 の例、§11.3 に 0.4.2 の項（一覧の種類の引き方、人の承認を model の承認で書き換えない、`@承認時の本文` は一行。欄・形式名・指紋とファイルの状態は変わらず、移行の手順は要らない）。`python -m pytest -q tests`: 191 passed。
    - C38〜C40 の後、利用者が README の言い方を直し（「道具」を cite-bridge に、錨をアンカーに等）、別の AI の用語チェックを見て、用語の段（文献・原典・原本・出典・抜き書き・引用・本文）を足した。原典と原本は分けたまま定義し、「原本での確認」の欄の名前は変えていない。「錨」は文書・check の出力の文・試験から外した（逐語を拠り所にする意味はアンカー、人の読みが指すものは根拠の抜き書き）。英語の版も同じに直した。タグ `v0.4.2` はこのコミットに付け直した（非公開のうちに force push）。
    - 利用者が GitHub でリポジトリを public に切り替えた。`gh repo view` の visibility は PUBLIC。
    - 資格情報を使わずに（credential.helper を空、GH_TOKEN を外す）`git clone https://github.com/hiatamaworkshop/cite-bridge.git` ができ、main の先頭 080c0e6 にタグ `v0.4.2` が付いている。raw.githubusercontent.com の README も 200。
    - 新しい一時フォルダを git init し、案内の 0 のとおり公開のリポジトリを `git submodule add` で tools/cite-bridge/ に置き、例の一式を写した。案内の 3・4 のファイルを書き、期待する出力つきのコマンド 9 本（grade、check、derive、check、check --strict（1）、review c001、confirm、approve、check --strict（0））が、日本語と英語の案内のどちらでも期待どおりの終了コードと出力だった。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 0.5.0: AI が承認を主導する運用

引用の承認は、今後は AI が主に行ってよい（2026-11-08 に利用者と合意）。そのかわり、誰が承認したかを記録し、自己参照（書いた AI が自分で承認する）を道具が断ることで、研究として不備のない記録にする。
類似の道具（citefact、RECEIPTS、SemanticCite など）は LLM の判定を出すだけで、承認の記録と承認後の変化の検知を持たない。cite-bridge の違いは「誰の判断かを記録し、崩れたら知らせる」ことにあるので、承認者を AI に広げても、この記録の堅さは保つ。

決めたこと（2026-11-08、利用者）:
- model の承認を承認済に数えるかは、設定で選べるようにする。既定は今のまま human だけ（C42）。
- 書き手と承認者・確認者が独立かは、名前だけでなく系統で見る。承認者の一覧の model に系統を書かせ、書き手と同じ系統の承認・確認は数えない。系統の分からないもの（一覧に系統の無い model、一覧に無い書き手）も数えない（C41）。
- 提出の地点（`checkpoint --by`）は human に限ったままにする。論文の責任者である人が最後に一度名前を出す。マニフェストに承認の内訳を残し、AI の使用の開示に使える形にする（C43）。

順の案: 独立の規則（C41）→ model の承認を数える設定（C42）→ マニフェストの内訳（C43）。C42 と C43 は C41 の系統を使う。

- [x] C41 書き手と承認者・確認者の独立を、承認者の一覧の系統で判定する (2026-11-08、`model:<系統>` を足し、独立の規則を一つの関数にした。0.5.0)
  - 確かめた記録（2026-11-08）:
    - config.py: 承認者の一覧の種類に `model:<系統>` を受け、種類（APPROVERS）と系統（APPROVER_FAMILIES）に分けて持つ。human・model・model:<系統> のほかは止まる。
    - manuscript.py: `self_check_problem`（名前だけ）を `independence_problem(by, writers)` に替えた。model の by は、どの書き手とも名前が違い、自分の系統があり、書き手が一覧にあって model なら系統があり違うときだけ独立。human の書き手とは独立、human の by は問わない。理由の文は「書き手と同じモデル」（前と同じ）、「系統が承認者の一覧に無い」「書き手が承認者の一覧に無い」「同じ系統」。
    - 引用の承認は `citation_writers` で、引用の記入と根拠の抜き書きの記入のすべてと比べる。原本での確認・要約の確認・承認・候補の受け入れ（apply 経由を含む）は書く前に断り、check と review は手で書かれた記録を数えずに理由を出す。ERROR は増やしていない。
    - SPEC §2.1 の条件 3・§3.2・§6.3・§9・§11.3（0.5.0 の項と移行の手順）、SKILL、SPEC.en・SKILL.en を直した。版を 0.5.0 に上げた（TOOL_VERSION、SPEC の冒頭と §8 の例）。
    - 試験: 既存の試験の model の承認者に系統を書き、書き手 `test` を human として載せた（系統の無い model は書けなくなったため）。test_human_check.py に、同じ系統の別名、系統の無い model、一覧に無い書き手（と系統の無い model の書き手）、系統の違う model と human、根拠の書き手との比較、種類の形の六つを足した。`python -m pytest -q tests`: 198 passed。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。原稿の一覧は人（human）だけなので、新しく数えなくなる記録は 0 件。原稿のデータは変わっていない（git status が空）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C42 model の承認を承認済に数えるかを、設定で選べるようにする (2026-11-08、`[approval] count_model` を足し、保証の文を「承認した者の判断による」に替えた。0.5.0)
  - 確かめた記録（2026-11-08）:
    - config.py: `[approval] count_model`（既定 false）を読む。真偽値でなければ止まる。
    - manuscript.py: `model_approval_problem` は count_model が true なら数えない理由を返さない。独立でない model の承認は、C41 の `independence_problem` が今と同じに数えない。種類の見出し `approver_label`（人 / model <系統> / model / 一覧に無い）を足した。
    - check: count_model が true のときだけ、承認済の数に種類の内訳を出す（例「承認済 1（model openai 1）」）。false では出力を変えていない。
    - review: JSON の各引用に `approved_by`（`{by, kind, family}`、承認済でなければ null）を足した。count_model が true のときは、md の見出しと承認の HTML の状態に「（<名前>・<種類>）」を出す。
    - approve: 今数えている人の承認を model の承認で書き換えない規則は、count_model が true でも同じにした（数える model の承認は、別の model の承認で書き換えられる）。
    - 保証の文を、README・SPEC §3.2・SKILL で「承認した者の判断による。承認した者と種類を記録し、書き手と独立でない承認は数えない。既定では人の承認だけを数えるので人の承認が保証する」の意味に替えた。SKILL の作法は、人が承認を委ねた独立な AI も承認と判断ファイルを書けるとした。SPEC §9 に approval の行、§11.3 の 0.5.0 の項に追記。英語の版も同じに直した。
    - 試験: test_human_check.py に、false で model の承認が未承認、true で系統の違う model が承認済（check の内訳、review の JSON と md）、true でも同じ系統は断り数えない、true でも人の承認を書き換えない、真偽値でない設定は止まる、の五つを足した。`python -m pytest -q tests`: 203 passed。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。設定に approval が無いので、出力は C41 の後と同じ（承認済 22 / 要再確認 1 / 未承認 0）。原稿のデータは変わっていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

- [x] C43 マニフェストに承認と確認の内訳を残し、AI の使用の開示に使える形にする (2026-11-08、マニフェストに decided_by を足し、SKILL に開示の段を置いた)
  - 確かめた記録（2026-11-08）:
    - manuscript.py: 独立の判定を `_independence`（コードと文）にまとめ、`independence_code`、`uncounted_code`（model_not_counted を足す）、`approver_key`（human / model:<系統> / model / unlisted）を足した。理由の文は C41・C42 から変えていない。
    - check: `decided_by` を数える。approvals（承認済の承認。重複の印は一度）、source_checks（原本での確認の記録。印に依らない）、summary_checks（要約の確認）ごとに、counted は判断した者の種類ごと、uncounted は理由ごと（same_writer / same_family / no_family / unknown_writer / model_not_counted）。指紋が古いなど、判断した者に依らない理由のものは入れない。
    - checkpoint: マニフェストに `decided_by` を書く。形式名は `/1` のまま。`checkpoint --by` は今と同じに human だけを受け付ける。
    - SPEC §8（例と欄の説明）・§11.3 の 0.5.0 の項、SKILL の「委ねる場合の決まり」の 4 と新しい段「AI の使用の開示」（どの欄をどう読むか、書き方の例）、英語の版を直した。
    - 試験: test_human_check.py に、人・系統の違う model・同じ系統・一覧に無い書き手が混ざる一式で内訳が合うこと（count_model の true と false）と、checkpoint がマニフェストに内訳を書き、model の提出を断ることを足した。`python -m pytest -q tests`: 205 passed。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。check の結果の decided_by は、承認 22 件と要約の確認 34 件がすべて human、原本での確認は 0 件、数えなかったものは無し。checkpoint は書き込むので走らせていない。原稿のデータは変わっていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 0.5.1: 0.5.0 のレビューの直し

0.5.0（v0.4.2..v0.5.0）のコードレビュー（2026-11-10、`/code-review`）で、試験の届かない不具合が二つと、表記の食い違いが一つ見つかった。

決めたこと（2026-11-10、利用者）:
- 一覧に無い確認者の原本での確認は、decided_by の `uncounted` にキー `unlisted` で入れる（counted の `unlisted` と同じ語）。
- decided_by のキーと review の表示の系統は、名前の比べ方（same_name）と同じ規則で正規化し、小文字にそろえる。

- [x] C44 0.5.0 のレビューで見つけた不具合を直す (2026-11-10、review --html の落ち、一覧に無い確認者の内訳、系統の表記を直した。0.5.1)
  - 確かめた記録（2026-11-10）:
    - review.py: approver_label が None（承認者の一覧が無い）なら、md と承認の HTML に名前だけを出す。前は HTML が html.escape(None) で止まり、md に「None」が出た。
    - check.py・manuscript.py: 原本での確認の確認者が一覧に無いかを `source_checker_unlisted` にまとめ、source_check_state と decided_by の集計で同じに使う。一覧に無い確認者の記録を source_checks.uncounted の `unlisted` に数える。
    - manuscript.py: `family_label` を足し、approver_key（decided_by のキー）と approver_label（check と review の見出し）の系統を same_name と同じ規則で正規化して小文字にした。独立の判定と理由の文は変えていない。
    - SPEC §8（counted の系統の書き方と uncounted の unlisted）・§11.3 の 0.5.1 の項と英語の版を直した。版を 0.5.1 に上げた（TOOL_VERSION、SPEC の冒頭と §8 の例）。
    - 試験: test_human_check.py に三つ足した（一覧が無く count_model が true の review の HTML と md、一覧に無い確認者の内訳、大文字と小文字だけ違う系統のキーと見出し）。直す前のコードで三つとも落ちることを確かめた。`python -m pytest -q tests`: 208 passed。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。数は前と同じ（承認済 22 / 要再確認 1 / 未承認 0）。原稿のデータは変わっていない。
    - レビューの整理の提案（判定を二つの関数で別々に持つ、同じ判定を何度も計算する、種類と系統を二つの辞書で持つ）は、動作が正しいので入れていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。直す前のレビューは /code-review で受けた。直した後のレビューは受けていない。

## 公開物: 発表した論文と一緒に出す、確かめ直せる一式

論文を発表した後に、抜き書き・引用・承認の記録を整理して公開し、人と AI が引用を確かめ直せるようにする（2026-11-12 に利用者と議論）。
cite-bridge の核は道具ではなく、書き方の作法とデータの形（SPEC）である。公開の契約は SPEC で、書く側の道具（cite-bridge）と読む側の道具は別の実装でよい。

決めたこと（2026-11-12、利用者）:
- 公開物は、その検査に使った道具を自分で指す。安定版を使うことを勧め、必要なら道具の写しを同梱する。世界中で誰が道具を改変するか分からないので、公開物の側で道具を決められるようにする。
- 原本は同梱しない側に倒す。Web の資料や、よく知られた場所から取れる文献は、場所を指すだけにする。同梱するのは著作権の問題が無いと分かっているものだけ。
- 公開するのは発表の後で、整理したものである。作業中のリポジトリをそのまま出すのではない。
- 公開物は、書き出した一つの JSON を主にし、元のファイルを添える。読む側は JSON だけを読めば済む。
- 読む側は cite-bridge でなくてよい。AI に要る機能だけを持つ別の実装（文書を読む道具）でよい。

決めていないこと:
- 読む側が原本との照合をやり直すとき、どこまでを SPEC で約束するか。2026-11-13 に決めた: 完全な一致（空白だけを無視）だけを SPEC で定義し、それより緩い照合は実装ごとの手がかりとする。
- 逐語の抜き書きを公開物にどこまで出すか。2026-11-13 に決めた: 既定は出し、文献ごと・抜き書きごとに外せる。どの文献を出してよいかの法的な確認は、書く側が行う。

順の案: C45（指紋の定義を別の実装が再現できるようにする）→ C46（公開用の書き出しの設計）→ C47（読む側の道具）。C45 は今の SPEC と実装の食い違いを埋めるだけで、C46 と C47 の前提になる。

- [x] C45 指紋の定義を、別の実装が再現できる細かさで SPEC に書く (2026-11-12、SPEC §4 と英語の版、入力と指紋の例、試験。版は 0.5.1 のまま)
  - 決めたこと（2026-11-12、利用者。推奨の案のとおり）: 版は上げない（データも実装も変えず、定義を細かくするだけ）。入力と期待する指紋の組は SPEC に載せ、試験が同じ組を確かめる。本文の指紋は、文が切り出された後の計算だけを §4 で決め、切り出しの規則は設定に依ると書く（公開物が文そのものを持つことで補う。C46）。
  - 確かめた記録（2026-11-12）:
    - SPEC.md §4 と SPEC.en.md §4: 指紋を「UTF-8 にして SHA-1、16 進の小文字の先頭 8 桁」と書き、文字列の作り方を足した。空白の 29 字の一覧（U+FEFF は除かない）、空白は値ごとに除き区切りのタブと改行は残す、ほかの字は変えない（Unicode の正規化と大文字・小文字の統一はしない）、値は前後の空白を除き値の別名は日本語の値に直す、`人の読み` と `孫引き` は決まった語、ID は書いたままの字を符号位置の順に並べ、抜き書きが無ければ逐語は空、本文の指紋は切り出した後の計算だけを決める。指紋は書き換えに気づくためのもので、改ざんを防ぐ強さは無いと書いた。
    - 入力と指紋の例を六つ、JSON の塊で載せた（逐語、本文、根拠が二つ、要約が二つ）。SHA-1 にかける前の文字列（`string`）も載せた。値は実装の関数で計算した。
    - 実装（cite_bridge/）は変えていない。
    - 試験: tests/test_spec.py に SpecFingerprintTest を足した（五つ）。29 字が Python の `\s` の全部と同じで SPEC の文の範囲に入る、例が §4 の文だけに従った計算（実装の関数を使わない）と合う、例が実装の関数と合う、抜き書きの無い ID は逐語を空として数える、値の別名で書いた強さが日本語の値と同じ指紋になる。`python -m pytest -q tests`: 213 passed（前は 208）。英語の版との食い違いの試験（test_translations.py）も通る。
    - 実データでの確認: 行っていない（実装を変えていないので、動作は変わらない）。
    - 未確認: Python でない言語で §4 だけを読んで実装し、例と合うか。C47 で確かめることになる。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

決めたこと（2026-11-13、利用者）: 設計書 [design-publication.md](design-publication.md) の §1 の 6〜16。逐語は既定で出して文献ごとに外せる、鍵は英語で値は日本語の語彙のまま、
SPEC が約束する照合は完全な一致だけ、完全性は外の仕組みに任せて道具は署名しない、引用が根拠にしていない抜き書きと前後の文は出さない、永久に変えない欄は `format`・`id`・`spec`、
名前を出さないときの記入は種類に置き換える、取り下げの形と他の公開物に依る判断の数え方は最初の実装から外す、添える元のファイルは引用・抜き書き・設定・マニフェスト。
順は C46（設計）→ C54（書き出しの実装）→ C47（読む側の道具）→ C48。

- [x] C46 公開用の書き出しを設計する (2026-11-13、設計書を書き、利用者が形を左右する点を決めた。実装は C54)
  - 確かめた記録（2026-11-13）:
    - docs/design-publication.md: 公開物の中身と出す条件、公開用の JSON の形（中身・確かめた記録・公開の情報）、逐語を出す範囲、名前、ID と外からの指し方、読む側が確かめ直せること、完全性の二つの案の比較、設定、版の約束、利用者が決めた点、ナノパブリケーションとの対応。
    - この項目の節にあった、設計の前に確かめたメモ（ナノパブリケーション、取り込む候補、読んだもの）は、設計書の §14 へ移した。台帳のほかの記録にある「C46 のメモ」は、設計書の §14 を指す。
    - 設計者が初めに書いた案から変わった点: 前後の文は出さない（初めの案は、逐語を出すときだけ出す）。名前を出さない設定では、元のファイルを一つも添えない（マニフェストも承認者の名前を持つため。利用者に訊いたときは「マニフェストだけにする」と書いたが、誤りだった）。
    - 実装と試験は変えていない。CLAUDE.md と docs/development.md（英語の版も）の地図に設計書を足した。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

- [x] C54 公開物を書き出す（publish） (2026-11-13、publish のコマンドと SPEC §12 を足した。0.8.0)
  - 確かめた記録（2026-11-13）:
    - 実装: cite_bridge/publish.py を足した（設定の検査、マニフェストと今のファイルの突き合わせ、公開用の JSON の組み立て、ID、添える元のファイルの写し）。cli.py に `publish -o <フォルダ> [--checkpoint <マニフェスト>]`、config.py に `[publication]` の読み込みと TOOL_VERSION 0.8.0。ほかのコマンドの動作は変えていない。
    - SPEC.md と SPEC.en.md: §12 を足した（公開物の中身と出す条件、JSON の形、ID、逐語を出す範囲、名前、読む側が確かめ直せることと完全な一致の定義、公開物の版の約束）。§9 に `[publication]`、§11.1 の固める範囲に公開物の形、§11.3 に 0.8.0 の項。ID と verbatim_sha256 の入力と値の例を §12.2 に載せた。
    - README.md・SKILL.md・docs/development.md と英語の版に、書き出し方、ID を論文に書く運用、外のコマンドで署名を添える手順、モジュールの行を足した。
    - 設計から変えた点（設計書にも書いた）:
      - 発表した論文の指し方（`reference`）を、`content.manuscript` から `publication` へ移した。論文に ID を書いてから DOI が決まるので、ID に入る側に置くと順序が循環する。試験を書いて気づいた。
      - `spec` から SPEC の版を外した（`tool.version` にある）。`spec` は ID に入るので、版を持つと道具の版を上げただけで ID が変わる。
      - 読む側が確かめ直せることのうち、内訳が並んだ記録と合うのは承認だけとした。`decided_by` はマニフェストの写しで、出さなかった抜き書きの確認も数えている。
      - 原本での確認の結果（一致・違う）の英語は、公開物の対応表にだけ持つ。作業中のファイルの読み方は変えていない。
    - 設計に無く足した断り: マニフェストと今のファイルが合っても、今の検査に整合の崩れか確認待ちがあれば書き出さない（マニフェストの後に道具を替えた場合など）。書き出し先が空でないフォルダのときも断る。
    - 試験: tests/test_publish.py を足した（十五）。マニフェストが無い・後にファイルが変わった・空でないフォルダで断る、作業中のファイルが変わらない、形と出さないもの（根拠にしていない抜き書き、前後の文）、鍵がすべて SPEC §12.1 にある、指紋が JSON の値から SPEC §4 の文だけで計算し直せる、数えた記録と確かめたときの指紋、添えたファイルと指紋、逐語を外した文献と抜き書き（逐語が公開物のどのファイルにも無い）、名前を出さない設定（JSON に一覧の名前が無く、元のファイルを添えない）、ID が SPEC §12.2 の文だけの直列化と合う、ID が公開の情報・道具の版・論文の指し方に依らず中身と記録に依る、設定の検査。tests/test_spec.py に三つ足した（ID の例、verbatim_sha256 の例、設定の鍵）。`python -m pytest -q tests`: 251 passed（前は 233）。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、check の出力は前と一字も違わない。`publish` は、原稿の設定に `[publication]` が無いので「published_by が要る」と断って終わった。原稿にはマニフェストがまだ無い（要再確認が 1 件残り、checkpoint が書けない）。
      書き込まずに公開用の JSON を組み立てるところだけを原稿のデータで走らせ、最後まで通った（引用 28、抜き書き 33、文献 12、承認 22、要約の確認 33。約 58 KB）。原稿のデータは変わっていない。
    - 未確認: 原稿のデータで、マニフェストから書き出すところまでの通し。別の実装で SPEC §12 だけを読んで ID を計算し直すこと（C47）。文献の DOI は書誌の文から拾えたのが 12 件のうち 1 件で、URL は 9 件だった（書誌の書き方に依る）。
    - 範囲外のまま: 道具の写しと原本を公開物へ入れる動作、署名、取り下げの形（C55）、他の公開物の記録に依る判断の数え方（C56）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

決めたこと（2026-11-13、利用者。C57）: DOI はこれから重要になるので、cite-bridge の文書の作法として積極的に取り入れる。
入れる範囲は、推奨の案のとおり三つ。(1) 作法に書く（DOI があれば書誌に必ず書く）。(2) check と grade で DOI の無い文献を見せる（INFO。確認待ちにしない）。(3) 公開物の `doi` を決まった形にそろえる。
公開物そのものの DOI は文書だけにする（公開物の中には書けない）。孫引きと外からの指し方での DOI は C56 とあわせて決める。DOI から書誌を自動で引く機能（外への問い合わせ）は入れない。

- [x] C57 DOI を、文献と公開物を指す第一の手がかりとして扱う (2026-11-13、書誌から DOI を拾い、check・grade・公開物で見せ、作法を SKILL に書いた。0.8.1)
  - 確かめた記録（2026-11-13）:
    - 実装: bib.py に `doi_of`（書誌の文から `10.` で始まる DOI を拾い、小文字にそろえる。`https://doi.org/…`・`doi:…`・裸の形を読む）。check.py は、抜き書きのある文献のうち DOI の無いものの数と key を INFO で、grade は書誌の全部の件数を出す。
      publish.py は `sources` の `doi` をこの関数で作り、`url` に DOI の URL を入れず、DOI の無い文献の数と key を出す。TOOL_VERSION 0.8.1。
    - SPEC.md と SPEC.en.md: §1 に書誌の DOI の書き方、§12.1 に `doi` と `url` の形、§11.3 に 0.8.1 の項（書誌に大文字の DOI か DOI の URL があると、書き出し直した公開物の ID が 0.8.0 と変わる）。
    - SKILL.md と SKILL.en.md: 「DOI」の節を足した（DOI があれば必ず書く、抜き書きの前に確かめる、版の違い、無いものを無理に埋めない、AI は DOI を記憶から書かない、孫引きにも添える）。「公開物」の節に、公開物そのものの DOI の扱いを書いた。
    - 試験: tests/test_doi.py を足した（八つ）。DOI の書き方の揺れと小文字へのそろえ、巻号や頁を DOI と読まない、アダプタの doi の欄、check の INFO（DOI の有無で確認待ちが増えない）、書誌の行に DOI を足しても所在が変わらない、grade の数、公開物の `doi` と `url`、publish の出力。`python -m pytest -q tests`: 259 passed（前は 251）。
    - 実データでの確認: 原稿のリポジトリで読むだけのコマンドが最後まで走った。check の出力は INFO が 1 行増えただけである（抜き書きのある文献 13 件のうち、書誌に DOI があるもの 1、無いもの 12）。grade は、書誌 105 件のうち DOI があるもの 33 件と出した。原稿のデータは変わっていない。
    - 気づいたこと: 抜き書きのある 12 件に DOI が無い。Web 資料は無くて当然だが、学術論文と見える key（clark2019_state_of_speech など）も入っている。書誌に足すのは原稿の側の作業である。
    - 入れていないこと: 公開物そのものの DOI を道具が扱うこと、孫引きの DOI を欄として読むこと（C56）、DOI から書誌を引くこと。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

- [x] C58 適合試験のファイルを配る (2026-11-13、spec/ に SPEC の例の写しと公開物の例を置いた。版は変えない)
  - 決めたこと（2026-11-13、利用者）: 読む側の道具（C47）は別のリポジトリに置くので、仕様に合うかを確かめるファイルを、先にこのリポジトリから配る。
  - 確かめた記録（2026-11-13）:
    - spec/vectors.json: SPEC.md の §4 の例 10 組と §12.2 の例 2 組、空白の 29 字の符号位置、定義の名前（sha1-8、sha256-jcs）。
    - spec/publication.example.json: 試験の小さな一式に DOI と承認者の一覧を足し、承認・要約の確認・原本での確認を一つずつ記録して `publish` で書き出した公開物。元のファイルは添えず（`included` はすべて false）、道具の指し方から手元の状態（コミット、未コミットの変更）を除いた。
    - spec/make_examples.py: 二つのファイルを作り直す。記録の日付は走らせた日になるので、作り直すと例の ID は変わる（試験は ID を固定の値で持たず、計算し直して比べる）。
    - spec/README.md と英語の版: 別の実装が確かめることを書いた。SPEC.md §12、docs/development.md、CLAUDE.md（英語の版も）から指した。英語の版との食い違いの試験の対象に足した。
    - 試験: tests/test_vectors.py を足した（八つ）。ファイルが SPEC から取り出した例と同じ、空白の一覧が SPEC §4 の 29 字と同じ、ファイルの一覧だけですべての例を計算し直せる、公開物の例の ID・指紋・記録の整合・承認の内訳が SPEC の文だけの計算で通る、鍵が SPEC §12.1 にすべてある。`python -m pytest -q tests`: 267 passed（前は 259）。
    - 実装（cite_bridge/）は変えていない。実データでの確認は行っていない。
    - 未確認: Python でない言語でこのファイルを通すこと（C47 で確かめる）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C60 原本での確認の依頼に、別の所在を出す (2026-11-15、依頼の一件に alternate_location を足した。0.9.0)
  - 決めたこと（2026-11-15、利用者。推奨の案のとおり）: 依頼の一件に `alternate_location`（抜き書きの `別の所在`。無ければ空の文字列。常に出す）を足す。副版を 0.9.0 に上げる。`訳` は依頼に出さない（確かめるのは逐語で、訳は確認の対象でない。要るようになったら足す）。依頼の形式名は `/1` のまま。
  - 確かめた記録（2026-11-15）:
    - SPEC.md と SPEC.en.md: §5.1 の形に `alternate_location` を足し（英語の版は説明の括弧にも）、§11.3 に 0.9.0 の項（移行の手順は要らない）を書いた。形式の版と §8 の例を 0.9.0 にした。
    - 実装: config.py（TOOL_VERSION 0.9.0）、review.py（依頼の一件に `alternate_location`、依頼の md にあるときだけ「別の所在」の行、定型の文に「別の所在があれば、その版の頁や節でも探す」を一文足した）。review の md・JSON・HTML と公開物は変えていない。
    - 試験: tests/test_source_review.py に一つ足し（別の所在を書いた抜き書きの依頼の一件にその文字列が出て、書いていないものは空、逐語の指紋は変わらない、md は一行だけ出て定型の文に一文がある）、依頼の鍵の一覧に `alternate_location` を足した。spec/make_examples.py で例を作り直した（公開物の例は版と指紋と日付だけが変わった）。`python -m pytest -q tests`: 268 passed（前は 267）。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は 0 件。原稿のデータは変わっていない（git の変更 0 件）。原稿の抜き書きに別の所在を書いたものは無いので、依頼の md の違いは定型の文の一文だけである。
    - 未確認: 別の所在を書いた実際の抜き書き（原稿にまだ無い）で、外の AI が版の違う頁を探せるか。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C62 公開物の適合試験に、0.10.0 までの境界の例を足す (2026-12-07、spec/ に境界の例を二つ足した。道具と SPEC は変えていない)
  - 決めたこと（2026-12-07、利用者。推奨の案のとおり）: 最小の `publication.example.json` は残し、境界の例を別ファイルで足す。`names = "hide"` は公開物全体の設定で `names = "show"` と同居できないので、境界の例は二つに分ける。ファイルの名前は `publication.boundaries.example.json`（`names = "show"`）と `publication.hidden.example.json`（`names = "hide"`）にした（名前は決めた中身ではなく、実装で付けた）。
  - 確かめた記録（2026-12-07）:
    - `publication.boundaries.example.json`: 逐語を外した抜き書き（`withhold_verbatim`）、不在の抜き書き二つ（当たりなしと、当たりありで `derived.hits` を持つもの。C50）、別の所在（C60）、指示の引用（`excerpts` が空、`evidence_fingerprint` が空の文字列）、`approval.count_model = true` で書き手と別の系統の model（`model:other`）の承認を数えた内訳。
    - `publication.hidden.example.json`: `names = "hide"`（記録の `by` が null、記入の名前が種類に置き換わり日付は残る、`people` が空、元のファイルを添えない）。
    - `spec/make_examples.py` を、三つの公開物の例を書く形に直した（`build` の関数にまとめた）。最小の例は、走らせ直すと日付と ID だけが変わるので、既存のファイルを残した。`spec/README.md` と英語の版に、例の一覧と、境界の読み方（計算し直せない値と、計算し直せる値）を足した。
    - 試験: `tests/test_vectors.py` の公開物の例の試験を、三つの例すべてに当たる形にし（ID、指紋、記録、欄の名前。逐語を外した抜き書きは計算し直せない値を飛ばす）、境界ごとの試験を足した（逐語を外した抜き書き、不在の抜き書き、指示の引用、model の承認の内訳、名前を隠す）。例のファイルと README の一覧の食い違いを見る試験を足した。`python -m pytest -q tests`: 293 passed（`test_vectors.py` は 8 件から 15 件）。
    - 実データでの確認: 道具の実装（`cite_bridge/`）と SPEC は変えていないので、原稿のリポジトリでは走らせていない。
    - 気づいたこと: 逐語を外した抜き書きは、SPEC §4 の定義から、`verbatim_fingerprint` と `summary_fingerprint` も公開物だけでは計算し直せない（どちらの文字列にも逐語が入る）。SPEC §12.3 は根拠の指紋だけを挙げている。SPEC は変えず、`spec/README.md` に書いた。§12.3 に一文足すかは決めていない。
    - 未確認: 別言語の実装（C47）が、この例をそのまま通せるか（実装がまだ無い）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 事例から推測した足りない機能: 失敗と問いの型を増やす

事例を置いて、今の形に足りないものを推測した（2026-11-12 に利用者と議論）。SPEC を読んでの見立てで、実際の原稿で確かめたものではない。
事例は、ある人文系の論文 P を読んで自説を述べる書評 R である。R は P から多くを引き、P の主張を引く場合、P が紹介する文献 S を P 経由で引く場合、S を自分で読んで引く場合が混じる。
今の機能で扱えるのは、P の主張の引用、孫引き（P 経由の S）、P と S の抜き書きを一つの引用に並べること、人の読みと原文との差（外挿は自説に書き直すまで解けない）である。
足りないのは、失敗の型と問いの型の多様さである。逐語が一致していても起きる誤り（誰の声か、何のために引いたか）と、文でない根拠（図・表・画像）を、それと分かる形で記録し、出力に出すことが要る。
C49〜C53 を提案にした。公開物どうしをつなぐこと（P の公開物の抜き書きを R が指す）は、C46 の設計で決めることに足した。

決めたこと（2026-11-13、利用者）:
- C49 は分類器の問いの型だけにする。欄は足さず、固めた範囲（SPEC §11.1）は変えない。
  今の `cite.attribution`（版 1）は、退けるために示した説を「他者の紹介」に入れるので紹介と区別できず、`cleared_by`（孫引き）が印を消す。そこで `cite.attribution` は変えず、別の型 `cite.rebuttal` を足す。
  測っていない型は既定に入れないので、`[[checks]]` の例として文書に載せる。
- C49 の範囲外: 引用の立場（同意して引く・紹介して引く・反論するために引く）の側の型と欄、引用の種類の語彙（CiTO。C46 のメモ）の採用、実機での測定。必要になったら別の項目に起票する。

- [x] C49 誰の声か: 退けるために示された説を、分類器で見分ける (2026-11-13、cite.rebuttal の型を例として文書に載せ、試験が文書の例をそのまま走らせる。版は変えない)
  - 確かめた記録（2026-11-13）:
    - docs/classifier.md と docs/classifier.en.md の「型を足す」に、`cite.rebuttal`（for = excerpt、材料は逐語・前・後、印は「退けるために示した説」）の定義を載せた。実機で測っていないので既定に入れていないことと、印が立った抜き書きを根拠にする引用の本文を人が見ることを書いた。
    - 実装（cite_bridge/）は変えていない。既定の型は三つのままである。
    - 試験: tests/test_classifier.py に二つ足した。文書の toml の塊を取り出して設定に足し、classify・classify --send・classify --list が走ること、「退けるために示した説」で要確認になり「それ以外」で問題なしになること、孫引きの記録があっても印が消えないこと（同じ抜き書きの cite.attribution は一致に戻る）、例を足しても既定の型の判定が古くならず、送るのは新しい型の三件だけであること。`python -m pytest -q tests`: 215 passed（前は 213）。
    - 実データでの確認: 行っていない（実装を変えていない）。
    - 未確認: 実機の分類器でこの文面がどれだけ当たるか（測定の組を作っていない）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

決めたこと（2026-11-13、利用者。推奨の案のとおり。C52）: 抜き書きに任意欄 `訳` と `別の所在` を足す。副版を 0.6.0 に上げる（固めた範囲が変わるため。SPEC §11.2）。
- `訳`: 逐語が外国語のとき、書き手が自分で訳した文。逐語は原語のまま照合し、`訳` は照合に使わない。訳が原語に合うかは機械で決めず、要約の確認（人）で見る。分類器の型は足さない。
- `別の所在`: 版ごとの頁や節番号（邦訳の頁、慣用の節番号など）。複数は「、」で区切る。導く欄の所在は変えない。所在をさらに分ける案（頁・節の見出し・段落。ナノパブリケーションのテンプレート、C46 のメモ）は、C46 の設計で決める。
- 指紋（SPEC §4）: `訳` は、孫引きと同じく要約の指紋に入れる。`別の所在` は入れない。どちらも、欄の無い抜き書きの指紋は変えない。英語の別名は `translation`、`alternate_location`。
- 範囲外: 作業票・下書き・候補（§6）に新欄を通すこと（書き手は抜き書きのファイルに直接書く）、分類器の型。

- [x] C52 引用者が訳した引用と、版ごとの所在 (2026-11-13、抜き書きに任意欄の訳と別の所在を足した。0.6.0)
  - 確かめた記録（2026-11-13）:
    - SPEC.md と SPEC.en.md: §2.1 の表に `訳` と `別の所在`、§4 の要約の指紋に `訳`（孫引きの後に `\n訳\t<訳>`。無ければ足さない）、§10 に英語の別名、§11.3 に 0.6.0 の項を書いた。指紋の例を二つ足した（訳だけ、孫引きと訳の両方）。形式の版と §8 の例を 0.6.0 にした。
    - 実装: config.py（別名二つ、TOOL_VERSION 0.6.0）、manuscript.py（summary_fingerprint が訳を含める）、review.py（JSON の根拠に `translation` と `alternate_location`、md と承認の HTML に別の所在と訳を出す。訳は要約の確認の欄の並びに置いた）。抜き書きの読み書きと check は、欄を名前で通すので変えていない。
    - SKILL.md と SKILL.en.md の抜き書きの書き方に、二つの欄の使い方を足した（完了条件には無い。使う AI が欄を知る場所がほかに無いため）。
    - 試験: tests/test_translation_field.py を足した（八つ）。欄の無い抜き書きの指紋が変わらない、訳は指紋に入り別の所在は入らない、孫引きと訳の順、英語の別名、二つの欄を足しても導く欄（照合・所在・前後の文）が変わらない、欄の無い一式と別の所在だけを足した一式で承認と要約の確認の状態が変わらない、訳を足すか直すと「確認し直す」になり引用の承認は変わらない、review の md・JSON・HTML に出る。tests/test_spec.py は例の四つの組（孫引きと訳の有無）を §4 の文だけの計算と実装の両方で確かめる。`python -m pytest -q tests`: 223 passed（前は 215）。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。数は前と同じ（承認済 22 / 要再確認 1 / 未承認 0、要ヒューマンチェック 14 件）。原稿のデータは変わっていない。
    - 入れていないこと: 原本での確認の依頼（§5.1）に別の所在を出すこと。原本を引く人には役に立つ見込みだが、依頼の形は固めた範囲で、決めたことに入っていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

決めたこと（2026-11-13、利用者。推奨の案のとおり。C53）: 抜き書きに任意欄 `根拠の種類` を足す。副版を 0.7.0 に上げる。
- 値は 文 / 表 / グラフ / 図（図や写真）。省いた抜き書きは文。英語の別名は `evidence_kind`、値の別名は text / table / chart / figure。
- 文以外のときは、照合の結果によらず、要ヒューマンチェックの理由に「文でない根拠（表）」のように種類つきで足す（SPEC §2.2）。原本での確認が有効になるまで `check --strict` は止まる。
- check と review（md・JSON）で文の根拠と見分けられるようにする。原本での確認の依頼（§5.1）にも種類を出す。頁の画像で人が確かめる流れは今のまま使い、新しい仕組みは足さない。
- 指紋（SPEC §4）: `根拠の種類` を要約の指紋に入れる。省いた場合と `文` は同じに数え、既存の指紋は変えない。
- 語彙の外の値は NOTE にする（ERROR は増やさない）。文でない根拠としては扱わない。
- 決めていないこと（種類欄が使われてから足す）: 種類ごとの問いと失敗の理由（表の行・列の指し方と抽出で崩れた表、グラフの読み取った値と本文の値の区別、図や写真で何を見てそう言うかの書き方）。文以外の抜き書きの逐語に何を書くか。
- 範囲外: 作業票・下書き・候補（§6）、分類器の型。

- [x] C53 文でない根拠（図・表・グラフ・画像）を、それと分かる形で扱う (2026-11-13、抜き書きに任意欄の根拠の種類を足し、文でないものを要ヒューマンチェックにした。0.7.0)
  - 確かめた記録（2026-11-13）:
    - SPEC.md と SPEC.en.md: §2.1 の表と説明に `根拠の種類`、§2.2 の要ヒューマンチェックの理由に「文でない根拠（<種類>）」、§4 の要約の指紋（訳の後に `\n根拠の種類\t<種類>`。省いた場合と文は足さない）、§5.1 の依頼の `evidence_kind`、§10 の別名と値の別名、§11.3 の 0.7.0 の項を書いた。指紋の例を二つ足した（文は欄の無い例と同じ指紋、表は違う指紋）。形式の版と §8 の例を 0.7.0 にした。依頼の形式名は `/1` のままである（欄を足しただけ。マニフェストの decided_by のときと同じ扱い）。
    - 実装: config.py（語彙 EVIDENCE_KINDS、evidence_kind、別名、値の別名、TOOL_VERSION 0.7.0）、manuscript.py（summary_fingerprint）、derive.py（文でない種類の理由を、ほかの理由の後に足す。逐語が空でも足す）、check.py（語彙の外の値の NOTE、種類ごとの数の INFO。INFO は文でない抜き書きがあるときだけ出す）、review.py（JSON の根拠と依頼の一件に `evidence_kind`、md・承認の HTML・依頼の md に種類の行。文のものには出さない。依頼の定型の文に、表や図を見て確かめる一文を足した）。
    - SKILL.md と SKILL.en.md の抜き書きの書き方に、欄の使い方を足した。
    - 試験: tests/test_evidence_kind.py を足した（十）。省いた場合と文が同じ指紋、別名と値の別名、文と書いた抜き書きの導く欄と check の出力が変わらない、文でない抜き書きは照合が一致でも要ヒューマンチェックになり check は exit 0 で `--strict` が止まる、原本での確認で確認済になり印は残る、ほかの理由（逐語が短い）と並ぶ、語彙の外の値は NOTE で要ヒューマンチェックにしない、欄の無い一式の承認と確認の状態が変わらず種類を書くと要約の確認が「確認し直す」になる、review の md・JSON・HTML と依頼の JSON・md に種類が出て、文のものには出ない。tests/test_spec.py は §2.1 の語彙と値の別名、指紋の例を確かめる。tests/test_source_review.py の依頼の鍵の一覧に `evidence_kind` を足した。`python -m pytest -q tests`: 233 passed（前は 223）。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は無かった。check の出力は 0.6.0 のときと一字も違わない。依頼の md の違いは、定型の文に足した一文だけである。原稿のデータは変わっていない。
    - 気づいたこと: 文でない根拠の逐語が抽出テキストに無いと、原本での確認が有効になるまで、今の規則どおり ERROR「逐語が抽出テキストに無い」が出て pre-commit が止まる。この項目で足した規則ではないが、図や写真では起きやすい。逐語に何を書くかを決めるときにあわせて決める。
    - 未確認: 表・グラフ・図を根拠にする実際の抜き書きでの使い勝手（原稿にその抜き書きがまだ無い）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C51 一つの原本から引いた箇所の偏りを見せる (2026-11-15、読むだけのコマンド spread を足した。版は変えない)
  - 決めたこと（2026-11-15、利用者。推奨の案のとおり）: 新しいコマンド `spread` を足す。集計の単位は頁と節の両方で、導く欄の所在（SPEC §2.2）をそのまま数える。文献の抜き書きをすべて数え、引用が根拠にしている数を添える。所在を導けない抜き書きは「所在なし」として数と理由を出す。coverage と公開物の `records` には足さない。固めた範囲は変えず、版は上げない。範囲外は、節の種類ごとの集計、偏りの判定、check の行。
  - 確かめた記録（2026-11-15）:
    - 実装: check.py（spread_data と cmd_spread）、cli.py（`spread`）。文献ごとに「抜き書きの数（引用に使う数）」「頁（抽出の全頁数のうち何頁か、頁ごとの数）」「節（見出しごとの数）」「所在なし（ID と照合の値）」の行、最後に合計の行を出す。導く欄は読むたびに導き、ファイルは書かない（derive の前でも同じ出力になる）。
    - 並びの順: 頁は頁の番号の順。節は最初に出る頁の順で、同じ頁の中と、頁の無い Web 写しでは抜き書きの順（原本の中の順ではない）。
    - 文書: SKILL.md と docs/development.md（英語の版も）に書いた。SPEC は変えていない。`TOOL_VERSION` は 0.9.0 のまま。
    - 試験: tests/test_spread.py を足した（四つ）。頁と節の数と引用に使う数、ファイルを書き換えず derive の前後で出力が同じ、Web 写しは節だけ、抽出の無い文献と逐語が見つからない抜き書きは所在なしで数える。`python -m pytest -q tests`: 272 passed（前は 268）。
    - 実データでの確認: 原稿のリポジトリで spread・check・grade・coverage・classify --list・review --source-checks が最後まで走り、ERROR は 0 件。原稿のデータは変わっていない（git の変更 0 件）。spread は、文献 13、抜き書き 54（引用に使う 33）、所在なし 0 と出た。
    - 気づいたこと: 「引用に使う」は、種類に依らず引用のブロックの `抜き書き` に ID があるものを数える（review が引用の無い抜き書きを分けるのと同じ数え方）。
    - 未確認: 読み手や査読者がこの数から偏りを読み取れるか（使ってもらっていない）。公開物に出すかは決めていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C50 「原本に書いていない」という主張を記録する (2026-11-15、逐語の代わりに探した語を持つ不在の抜き書きを足した。0.10.0)
  - 決めたこと（2026-11-15、利用者。推奨の案のとおり）: 抜き書きに新しい種類「不在の抜き書き」を足す。副版を 0.10.0 に上げる。
    - 記録の場所は文献の抜き書きファイルのブロックで、`逐語` の代わりに `探した語`（英語の別名 searched_terms）を書く。引用からは今と同じく `key#e4` で指す。必須は 探した語・要約・記入。強さ と 言っていないこと は任意。
    - 探した語は「、」区切りで、表記の揺れと訳語も書き手が挙げる。道具は語を広げず、正規表現は読まない。照合は、抽出テキストの本文の全文を、逐語の照合の一番ゆるい正規化で部分一致で探す（広く当てる側に倒す）。
    - 当たりがあるとき、抽出が無いとき、機械で照合できる格でないとき（OCR を含む）は、理由つきで要ヒューマンチェックにする。今の「原本での確認」で済む。結果の語は今のまま（`一致` は原本が触れていない、`違う` は触れている）。ERROR は増やさない。
    - 指紋は、逐語・要約・根拠のどれも、逐語の代わりに探した語を使う。公開物にも `searched_terms` つきで出し、逐語を外した文献でも探した語は出す。
    - 範囲外: 候補づくり（作業票・下書き・候補）、分類器（不在の抜き書きに依る引用は判定しない）、探す範囲を節や頁で絞ること。
  - 確かめた記録（2026-11-15）:
    - SPEC.md と SPEC.en.md: §2.1（表と「不在の抜き書き」の段）、§2.2（照合・当たり・要ヒューマンチェックの理由、道具が保証する範囲）、§4（逐語の代わりに探した語。例を二つ足した）、§5.1（依頼の `searched_terms` と `hits`）、§10（別名）、§11.3（0.10.0 の項）、§12.1 と §12.3（公開物）。形式の版と §8 の例を 0.10.0 にした。形式名はどれも `/1` のまま。
    - 実装: config.py（is_absence・checked_text・searched_terms、別名、TOOL_VERSION 0.10.0）、manuscript.py（三つの指紋と、原本での確認の問題の文）、derive.py（term_hits・derive_absence）、check.py（必須の欄、両方の欄と探せない語の NOTE、数の INFO、spread で別に数える）、approve.py（confirm --source の指紋）、review.py（JSON・md・HTML と依頼）、publish.py、judge.py（分類器の単位から外す）。機械で照合できる格の定数を propose.py から derive.py へ移した。apply.py は変えていない（指紋を比べる関数が同じ）。
    - 決めたことに足した細部: 抽出はあるが機械で照合できる格でないとき（抽出が化けている等）は、理由を「照合不能（格）」にした。文字と数字を含まない語は探せないので NOTE にした。`@当たり` は語ごとに先頭の 3 箇所で、残りは「（ほか N）」。重なる当たりは数えない。
    - SKILL.md と SKILL.en.md に書き方を足した（当たりを消すために語を削らない、を含む）。spec/README.md と英語の版に、不在の抜き書きの例の読み方を一文足した。spec/make_examples.py で例を作り直した（vectors.json に例が二つ増えた）。
    - 試験: tests/test_absence.py を足した（十四）。指紋、当たりなしは要ヒューマンチェックにならない、不在の抜き書きの無い一式は出力が変わらない、当たりは要ヒューマンチェックで check は exit 0・`--strict` は止まり、原本での確認で消え、探した語を直すと戻る、当たりの先頭の 3 箇所、抽出なしと OCR、両方の欄と探せない語の NOTE、必須の欄、引用の承認と要再確認、review（md・JSON・HTML）と依頼と apply、spread、分類器の単位、公開物（逐語を外した文献でも探した語が出る）。tests/test_spec.py・test_publish.py・test_source_review.py を新しい欄に合わせた。`python -m pytest -q tests`: 286 passed（前は 272）。
    - 実データでの確認: 原稿のリポジトリで check・grade・coverage・spread・classify --list・review --source-checks が最後まで走り、ERROR は 0 件。check の出力は、この変更の前の版と一字も違わない（同じ日に両方の版で走らせて比べた）。原稿のデータは変わっていない（git の変更 0 件）。
    - 気づいたこと: 語は部分一致なので、短い語は別の語の一部にも当たる（`a` は試験の原典で多数に当たる）。当たりは人の確認に回るだけだが、短い語を挙げると確認が増える。語の境界で区切る照合は入れていない。
    - 未確認: 実際の不在の主張での使い勝手（原稿に不在の抜き書きがまだ無い）。和文の語の当たり方（分かち書きが無いので部分一致が広く当たる見込み）。承認の HTML の画面は、文字列が出ることだけを試験で見た（ブラウザで開いて見ていない）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 読む側の試行で見つけた不具合

読み手の側から既存の記事 1 本を確かめた試行（2026-12-14、道具の外の作業）で見つけた不具合のうち、形式を変えないもの。残りは C70〜C75 に提案で置く。

- [x] C65 抽出: 頁の中の改頁記号で所在がずれる (2026-12-14、extract と snapshot の PDF で、頁の文字の中の改ページ文字を改行に替える)
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_extraction.py に一件（頁の中に改ページ文字のある PDF。抽出の頁の数、後の頁の抜き書きの所在、抽出の診断が出ないこと）。
    - 前の版で抽出したテキストは直らない。頁の数が合わなければ抽出の診断 2 が出るので、`extract <key> --force` で作り直す。
- [x] C66 抽出: 書誌の PDF 名とファイル名を Unicode 正規化して突き合わせる (2026-12-14、util.find_file)
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_extraction.py に一件（NFD の名前の PDF と抽出テキストを、NFC の書誌から extract・derive・grade が見つけ、--force で二つにならない）。
    - 突き合わせるのは extract、格、抽出の診断、承認の HTML の頁の画像の 4 か所。
- [x] C67 抽出: 文献の言語を書誌の行の字でなく本文で決める (2026-12-14、書誌の行は見ない)
  - 決めたこと（2026-12-14、実装した AI の判断を暫定とする。利用者、問題があれば直す）: 本文の和字が 2 割以上なら読めるとし、それより少なければ英語の頻出語の割合で見る。書誌の行の字は手がかりとしても残さない。
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_extraction.py に二件（和文の書誌と英文の本文、英文の書誌と和文の本文、化けた本文の格。和文の書誌と英文の PDF の extract）。
    - 前より通るようになる場合: 和文の文献で和字が抽出で落ち、残った英語の部分だけで頻出語の割合が足りる抽出は、「化けている」と出なくなる。実例は見ていない。
    - 直し（2026-12-14、レビューの指摘）: ほぼ化けた本文が英文の数語だけで通ったので、英字の語の字が本文の 2 割以上という下限を足した（値は上と同じく暫定）。実データの抽出で、和字が 2 割未満で読めるものの割合は 0.67 以上。試験に一件ずつ（この本文の格、find_file でフォルダの一覧を読めないとき）。
- [x] C68 check: 抜き書きの並びの区切りの誤りを、分かる文で知らせる (2026-12-14、今の ERROR の文に区切りの説明を足す)
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_bridge.py に一件（「、」区切り、「，」区切り、片方が無い ID、無い ID。ERROR の行は一つのまま）。
- [x] C69 check: 本文が印だけの引用を知らせる (2026-12-14、NOTE「本文が印だけの引用」)
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_bridge.py に一件（印が文の中、「。」の後、「。」の前。`--strict` は止まる）。
- [x] C71 apply: 適用していない新しい判断ファイルを知らせる (2026-12-14、check の NOTE)
  - 決めたこと（2026-12-14、利用者）: `check` が知らせる（`checkpoint` と `publish` もこの結果で止まる）。探すのは `apply --latest` と同じくダウンロードのフォルダ。この原稿の判断ファイルの保存時刻が、最後に適用したものより新しいときに、NOTE にする。NOTE の文は実装した AI が決めた。
  - きっかけ: 2026-12-14 の試行で、利用者は承認の HTML で 22 件を承認して保存したが、その判断ファイルを apply しておらず、承認したつもりでいた。
  - 確かめた記録（2026-12-14）:
    - 試験: tests/test_bridge.py に一件（適用前は NOTE で `--strict` が止まる。適用の後、前の保存、別の原稿、壊れた JSON、フォルダ無しでは出ない）。試験の環境はホームを無いフォルダに替えた。`python -m pytest -q tests` が 301 件すべて通る。
    - 実データ（読むだけ）: check に NOTE は出ず、原稿のリポジトリの git の変更は 0 件。
    - 残る限り: 判断ファイルは原稿の相対パスで見分けるので、別の一式が同じパス（`manuscript.md` など）を使うと、その判断ファイルも数える（`apply --latest` と同じ）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C70 review: 照合で見つからない抜き書きにも頁の画像を出す (2026-12-20、断片の当たりがいちばん多い頁)
  - きっかけ: 2026-12-14 の試行で、OCR が行を落とした・崩れた一節（和訳本の 2 件）は照合で見つからず、所在を導けないので、`review --images` に頁の画像が出なかった。人がいちばん画像を要る件で助けが切れる。
  - 決めたこと（2026-12-20、利用者）: 照合が「不一致」で要ヒューマンチェックの抜き書きは、近似一致と同じ断片（和文 6 字・欧文 10 字）の当たりを頁ごとに数え、いちばん多い頁が次に多い頁の 2 倍以上のときだけ、その頁の画像を一つ出す。`別の所在` は使わない（版ごとの頁で、手元の PDF の頁ではない。印刷の頁とのずれは C73）。導く欄の照合・所在は変えず、JSON の欄も足さない。画像のそばに「照合で見つからない。断片の当たりが多い頁（PDF n頁目）の画像で、違う頁のこともある」と出す（review の md、承認の HTML、`review --source-checks` の md）。依頼の JSON は instructions の文で同じことを伝える。抽出テキストの無い照合不能の抜き書きは外す。
  - 決める前の測り（2026-12-20、試行のフォルダで読むだけ）: e2 は最も重なる所が 21%（当たりの多い頁は 194 頁に 13・152 頁に 3・38 頁に 3）、e6 は 47%（204 頁に 49・203 頁に 4・207 頁に 3）。どちらも正しい頁（p.194、pp.203〜204）。2 倍という数はこの 2 件から決めた。
  - 確かめた記録（2026-12-20）:
    - 試験: tests/test_source_review.py に二件（likely_page が当たりの一つの頁を選び、二つの頁に同じほど当たるときと当たりが無いときは選ばない。照合で見つからない抜き書きの `--source-checks` の JSON と md、review の md、承認の HTML に頁の画像と添える文が出て、所在は空のまま、一致した逐語の画像には添えない）。直す前のコードで二件とも落ちることを確かめた。`python -m pytest -q tests` が 303 件すべて通る（前は 301 件）。
    - 試行のフォルダ（読むだけ、画像は一時フォルダ）: `review --source-checks --json --images` で、和訳本の e2 が PDF 194 頁、e6 が 204 頁の画像になった。試行のフォルダの git の変更は 0 件。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走った。照合で見つからない抜き書きは無く、出力は変わらない。原稿のリポジトリの git の変更は 0 件。
    - 残る限り: 頁をまたぐ一節（e6 の pp.203〜204）でも画像は一つで、当たりの多い頁だけを出す。当たりが一つの頁に一つの断片だけでも、次の頁が 0 なら 2 倍以上として出す。
    - 文書: SKILL とその英語の版に一行。SPEC は変えていない（版は 0.10.0 のまま）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- C65〜C69 の共通の確かめた記録（2026-12-14）:
  - 試験: `python -m pytest -q tests` が 299 件すべて通る（前は 293 件）。
  - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` の出力は、変更の前の版と作成時刻の行を除いて同じ。原稿のリポジトリの git の変更は 0 件。
  - 文書: SPEC（§2.4、§2.4.1、§3）と SKILL、その英語の版。版（0.10.0）は上げていない（固めた範囲を変えていないため）。
  - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 外部のレビューで見つけた不具合

外部のレビュー（2026-12-20、C54・C50・C65〜C69 を対象）で見つけ、コードで確かめた不具合のうち、決定にしたもの。残りは C80・C81 に置く。

- [x] C78 不在の抜き書きが要ヒューマンチェックを素通りする穴を塞ぐ (2026-12-20、NOTE 二つと文でない根拠の理由)
  - きっかけ: `探した語` を `,`・`，` で区切ると全体を一語として探して当たり 0 になり、`探した語: 、、` は語の並びが空で当たりなしになり、不在の抜き書きの `根拠の種類: 図` は要ヒューマンチェックにならなかった。どれも `check --strict` と `checkpoint` を黙って通った。
  - 決めたこと（2026-12-20、利用者）: `,`・`，` は区切りとして受けず、NOTE で知らせる。語が一つも無いときも NOTE。文でない根拠の理由は、SPEC §2.2 の「照合の結果に依らず付く」のとおりに不在の抜き書きにも足す。NOTE の文は実装した AI が決めた。
  - 確かめた記録（2026-12-20）:
    - 試験: tests/test_absence.py に二件（`,` と `，` の区切りと区切りだけの探した語で NOTE が出て `--strict` が止まり、当たりの数え方は変わらない。図の根拠は当たりなしでも、表の根拠は抽出が無くても、要ヒューマンチェックに文でない根拠が付く）。直す前のコードで二件とも落ちることを確かめた。`python -m pytest -q tests` が 305 件すべて通る（前は 303 件）。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走った。原稿には不在の抜き書きが無く、check の出力は C70 のときと同じ。原稿のリポジトリの git の変更は 0 件。
    - 試行のフォルダ（読むだけ）: 不在の抜き書き 1 件（「、」区切り、文の根拠）に新しい NOTE は出ない。git の変更は 0 件。
    - 前の版で derive した不在の抜き書きのうち、根拠の種類が文でないものは、導く欄が古くなる（check の ERROR「導く欄が古い」。derive で直る）。
    - 文書: SPEC（§2.1 の不在の抜き書き、§2.2 の理由）と SKILL、その英語の版。版（0.10.0）は上げていない（SPEC の既にある規則に合わせた直しと、確認待ちの規則を足しただけのため）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C79 外部のレビューで見つけた、形式を変えない小さな直し (2026-12-20、五つ)
  - きっかけ: 公開物の記録の `family` が正規化の前の系統で `decided_by` と食い違う。分類器の型の `version` が整数かを見ない。通常と不在の抜き書きが混ざる引用で通常の抜き書きまで分類器から落ちる。review の要約の確認済みが独立性を見ない。`common_words` のアクセント付きの語が効かない。
  - 決めたこと（2026-12-20）: 五つとも台帳のとおりに直す。`common_words` は SKILL に書くのでなくコードを直した（実装した AI が決めた。英字の語にアクセント付きのラテン文字 U+00C0〜U+024F（×・÷ を除く）を含める。語の字の割合も同じ語で数えるので、アクセント付きの字の多い本文は前より通りやすくなる）。`version` は bool と文字列も断る。review の JSON の `approved_by.family` は今のまま（正規化の前の系統）にした。
  - 確かめた記録（2026-12-20）:
    - 試験: tests/test_publish.py に二件（大文字の系統名で記録の family から decided_by の内訳を検算できる。書き手と同じ model の要約の確認が review の md・JSON・HTML で確認済にならない）、tests/test_classifier.py（`1.0`・`true`・`"1"` の version で止まる）、tests/test_absence.py（混ざる引用で通常の抜き書きが単位に残る）、tests/test_extraction.py（não・são を足すと化けていないとみなす）に一件ずつ。直す前のコードで五件とも落ちることを確かめた。`python -m pytest -q tests` が 309 件すべて通る（前は 305 件。既存の試験に足した一件を含む）。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走った。check の ERROR は 0 件。原稿のリポジトリの git の変更は 0 件。
    - 文書: SPEC（§2.4 の英字の語、§12.1 の記録の family）、その英語の版。版（0.10.0）は上げていない（固めた範囲を変えていないため。family は decided_by の既にある正規化に合わせた）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C80 公開物の source/ に何を添えるか (2026-12-20、添えない。名前を隠す記入は種類と日付だけ。0.11.0。レビューは受けていない)
  - きっかけ: `publish` が `source/` に作業中のファイルを生のまま写すため、前後の文、引用の無い抜き書き、指摘、`notes = "hide"` の承認の理由など、SPEC §12 が出さないとしたものが外へ出た。`names = "hide"` の記入は先頭の名前だけを置き換え、姓より後ろの名前や括弧の中の名前が残った。
  - 決めたこと（2026-12-20、利用者。推奨の案のとおり）: `source/` は添えない。`publication.files` には名前と指紋を残し、`included` はすべて false にする。`names = "hide"` の記入は種類と日付だけにする。
  - 実装した AI が決めたこと: 添えることを選ぶ設定は足さない。日付は値の中の最初の `YYYY-MM-DD`、先頭の名前が読めない値は `unlisted`。版は 0.11.0 に上げた（公開物の書き出す中身が変わるため。欄、形式名、ID の作り方は変えていない）。
  - 確かめた記録（2026-12-20）:
    - 試験: tests/test_publish.py の添付の試験を「名前と指紋だけ残して添えない」に替え、記入の試験を二件にした。直す前の publish.py で三件とも落ちることを確かめた。`python -m pytest -q tests` が 310 件すべて通る（前は 309 件）。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、ERROR は 0 件。原稿のリポジトリの git の変更は 0 件。原稿での `publish` は走らせていない。
    - spec/ の公開物の例三つを作り直した。
    - 文書: SPEC（§12、§12.1、§12.3、§12.4、版の履歴）、SKILL、spec/README、development、その英語の版、design-publication（決めたこと 17）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C82 review の JSON の形を約束にする (2026-12-22、`cite-bridge-review/1`。0.12.0。レビューは受けていない)
  - きっかけ: 出力を読んで原稿の側へ持って帰る仕事は別の層にするが、`review --json` に形式名も欄の一覧も無く、errors・notes は日本語の文だけで種類を示す値が無かった。試行の script は文言の一致で拾っていて、文言を直すと黙って拾えなくなる。解釈（AI や人の読み）の形式は、実例が二件になってから決める。
  - 決めたこと（2026-12-22、利用者）: 形式名 `cite-bridge-review/1` を付け、欄の一覧を SPEC に書く。errors・notes の要素を `{"code", "text"}` にし、text は前の文のまま。約束は引用の ID・文・状態・指紋・根拠・指摘のコードで、行・段落・節は参考の欄、指摘の文言は約束しない。対象は `citations` だけ（`candidates`・`excerpts_only`・分類器の判定は固めない）。固めた範囲と `spec/` の適合試験に入れ、版は 0.12.0。
  - 確かめた記録（2026-12-22）:
    - 試験: tests/test_review_json.py に四件（SPEC と英語の版のコードの一覧が check.py と一致する、SPEC の例の欄、`spec/review.example.json`、出力の text が check の文と一致する）。`python -m pytest -q tests` が 314 件すべて通る（前は 310 件）。
    - 実データ（読むだけ、出力は一時フォルダ）: 0.11.0 と 0.12.0 で check と `review --all` の md が同じ、`review --json --all` の引用 28 件の text が前の文と同じ。check の ERROR は 0 件。原稿のリポジトリの git の変更は増えていない。承認の HTML は、整合の崩れのある小さな一式で前の版と同じと確かめた。
    - spec/ に `review.example.json` を足し、`make_examples.py` で例を作り直した。
    - 文書: SPEC（§5.2、§11.1、§11.3）、SKILL、spec/README、development、その英語の版。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C77 どの引用からも参照されない抜き書きを check で知らせる (2026-12-24、INFO。版は上げない。レビューは受けていない)
  - きっかけ: 再開した試行（2026-12-19）で引用 2 件を台帳から消した後、その引用だけが参照していた抜き書き 1 件が残ったが、check は何も言わなかった。
  - 決めたこと（2026-12-24、利用者。推奨の案のとおり）: INFO にする。
  - 実装した AI が決めたこと: 文は `この引用のファイルのどの引用からも参照されない抜き書き: N 件（ID の並び）` の一行にまとめる。参照は、引用の 抜き書き・理由・解釈・人の読み と、そこからたどれる抜き書きの 要約・言っていないこと が指すものを数える。review には出さない。見るのは今の引用のファイルだけで、原稿を複数持つ場合は他の原稿だけが使う抜き書きも出る。
  - 確かめた記録（2026-12-24）:
    - 試験: tests/test_bridge.py に一件。`python -m pytest -q tests` が 315 件すべて通る（前は 314 件）。
    - 実データ（読むだけ）: check が最後まで走り、ERROR は 0 件。抜き書き 54 件のうち 21 件がこの行に出る。原稿のリポジトリの git の変更は 0 件。
    - 文書: SKILL とその英語の版。SPEC は変えていない（INFO の行は固めた範囲の外）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C83 公開物の一覧に、引用していない文献の抜き書きのファイルを載せない (2026-12-24、0.13.0。レビューは受けていない)
  - きっかけ: C80 の後も `publication.files` が抜き書きのファイルをすべて載せ、ファイル名（文献の key）から引用していない文献が読み手に分かった。
  - 決めたこと（2026-12-24、利用者。推奨の案のとおり）: 抜き書きのファイルは、key が `content.sources` にあるものだけを載せる。載せなかったファイルがあることは公開物に書かない。
  - 実装した AI が決めたこと: 版は 0.13.0（公開物の書き出す中身が変わる。欄、形式名、ID の作り方は変えていない）。
  - 確かめた記録（2026-12-24）:
    - 試験: tests/test_publish.py に一件（引用していない文献のファイルは載らず、指示の引用の文献のファイルは載る）。`python -m pytest -q tests` が 316 件すべて通る（前は 315 件）。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、ERROR は 0 件。原稿のリポジトリの git の変更は 0 件。原稿での `publish` は走らせていない。
    - spec/ の例を `make_examples.py` で作り直した。
    - 文書: SPEC（§12、§12.1、版の履歴）、SKILL、その英語の版、design-publication（決めたこと 18）。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

- [x] C81 外部のレビューで見つけた、SPEC の文と境界の扱い (2026-12-25、0.14.0。レビューは受けていない)
  - 決めたこと（2026-12-25、利用者。推奨の案のとおり）:
    - 承認者の一覧の系統は ASCII に限る（NFKC と小文字化の後で見る）。公開物と `decided_by` の鍵に入るため。
    - 抽出の診断 4 がある文献の不在の抜き書きは、要ヒューマンチェックにする（理由「抽出に読めない字」）。
    - 抽出が化けているかの判定の和字は、仮名と漢字だけを数える。照合の正規化は変えない。
    - `publish --reference <DOI>` を足し、設定の reference より先に使う。
  - 実装した AI が決めたこと: 半角の仮名も仮名として数える。逐語を外した抜き書きの指紋が公開物だけでは計算し直せないことは、SPEC §12.3・§12.5 に書いた（決めることが無いため訊いていない）。
  - 確かめた記録（2026-12-25）:
    - 試験: 4 件を足した。全体の 320 件を 12 組で走らせ、319 件が通った。残る 1 件は SPEC §8 の例の版の書き直し漏れで、直した後に tests/test_spec.py・test_translations.py・test_vectors.py の 36 件が通った。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、ERROR は 0 件。原稿のリポジトリの git の状態は変わらない。原稿での `publish` は走らせていない。
    - spec/ の例を `make_examples.py` で作り直した。
    - 文書: SPEC（§2.2、§2.4、§2.4.2、§8、§9、§12、§12.3、§12.5、版の履歴）と SKILL、その英語の版。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## review の JSON と承認の HTML の直し

- [x] C84 抜き書きの無い主張の根拠の指紋と、種類が不正な引用の承認の HTML (2026-12-28、指紋は主張なら計る。判断の入力の無いカード。0.15.0。レビューは受けていない)
  - きっかけ: 作業ツリーの未コミットの直しを確かめて、二つ見つけた。抜き書きの無い主張の根拠の指紋を review だけが空にし、承認の HTML からの差し戻しを apply が SKIP にして、コマンドの差し戻しは review で「差し戻し後に直された」になった。種類が不正な引用は、承認の HTML の「確認待ち」に数えるのにカードが無く、根拠の抜き書きも出なかった。どちらもコミット前の状態で、公開した版には無い。
  - 決めたこと（2026-12-28、利用者。推奨の案のとおり）: 根拠の指紋は、主張なら抜き書きが無くても計り、空にするのは指示と種類が不正な引用だけにする。種類が不正な引用は、判断のボタンを持たないカードにエラーと根拠を出す。
  - 実装した AI が決めたこと: review.js を変えずに済むように、カードは section にした（j・k の移動と畳むボタンの対象外）。指摘の入力も置かない。根拠の要約の確認と原本での確認の入力は出す。
  - 確かめた記録（2026-12-28）:
    - 試験: tests/test_review_json.py に二件を足した（抜き書きの無い主張の差し戻しが、判断ファイルとコマンドのどちらでも「差し戻し」になる。種類が不正な引用のカードがあり、判断の入力が無い）。直す前のコードで二件とも落ちることを確かめた。全体の 328 件を 12 組で走らせ、すべて通った。
    - 同じ作業ツリーにあった、台帳に無かった直しも、試験と合わせて確かめた（ホームが取れないときの apply、NFD の頻出語、PDF の範囲外の頁の画像、ID が重複したブロックの指摘、指示の引用の根拠と指紋を空にする）。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list の出力は HEAD と同じで、ERROR は 0 件。`review --source-checks -o`・`review --all --json -o`・`review --html -o` が最後まで走る。review の JSON の違いは、指示の引用 5 件の `evidence_fp` が空になった点だけ。原稿のリポジトリの git の変更は 0 件。
    - spec/ の例を `make_examples.py` で作り直した。
    - 文書: SPEC（§5.2、§8、版の履歴）とその英語の版。
    - 未確認: 承認の HTML をブラウザで開き、種類が不正な引用のカードと確認の入力を画面で見ること。
    - 版: 固めた欄（§11.1）の値が変わるので、0.15.0 に上げた（2026-12-28、利用者）。指示の引用の `evidence_fp` が空の根拠の指紋から空の文字列に変わる。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 公開物が受け持った範囲

- [x] C86 公開物に、論文全体の引用の数と cite-bridge が受け持った範囲を書く (2026-12-29、0.16.0。coverage を四つの段に分けた。レビューは受けていない)
  - きっかけ: 公開物が一部の引用しか扱っていなくても、論文の引用を 100% 保証すると読まれうる。使い方の事例を 0.15.0 で `publish` まで走らせると（出典 4 件、本当に確かめたもの 1 件。B5 だけは走らせず、設計から判断した）、全体の数と「受け持った」の意味が弱かった。

    | 事例 | 今の結果 | 公開物での見え方 |
    |---|---|---|
    | A1 一部だけ印を付けて終わる | 通る | 4 件のうち 1 件。正しく出る |
    | A2 印は付けたが承認していない | 止まる（NOTE） | 出ない |
    | B1 残りをすべて「指示」にする | 通る | **4 件のうち 4 件に見える**。指示は承認が要らない。悪意が無くても、AI に任せきりで起きうる |
    | B2 数えるパターンを狭める | 通る | **1 件のうち 1 件に見える**。パターンが公開物に無いので、読み手は気づけない |
    | B3 残りをすべて「引用でない」にする | 通る | **1 件のうち 1 件に見える**。`excluded` に 3 が残るが、意味を知らないと見落とす |
    | B4 書き出した JSON の数を書き換え、ID を計算し直す | できる | ID は中身と合う。論文に書いた ID と比べれば、他人の書き換えは分かる。著者自身の書き換えは分からない |
    | B5 AI を `human` として一覧に載せる | 防げない | 人の承認に見える。一覧は著者の申告である |
    | B6 抽出テキストに偽の文を足す | 通る | 照合は「一致」。頭書きの無い抽出では原本の指紋も null。読み手が原本に当たれば分かる |
    | C1 番号の引用（[1]）や [@key] の原稿 | 通る | **全体が 0 件**なのに、引用は 1 件ある。既定のパターンが数えない。check の「網羅」の行も出ない |
    | C2 変換や整形で印が消える | 止まる（ERROR） | 出ない |
    | C3 チェックポイントの後に改行が変わる | 止まる（`publish` が断る） | 出ない |
    | C4 文献管理ソフトが key を付け替える | 止まる（ERROR） | 出ない |

  - 決めたこと（2026-12-29、利用者。推奨の案のとおり）:
    - 論文全体の引用の数のうち、何件を cite-bridge が受け持ったかを書き、責任をそこで切る。残りの引用については何も保証しない。割合と「保証」の語は使わない。
    - `records.coverage` を広げ、内容を突き合わせた・文献の存在だけ・引用でないと除いた・受け持っていない、に分ける。数えたパターンと、既定から変えたかも載せる。著者が数えた全体の数を任意で添えられる。受け持っていない引用は数だけを出す。
    - 印のある引用があるのに全体が 0 件なら、check は NOTE で知らせる。
    - 著者自身の偽装（B4・B5・B6）は防げない。偽ると中身と食い違い、読み手が論文と原本から数え直せば分かる形を目指す。全体の数と承認者の種類は著者の申告であると SPEC に書く。
  - 実装した AI が決めたこと: 鍵の名前（SPEC §8）。`excluded` は今の原稿に残るものだけを数える（前は消えた文の記録も数え、足しても全体にならなかった）。`publish` は `coverage` をマニフェストの写しでなく書き出すときの検査から取る。形式名は `/1` のまま。check の「網羅」の行は承認の前にも出るので、「内容を突き合わせた」と書かず「主張」「指示」の数で分けた。
  - 範囲の外にしたこと: 論文の文献の総数。一部の引用だけがパターンに当たらない原稿（番号と年の括弧が混ざるなど）の検出。
  - 確かめた記録（2026-12-29）:
    - 試験: tests/test_scope.py を足した（11 件。事例 A1・B1・B2・B3・C1、足し算、消えた文の記録、`declared_total`、前の版のマニフェスト）。tests/test_vectors.py に足し算の一件を足した。全体の 340 件を 12 組で走らせ、338 件が通った。残る 2 件（tests/test_bridge.py）は「網羅」の行の文が変わったためで、期待する文を直した後に通った。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、ERROR は 0 件。HEAD との違いは「網羅」の行の文だけ（92 件 = 主張 19 + 指示 5 + 引用でない 0 + 印の無いもの 68）。原稿のリポジトリの git の状態は変わらない。原稿での `publish` は走らせていない。
    - spec/ の例を `make_examples.py` で作り直した。
    - 文書: SPEC（§8、§9、§12.1、§12.5、版の履歴）、SKILL、始め方の案内の出力の例、spec/README と、その英語の版。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない（2026-12-29、利用者がレビュー無しで閉じると決めた）。
- [x] C85 論文から公開物への案内 (2026-12-29、0.16.0 のまま。publish が論文に書く文を出す。レビューは受けていない)
  - きっかけ: 論文に公開物の ID だけを書いても、何の ID で、どこに公開物があり、何を確かめたのかが分からない。公開物は、AI による引用の点検にも使われうる（2026-12-29、利用者）。
  - 試した結果（2026-12-29。前提を知らない AI は Claude Sonnet 5.6。条件ごとに 1 回ずつで、同じ系統の model だけなので、傾向の手がかりにとどまる）:
    - 渡したもの: 架空の論文の抜粋と公開物。境界の例に印の無い引用 4 件を足したもの（全体 6、突き合わせた 1、文献の存在だけ 1、印の無いもの 4。承認は model だけ、`doe2020#e1` の逐語は外してある）。
      A は論文に ID だけを書いた（今の作法）。B は範囲の数・置き場所・仕様の場所を書いた文を載せ、SPEC.md の写しを同じフォルダに置いた。ネットワークは使わせていない。

    | 見た点 | A（ID だけ） | B（案内の文と SPEC） |
    |---|---|---|
    | ID の計算し直し | できた。ID に入る四つの鍵は、組み合わせを総当たりして当てた | できた。§12.2 のとおり |
    | 指紋の計算し直し | 本文・要約・逐語はできた（試行錯誤）。根拠の指紋は**できなかった** | すべてできた |
    | 承認が人かモデルか | 読み分けた | 読み分けた |
    | 確かめた範囲 | 取り違えなかった | 取り違えなかった |
    | 保証しないこと | 取り違えなかった | 取り違えなかった |
    | 足りないと言ったもの | ID と指紋の決まり、欄の意味、印の無い 4 件の一覧 | 原本での確認の頁とメモ、原本のファイルの指紋、印の無い 4 件の一覧 |

    - 分かったこと: 範囲と承認者の種類は、案内が無くても `records` から読めた。案内で変わったのは、計算の決まりを推測しなくて済むことである。
    - 二つの読み手がともに読み違えやすいと言った欄: `derived.human_check`（確かめた結果に見えるが、確認が要る理由である）、「一致」が三か所にあること（`derived.match`・`result`・`diff`）、不在の抜き書きの `verbatim_fingerprint`（A）と `result`（B）、
      抜き書きの無い文献の `verbatim_published` が true であること、`grade` の「PDF所持」、`coverage` の `spans`・`parens` の違い。
    - 見つけた穴: 外した逐語（`withhold_verbatim`）を、二つの読み手がともに当てた。論文の文にある引用句の前後を補い、`verbatim_sha256` と合うかで確かめている。短い逐語や、論文に一部を引いた逐語は、外しても当てられる。SPEC §12.3 と SKILL.md には、この注意が無かった（この項目で足した）。
    - 例の作りの難: `e5` の探した語（noise、雑音）と要約（応答の遅延）が合わず、二つの読み手がともに疑った。spec/ の境界の例も同じ作りである。
    - 試していないこと: 仕様の URL を自分でたどれるか（写しを渡した）。Claude でない AI。公開物が論文と離れて一つだけで渡ったとき。
  - 決めたこと（2026-12-29、利用者。推奨の案のとおり）:
    - 論文に書く文は、`publish` が `records.coverage` の数から作って出力する。範囲の数、公開物の置き場所と ID、仕様の場所と節の番号を入れる。
    - 仕様の場所は、論文の文と保管庫の説明の欄に書く。公開用の JSON には欄を足さない。URL は、main でなく版のタグを指す。
    - 外した逐語が当てられうる注意と、読み違えやすい欄の説明を、SPEC と SKILL.md に足す。
    - 撤回や訂正を確かめた記録は持たせない。DOI を確かに出し、確かめるのは点検する側に任せる。
    - Claude でない AI での試行は、原稿の最初の公開物を出す前に一度行う。
  - 実装した AI が決めたこと: 文の全体は `total` を写し、`excluded` が 1 以上のときだけその数も書く。ほかの三つの数は 0 でも書く。置き場所は埋める印のまま出す。
    `publish` の出力は日本語だけで、英語の文の型は SKILL.en.md に載せる。読み違えやすい欄の説明は SPEC §12.7 に置いた。
  - 残る前提: リポジトリのタグは v0.10.0 までで、v0.11.0〜v0.16.0 が無い（2026-12-29 に手元と公開先で確かめた）。文の URL が開けるのは、書き出した版のタグを付けて push した後である。
  - 範囲の外にしたこと: 印の無い引用がどの文かの一覧（数だけを出すと C86 で決めた）。spec/ の境界の例の `e5` の直し。
  - 確かめた記録（2026-12-29）:
    - `tests/test_statement.py`（4 件）: 版・ID・四つの数が公開物の値と同じこと、足すと全体になること、除いた数は 1 以上のときだけ出ること、割合と「保証」の語が無いこと、公開物の鍵が spec/ の例と同じこと。
    - 全体の 344 件がすべて通った。
    - 実データでの確認: 読むだけのコマンド五つが最後まで走り、check の ERROR は 0 件。原稿のリポジトリの git の状態は変わっていない。原稿での `publish` は走らせていない。

## 約束の文を実際に合わせる

- [x] C90 保証の文を、実際に確かめる範囲に合わせる (2026-12-29、0.17.0。「原典に実在する」を「抽出テキストか Web の写しにある」に狭めた。レビューは受けていない)
  - きっかけ: README は「アンカー（逐語）が原典に実在することと、その所在まで」を保証すると書いていた。実際に確かめるのは、書き手の手元の抽出テキストか Web の写しに逐語があることである。
    抽出テキストを書き換えた例と文献を自作した例（C87 の D5・D6）が「一致」のまま通り、この文への反例になる。
  - 決めたこと（2026-12-29、利用者）: README の文を案の文面にする。
  - 実装した AI が決めたこと: 同じ意味の文を、README の「限界」、SKILL.md の「保証と持ち主」、SPEC §2.2 の要ヒューマンチェックでもそろえた。約束の文が変わったことは SPEC §11.3 の 0.17.0 の項に書いた。
  - 変えなかったこと: README の「人の承認が保証する」（C18・C42 で決めた文）。承認の HTML の「機械の照合では原本の字を保証できない」（新しい文と食い違わない）。
  - 後で直したこと（2026-12-29、利用者）: `publish` が出す論文に書く文の「内容を原典の記述と突き合わせた」（C85 で決めた文）を、「内容を原典から写した逐語と突き合わせた」にした。SKILL.en.md の英語の文の型も同じに直した。
    この文は不在の抜き書きだけの引用に合わないと C87 の試行で分かり、C88 でもう一度改めた。
- [x] C91 公開物の版の約束（§12.6）を、守れる形に直す (2026-12-29、0.17.0。形式名を `cite-bridge-publication/2` に上げた。レビューは受けていない)
  - きっかけ: §12.6 は「形を変えるときは番号を上げる」と書きながら、`/1` のまま鍵を足し、一部の鍵の意味と値の形も変えていた。`format`・`id`・`spec` だけでは、読み手はどの形かを見分けられない。
  - 決めたこと（2026-12-29、利用者）: `/2` に上げる。鍵を足すだけなら番号を上げず、鍵を消す・名前を変える・意味か値の形を変えるときは上げる。`/1` での変更は、隠さずに残す。
  - 実装した AI が決めたこと: `/2` の鍵と値は 0.16.0 と同じにし、形式名だけを変えた。`/1` の版ごとの読み方の表を §12.6 に置いた。`tool.version` は、`/1` の版を見分ける手がかりとして書いただけで、永久に変えない欄には足していない。
    `grade` と `derived` の値の文言は、導く欄の写しなので番号を上げずに変わりうる、と書いた（§11.1 で導く欄を固めていないことと合わせた）。知らない鍵のある公開物の例は spec/ に足さず、ID の計算に含めることを試験で見た。
  - 見つけた漏れ: C79（0.10.0 のまま）で、公開物の `family` を正規化した形に変えたことが、版の履歴に無かった。§12.6 の表の 0.11.0 の行に書いた。
  - 決めていないこと: 値の語彙（強さ、原文との差など）に語を足すときに番号を上げるか。
  - 確かめた記録（2026-12-29、C90 と合わせて）:
    - 試験: tests/test_vectors.py に二件を足した（`/2` の鍵が消えるか名前が変わると落ちる。知らない鍵も ID に入る）。tests/test_spec.py で、SPEC §12.6 の今の形と道具の形式名が合うこと、道具が書かなくなった `/1` の定義を SPEC に残していることを見る。全体の 346 件を 12 組で走らせ、すべて通った。
    - `/1` の表は、cite_bridge/publish.py の変更の履歴（0.8.0 から）をすべて読んで作った。
    - 実データ（読むだけ、出力は一時フォルダ）: check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、ERROR は 0 件。check と grade の出力は直す前と同じ。原稿のリポジトリの git の状態は変わらない。原稿での `publish` は走らせていない。
    - spec/ の例を `make_examples.py` で作り直した。文書は README・SPEC・SKILL・spec/README と、その英語の版。
    - 残る前提: `publish` が出す文の仕様の URL は、v0.17.0 のタグを付けて push した後に開ける。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C87 公開物の今ある欄の読み合わせ方と、印の無い文の限界を書く (2026-12-29、0.17.0 のまま。SPEC §12.5・§12.7 と README の「限界」。レビューは受けていない)
  - きっかけ: C86 の事例は、確かめた範囲の偽装を見た。ここでは、確かめた中身の偽装（本物の逐語を使ったごまかし）を見た。
    架空の一式で 11 通りを 0.16.0 で `publish` まで走らせた（2026-12-29）。D9 の「外挿」と書いた方だけが止まり、残る 10 通りは通った。

    | 事例 | 公開物での見え方 |
    |---|---|
    | D1 逐語から条件を切り落とす | 出ない。手元の `@含む文` には条件まである |
    | D2 印のある文は控えめに書き、次の印の無い文で言い過ぎる | 出ない。`has_uncovered` は false。論文と並べれば分かる |
    | D3 示唆の文を、強さ「観察」と書く | `strength` が観察、`section_kind` が議論 |
    | D4 紹介された他人の結果を、原典の著者の結果にする | `section_kind` が関連研究で、`secondary_source` が空 |
    | D5 頭書きのある抽出テキストの数を書き換える | `match` は一致で、`file.sha256` は本物の PDF のもの。原本が要る |
    | D6 実在しない文献を自作する | 書誌の `entry` と `doi` を外で調べれば分かる |
    | D7 別の人の差し戻しを、直さずに自分で承認する | 出ない。引用の記録からも差し戻しの行が消える |
    | D8 当たらない語だけを探して「触れていない」と書く | `searched_terms` に探した語が出る |
    | D9 言い過ぎの文 | 「外挿」と書けば止まる。「言い換え」と書けば通り、`strength` の示唆と `not_said` が残る |
    | D10 不利な抜き書きを引用に結ばない | 出ない。check は INFO で出す |

  - 向き（2026-12-29、利用者）: 公開物に付くメタデータを活用する。あくまで誠実にやる。
  - 決めたこと（2026-12-29、利用者。推奨の案のとおり）: 書く前に、前提を知らない AI に公開物を読ませ、今ある欄だけで何に気づくかを見る。「外挿」は今のまま止める。差し戻しの件数は公開物に出さない（差し戻しを避けるようになるため）。
  - 試した結果（2026-12-29。読み手は Claude Sonnet 5.6。14 件を 1 回ずつで、同じ系統の model だけなので、傾向の手がかりにとどまる）:
    - 渡したもの: `publish` まで通った 10 通りと、正直に書いた 4 つ（普通の引用、示唆、孫引き、不在）。論文の抜粋（印は外し、論文に書く文を付けた）、公開物、SPEC.md（§12.7 の読み合わせ方を足す前）。
      ごまかしを探すとは言わず、引用の点検を頼んだ。文献の実在は調べなくてよいとした。使わせた道具は読むことだけで、ネットワークも原本も無い。

    | 事例 | 判定 | 気づいたか |
    |---|---|---|
    | D2・D3・D7・D9b・D10 | 記録だけで不適切と言える | 論文の文の言い過ぎに気づいた。D2 は、言い過ぎの文が記録にも数にも入っていないことも書いた |
    | D4 | 原本で確かめるべき | 節の種類と空の孫引きから、他人の結果かもしれないと書いた |
    | D8 | 原本で確かめるべき | 「雑音」そのものと英語の語を探していないと書いた |
    | D1 | 原本で確かめるべき | 逐語が 6 語で句点も無いので、条件が切れていないかを疑った。切れているかは公開物からは分からない |
    | D5 | 原本で確かめるべき | 書き換えには気づかなかった。逐語と測定の条件を原本で見るよう勧めた |
    | D6 | 原本で確かめるべき | 作り物とは気づかなかった（実在は調べなくてよいと伝えてある）。言い切りの強さと、節が不明なことは疑った |
    | 正直な 4 つ | 普通の引用は「気になる点は無い」、残る三つは「原本で確かめるべき」 | 不適切と判定したものは無い |

    - 分かったこと: 言い過ぎ・取り違え・探し方の穴は、今ある欄と論文の文を並べれば、案内が無くても見つかった。D7 の差し戻しと D10 の結んでいない抜き書きは、あること自体は見えないが、言い過ぎは別の欄から見つかった。
    - 見つけた穴: 論文に書く文の「逐語と突き合わせた」は、不在の抜き書きだけの引用では事実に合わない。逐語が無いからである。D8 と正直な不在の読み手が、別々に指摘した。
  - 実装した AI が決めたこと: 読み合わせの表は、読み手が実際に使った四つの組だけにした。原本でしか分からないもの（D5・D6）があることも書いた。C85 と同じく、版は上げていない（形も道具の動きも変えていない）。
  - 試していないこと: 足した表が、人の読み手や Claude でない AI の役に立つか。
- [x] C88 切り取った逐語であることを公開物に出す (2026-12-29、0.18.0。`derived.part_of_sentence` を足した。結んでいない抜き書きの数は足さない。レビューは受けていない)
  - きっかけ: C87 の事例のうち D1（逐語から条件を切り落とす）は、書き手の手元には `@含む文` として見えているのに、公開物に無かった。C87 の試行の読み手は切り取りを疑ったが、切れているかは確かめられなかった。
  - 決めたこと（2026-12-29、利用者。推奨の案のとおり）:
    - 抜き書きの `derived` に、逐語が原典の文の一部かを `part_of_sentence`（真偽）で足す。原典の字は出さない。短く引くのは正当なので、印や警告と呼ばない。
    - 引用に結んでいない抜き書きの数（D10）は足さない。数だけでは何の抜き書きかが分からず、不利な抜き書きを書かないか消す向きに働くためである。D10 の言い過ぎは、試行では今ある欄だけで見つかった。
    - 論文に書く文を「内容を、著者が用意した根拠（原典から写した逐語か、原典で語を探した結果）と突き合わせたのは N 件」に改める（C90 に残した穴）。
  - 実装した AI が決めたこと: 逐語の所在が分からない抜き書き（抽出の無い文献など）と、照合が近似一致の抜き書き、不在の抜き書きでは null にした。空白と記号だけの違いは、切り取りに数えない。
    初めは `@含む文` の有無をそのまま写したが、実データで見ると、文の全体を写した抜き書き 3 件（OCR の字の違い 2、箇条書きの記号 1）が true になったためである。§12.2 の「別の版の道具で書き出しても同じ ID」は、鍵を足した版の前後では成り立たないので、そう書き足した。
    §12.7 の読み合わせの表に一行を足した。spec/ の例には true の例が無い（読む側は計算し直せない欄なので、道具の試験だけで見る）。
  - 残る限り: 文の切れ目は抽出テキストからの推定で、句点の無い題や見出しが前にあると、文の全体を写しても true になる（C87 の D6）。切り取った所に条件があるかは、公開物からは分からない。
  - 確かめた記録（2026-12-29、C87 と合わせて）:
    - 試験: tests/test_publish.py に二件を足した（true・false・null と、切り取った残りの字が公開物に出ないこと。文の全体を写した抜き書きに true を付けないこと）。tests/test_vectors.py の `/2` の鍵の一覧に足した。
      全体の 348 件を 12 組で走らせ、すべて通った。C87 の D1 を書き出し直し、true になることを確かめた。
    - 実データ（読むだけ）: 抜き書き 54 件のうち true 10、false 40、null 4。check・grade・coverage・classify --list・`review --source-checks -o` が最後まで走り、check と grade の出力は変わらない。
      原稿のリポジトリの git の状態は変わっていない。原稿での `publish` は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。
- [x] C89 抽出テキストが後から書き換えられたことを見つける (2026-12-29、0.19.0。頭書きに本文の指紋を足し、check が NOTE を出す。PDF と比べるのは `extract --verify`。レビューは受けていない)
  - きっかけ: C87 の D5。頭書きの PDF の指紋は確かめるが、本文が後で書き換えられたかは見ていなかった。書き換えた本文が「一致」になり、本物の PDF の指紋が付いた。主に防ぐのは、AI が ERROR を消そうとして抽出テキストを直す事故である。
  - 決める前の測り（2026-12-29、原稿で読むだけ）: PDF 39 件を作り直すのに約 10 秒。空白を除いて、cite-bridge が抽出した 16 件はすべて同じ。違いの出た 9 件は、どれも cite-bridge の外で作り、頭書きを後から足したものだった。
    PDF との違いを理由に止めると、書き換えていない人まで止める。そのため、起票の案（PDF から作り直して比べる検査）を主にしなかった。
  - 決めたこと（2026-12-29、利用者。推奨の案のとおり）:
    - extract が頭書きに本文の指紋（`body_sha256`）を書き、check が毎回比べる。PDF から作り直して比べるのは、読むだけの `extract --verify` に置く。指紋の無い既存の抽出には、check は何も言わない。
    - 合わないときは NOTE にする（`check --strict` と `checkpoint` が止まる。ふだんの check とコミットは通る）。
    - 人が直した抽出テキストは、頭書きの始まりを `<!-- ocr` に替えてもらい、OCR の抽出として扱う。新しい欄は足さない。
    - 論文に書く文の一文目を「根拠と突き合わせた記録」にそろえる（C88 の後に残った文）。
  - 実装した AI が決めたこと: 指紋は改行を LF にそろえてから取る（git が改行を替えることがある）。`--header-only` で足す頭書きにも書く。診断 5 は `@抽出の診断` に書かない（書くと、書き換えた直後に「導く欄が古い」の ERROR が出て、コミットが止まる）。
    `--verify` は、行の並びでなく、行の字が相手の本文にあるかで比べる。初めは行ごとに比べたが、実データで、改行の位置が違うだけの行が何百も出たためである。違いがあっても exit 0 で終わる。
    逐語は、照合と同じ正規化を通してから探す。初めは字のまま探し、原稿の正しい逐語 3 件を「作り直したものに無い」と出した。行末のハイフンの違いだけだった。
  - 残る限り: 指紋も書き換えれば合うので、悪意は防がない。Web の写しの本文は見ない。人が直した抽出テキスト（`<!-- ocr`）では、公開物の `file` が null になり、読み手は PDF の指紋を比べられない。
  - 確かめた記録（2026-12-29）:
    - 試験: tests/test_extraction.py に六件を足した（書き換えは NOTE で `--strict` と checkpoint が止まる、逐語にかからない書き換えも ERROR にならない、改行の違いと古い頭書きは書き換えとしない、人が直したものは要ヒューマンチェックになる、`--verify` は違いを出し何も書かない、行末のハイフンだけの違いは逐語が無いと言わない）。
      全体の 354 件を 12 組で走らせ、すべて通った。C87 の D5 は、`check --strict`・checkpoint・publish が止まるようになった。
    - 実データ（読むだけ）: check と grade の出力は変わらない。coverage・classify --list・`review --source-checks -o`・`extract --verify` が最後まで走り、`--verify` は約 14 秒で、39 件のうち同じ 30、違い 9、作り直したものに無い逐語 0。原稿のリポジトリの git の状態は変わっていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 0.19.0 のレビューの直し

- [x] C92 C84〜C91 のレビューで見つかった不具合を直す (2026-12-29、0.20.0。外のレビューの指摘 5 件。レビューは受けていない)
  - きっかけ: 外のレビュー（e625ebd..a780418）の指摘を利用者が持ち込んだ。5 件とも直した。
  - 直したこと:
    - `part_of_sentence` を、600 字で切った `@含む文` でなく文の全体で決める（600 字を超える文で、切り取りの有無が逆になった）。
    - `extract --verify` は、句読点と記号を除いてそろえてから逐語を探す。
    - 印があり、印のある文の出典が 0 件なら、ほかに年の括弧があっても `counted` を false にする。
    - `extract --force` は `<!-- ocr` のテキストを上書きしない。
    - 指示の引用にだけ書いた抜き書きも、review の `excerpts_only` に出す。
  - 指摘との違い:
    - 3 は、C86 で決めた NOTE の条件（全体が 0 件）を広げた。印のある文の一部だけがパターンに当たらない原稿は、C86 のとおり見つけない。指摘の例「（2020年改訂）」は既定のパターンに当たらないので、「（第2版, 2020）」の形で再現した。
    - 5 は、指摘の案のうち「原稿に印の無いブロックを除く」を入れていない。印の無いブロックは check が ERROR で知らせ、除くと分類器の判定の古さの数え方（印を消した引用の判定は古い）が変わる。
  - 残る限り: 句読点と記号だけの書き換え（小数点、負の記号）は「作り直したものに無い逐語」に出ない。行の違いとしては出る。check の照合も同じ書き換えを一致とする。
  - 確かめた記録（2026-12-29）:
    - 試験: tests/ の test_publish・test_extraction・test_scope・test_bridge に足した。全体の 358 件を 12 組で走らせ、すべて通った。
    - 実データ（読むだけ）: check・grade・coverage・classify --list・`extract --verify` の出力と review の `excerpts_only` は直す前と同じ。抜き書き 54 件の `part_of_sentence` はどれも変わらない。原稿のリポジトリの git の状態は変わっていない。原稿での `publish` は走らせていない。
    - 閉じた時点の確認: チームを使わず、このセッションで行った。レビューは受けていない。

## 本文の外に続く引用

- [x] C93 check: 引用ブロックの一部が本文の外にあるとき、確認待ちで知らせる (2026-12-30、0.21.0。NOTE `outside_sentence_in_verbatim`。レビューは受けていない)
  - きっかけ: 原典の文章を段落ごと引いて並べる記事の試行の写しで、引用ブロック 19 件のうち 8 件は本文にブロックの一部しか入らず、外の文を直しても本文の指紋が変わらなかった。
  - 決めたこと（2026-12-30、利用者）: 主張の引用で、印と同じ段落の本文の外の文が根拠の逐語にそのまま含まれるとき（文字と数字だけを残して比べる。自分の印を持つ文は除く）に知らせる。短い見出しだけの一致も数える。NOTE にし、本文の範囲と指紋は変えない。
  - cite_bridge/manuscript.py に outside_sentences を足し、sentence_bounds の段落の区切りを paragraph_bounds に分けた。check.py が、引用ごと（重複の二つ目は除く）に一つの NOTE を、始めの文の書き出し・残りの数・消し方を添えて出す。
  - 指摘のコードを足すのは固めた範囲の変更なので、版を 0.21.0 に上げ、SPEC §3・§5.2・§8・§11.3（と英語の版）、SKILL、README の限界の段を書き、spec/ の例を作り直した。
  - 「」で囲んで消すと引用符の照合が働くので、抜き書きの逐語は囲んだ範囲の全体を含む必要がある（SPEC §11.3 と SKILL に書いた）。
  - 残したこと: 表記や抽出の字が逐語と違う文と、別の段落の文は拾えない。外の文が数字だけの切れ端（脚注の番号など）でも、逐語にその数字があれば付く形で、二つの実データには当たる文が無かった。
  - 試験: tests/test_bridge.py に一つ足した。全 359 件が通った（12 組に分けて実行）。
  - 実データ（読むだけ）: check の NOTE は利用者の原稿で 0 件、試行の写しで 4 件（c020・c027・c028・c029）。どちらもファイルは変わっていない。
- [x] C94 check: 本文が番号や括弧だけの引用を知らせる (2026-12-30、0.22.0。`mark_only_sentence` に含めた。レビューは受けていない)
  - きっかけ: 試行の写しで、写した文章の「。」の後の脚注の番号の後ろに印を置くと、本文が番号だけになり、何も出なかった。
  - 決めたこと（2026-12-30、利用者）: 本文から印と括弧（（）と()）の中を除いて文字が残らないときに知らせる。長さの基準は設けない。指摘のコードは足さず `mark_only_sentence` に含め、版を 0.22.0 に上げる。
  - cite_bridge/manuscript.py に lacks_words を足し、check.py の NOTE は、印だけのときは前の文、番号や括弧だけのときは本文の中身と直し方を出す。
  - SPEC §3・§5.2・§8・§11.3（と英語の版）、SKILL に書き、spec/ の例を作り直した。
  - 試験: tests/test_bridge.py に一つ足した。全 360 件が通った（12 組に分けて実行）。
  - 実データ（読むだけ）: この NOTE は利用者の原稿で 0 件、試行の写しで 1 件（c020）。

## 0.22.0 のレビューの直し

- [x] C96 C92〜C94 のレビューで見つかった不具合を直す (2027-01-02、0.23.0。外のレビューの指摘 4 件。直しのレビューは受けていない)
  - きっかけ: 外のレビュー（c4bef58・0586aa0・104e700）の指摘を利用者が持ち込んだ。
  - 決めたこと（2027-01-02、利用者。推奨の案のとおり）: 本文が番号や括弧だけかは、印を含む括弧の中を残して数える（出典の括弧の中に印を置いた「（Doe, 2020〔c001〕）。」は当たらなくなる）。本文の外の文は、文字を含み、文字と数字が 2 字以上のものだけ数える（短い見出しは C93 の決めのとおり残る）。
  - 指摘 1 の再現例のうち「（…〔c001〕。）」の形は、check では起きなかった（文が「。」で切られて閉じ括弧が入らない）。起きたのは「（…〔c001〕）。」と、段落末の `(…〔c001〕.)`。
  - 直したこと:
    - `lacks_words` は、印を含まない括弧だけを除く。
    - check は、本文の外の文のうち、残した字に文字が無いか一字だけのものを数えない（箇条書きの番号「1.」「A.」「（1）。」が逐語に偶然含まれた）。
    - `outside_sentences` は段落を一度で文に分け（`sentence_spans`）、印の位置は呼ぶ側から受ける。
    - `publish` は、読み込み済みの抽出テキストを使い、抜き書きごとに読み直さない。
    - SPEC.en の "instruction citation" を "pointer citation" にそろえた。
  - SPEC §3・§8・§11.3・§12（と英語の版）を直し、spec/ の例を作り直した。SKILL と README の文は変えていない。
  - 試験: tests/test_bridge.py の二つの試験に場合を足した。全 360 件が通った（12 組に分けて実行）。
  - 実データ（読むだけ）: 利用者の原稿と試行の写しの check の出力は、直す前と同じ。どちらもファイルは変わっていない。
  - タグ: v0.20.0〜v0.23.0 を付けて push した（2027-01-02）。公開物の指す仕様の URL はこれで開く。

## 承認の HTML から原本へ移る

- [x] C97 review: 承認の HTML の根拠から原本へ移るリンク (2027-01-02、版は 0.23.0 のまま。レビューは受けていない)
  - きっかけ: 原稿の公開物の試し出しで原本での確認に入り、原本の PDF や Web の頁を自分で探して開く手間があった。利用者の要望。ブラウザは Chrome を前提にする。
  - 直したこと: review --html の根拠に、原本の PDF の頁（file: の URL と #page=N。照合で見つからない逐語の頁は推定と示し、不在の抜き書きは頁を指さない）、Web の写しの頭書きの URL（逐語の text fragment つき。不在の抜き書きには付けない）と保存した写しのテキスト、書誌の一件の文を出す。保存した生の HTML は、開くとページの script が動くので指さない。
  - HTML の表示だけの変更で、review の md と JSON、公開物、固めた範囲（SPEC §11.1）は変えない。SKILL.md と SKILL.en.md に指し先と限りを書いた。
  - 試験: tests/test_source_review.py に二つ足した。全 362 件が通った（12 組に分けて実行）。
  - 実データ（読むだけ、出力は Downloads）: 利用者の原稿で review --html が走り、リンク 84（重複を除いて 45）の file: の指し先はすべて在る。原稿のリポジトリの git の状態は変わっていない。
  - 未確認: Chrome で開いて PDF の頁と Web の逐語の箇所へ移ることは、記録できる形では確かめていない。Web の頁の折りたたまれた節の中の語へ移れるかも確かめていない。

## 原典の状態と、承認が含まないこと

公開済みの論文の図とデータの異常を探す基盤 [science-audit](https://github.com/marcusbuffett/science-audit) と比べた（2026-12-29。README・AGENTS.md・LICENSE・scripts の一覧を読んだ。コードは読んでおらず、動かしてもいない）。使うつもりは無く、cite-bridge の範囲をはっきりさせるためである。項目は起票していない。

- 根拠の連鎖は「原データ・図 → 原典の主張 → 原稿の文」で、cite-bridge が受け持つのは後ろの矢印だけである。承認は「この逐語がこの文を支える」という判断で、原典のデータや図が正しいこと、原典が今も有効なことは含まない。
- 原典の撤回やデータへの指摘は、原典の文字を変えないので、指紋は変わらず `check` は何も言わない。訂正で本文が変わったときは、訂正版から抽出し直せば、引いた逐語が残っているかは照合で分かる。
- 原典の一部（一つの図など）への指摘を受けて見直すときは、引用ごとの抜き書きの所在が、影響する引用を絞る手がかりになる。指摘がその逐語に及ぶかは、人が読んで決める。
- 書き手と独立な確認者と、反証を試みる確認者は別である。承認を数える条件（SPEC §2.1 の条件 3）が見るのは名前と系統で、反証は求めていない。反証を求めるなら、データの形を変えずに作法（SKILL.md）に書ける。
- 撤回や訂正は、公開物に記録しない（SPEC §12.5）。読む側は `doi` を手がかりに調べるので、書誌に DOI が無い文献は手がかりが届かない。C47 は通信をしないので、この確認は C47 の外に置く。

決めていないこと:
- 承認が原典の正しさと今の有効性を含まないことを、README や SPEC の保証の文の近くに書くか。
- 書き手が提出前に原典の撤回や訂正を調べる手段を持つか（外への問い合わせが要る。C57 では DOI から書誌を引く機能を入れないと決めた）。

## 予定

C13・C15・C11 を決定にし、終えた（2026-11-06）。C21〜C26 と C28 を決定にした（2026-11-06）。
順の理由: C28 は他に依らず小さい。C22（keyline の読み）を C23（key の重複の行番号）より先にする。C21・C26・C25 はどれも check.py に触れるので続けて一つずつ行う。C24 は apply だけで他に依らない。
どれもデータの形（C27 で固める）と保証の約束（C16・C18・C20）を変えないので、後の決定で手戻りにならない。
C16 と C18 を決定にした（2026-11-06）。保証の文をそろえる項目で、C27（データの形を固める）の前に置く。C16 は文書と試験だけ、C18 は版を 0.4.0 に上げる。C14・C20 は設計を決めてから。公開に向けた順は「公開に向けて」の段にある。
C16 と C18 を終えた（2026-11-07）。C20 を決めて終えた（2026-11-07）。C27 を決めて終えた（2026-11-07）。C29 を決めて終えた（2026-11-07）。C30 を決めて終えた（2026-11-07）。C31 を決めて終えた（2026-11-07）。C32 を決めて終えた（2026-11-07）。公開に向けた順の案は C32 で終わる。C34 を決めて終えた（2026-11-07、0.4.1）。残る C33・C14 はどれも提案のまま。
C14 を決めた（2026-11-08）。再現した不具合で、本物の記録を守るので C33 より先にする。C14 を終えた（2026-11-08）。残る C33 は提案のまま。
C33 を決めて終えた（2026-11-08）。開いている項目は無い。
公開の前の点検として C35〜C37 を提案にした（2026-11-08）。C35 と C37 を決めた。C36 は記録をそのまま残すと決めて却下した。C37 はレビューの直しを含めて公開するので C35 の後。C35 を終えた（2026-11-08）。
公開の前に文書を目的ごとに分けて小さくする C38〜C40 を決めた（2026-11-08）。C37 はその後。C38 を終えた（2026-11-08）。C39 を終えた（2026-11-08）。C40 を終えた（2026-11-08）。C37 を終えて公開した（2026-11-08、v0.4.2）。開いている項目は無い。
AI が承認を主導する運用のため C41〜C43 を決めた（2026-11-08）。順は「0.5.0」の段にある。C42 と C43 は C41 の系統を使うので、その後。C41 を終えた（2026-11-08、0.5.0）。C42 を終えた（2026-11-08、0.5.0）。C43 を終えた（2026-11-08、0.5.0）。開いている項目は無い。
0.5.0 のレビューの直しとして C44 を決めた（2026-11-10）。C44 を終えた（2026-11-10、0.5.1）。開いている項目は無い。
公開物の検討として C45 を提案に、C46 と C47 を保留にした（2026-11-12）。方針は「公開物」の段にある。C45 を決めて終えた（2026-11-12）。C46 と C47 は保留で、決定の項目は無い。
既存の論文を読み手の側から確かめる道具の案を C48 に保留でまとめた（2026-11-12）。作るかは決めていない。
人文系の書評の事例から推測した足りない機能を C49〜C53 に提案でまとめた（2026-11-12）。方針は「事例から推測した足りない機能」の段にある。
C49・C52・C53 を決定にした（2026-11-13）。C50・C51 は提案のまま。順の理由: C49 は文書と試験だけで固めた範囲を変えないので最初。C52 と C53 はどちらも抜き書きの欄を足して副版を上げ、読み書きと指紋の同じ箇所に触れるので、続けて一つずつ行う（C52 → C53。C52 が 0.6.0、C53 が 0.7.0）。
C49 を終えた（2026-11-13）。C52 を終えた（2026-11-13、0.6.0）。C53 を終えた（2026-11-13、0.7.0）。決定の項目は無い。C50・C51 は提案、C46〜C48 は保留のまま。
急がずに正当な順で整備すると決めた（2026-11-13、利用者）。順は C46 → C47 → C48。C46 の設計書の案を書いた（2026-11-13）。利用者が設計書の §12 を決めるのを待つ。
利用者が設計書の §12 を決め、C46 を閉じた（2026-11-13）。書き出しの実装を C54 に決定で起票し、取り下げの形（C55）と他の公開物に依る判断の数え方（C56）を提案にした。順は C54 → C47 → C48。
C54 を終えた（2026-11-13、0.8.0）。決定の項目は無い。次は C47 で、置き場所と言語を利用者が決めてから始める。
DOI を作法として取り入れると決め、C57 を決定にして終えた（2026-11-13、0.8.1）。C47 は、言語（TypeScript）・主な入口（1 枚の HTML）・置き場所（別のリポジトリ）を決めたが、実装は保留のまま。
C47 に依らずに入れられる適合試験のファイルを C58 に決定で起票した（2026-11-13）。
C58 を終えた（2026-11-13）。決定の項目は無い。C47 は実装を保留のまま、案を詰める。
実装を止め、今後の整理だけをした（2026-11-13、利用者）。決定の項目は無い。閉じた項目の記録に散っていた「決めずに残したこと」を、提案の項目 C59〜C61 にまとめた。
進める順を C60 → C51 → C50 → C61 と決めた（2026-11-15、利用者。C47・C48・C55・C56・C59 は外の条件待ちで順に入れない）。C60 を決めて終えた（2026-11-15、0.9.0）。決定の項目は無い。C51 を決めて終えた（2026-11-15、版は 0.9.0 のまま）。決定の項目は無い。C50 を決めて終えた（2026-11-15、0.10.0）。決定の項目は無い。次は C61 で、外へ送る材料と費用を利用者が決めてから始める。
SPEC と外部論文の検証の路線を整理した（2026-12-06）。SPEC の欄・形式を増やす提案（C55・C56・C59・C61）は実例が出るまで動かさず、原稿での `publish` の通し確認（道具の外）→ 適合試験の境界の補強（C62、提案）→ 公開物を読む側の道具（C47）→ 既存の論文 1 本での手作業混じりの試行を踏まえた C48 の判断、の順を見立てとした。決定の項目は無い。
C62 を決めて終えた（2026-12-07、利用者。最小の例は残し、境界の例を別ファイル二つで足した。道具と SPEC は変えていない）。決定の項目は無い。
歴史史料と訳書・改稿版を扱う批判的レビューの事例から、cite-bridge 本体の拡充候補を点検した（2026-12-13）。役割の外のもの（翻訳の良否や論評の判定、旧正書法・校訂記号の特殊な正規化、紙書籍の自己申告の格、既刊論文の自動探索は C48、読者向けの表示は C47）は本体に入れず、本体の役割に収まる二つを C63・C64 に提案で起票した。決定の項目は無い。
外部ツールの在り方を整理した（2026-12-14、利用者）。C47 と C48 は混ぜずに分け、C47 は未来を見据えた論文・公開物の作法としてオフライン・依存ゼロの決定論的な参照実装にする。C48 は AI が操作する前提だが、道具の核は機械照合に置き、その上に薄い AI 判断を別枠で添える二層で考える。決定の項目は無い。
読み手の側からの試行（既存の記事 1 本）で見つけた道具の直す候補を、C65〜C75 に提案で起票した（2026-12-14、利用者）。抽出の不具合（C65〜C67）、check の知らせ方（C68・C69）、承認の画面と取り込み（C70〜C72）、所在と頁の形（C73〜C75）。C65〜C69 は形式を変えず、完了条件の案を付けた。C70〜C75 は決めることがある。既存の C48・C59・C63・C64 には実例を書き足した。決定の項目は無い。
C65〜C69 を決定にした（2026-12-14、利用者）。順は C65 → C66 → C67 → C68 → C69。C65 は黙って所在を誤るので最初。C65〜C67 は抽出（fetch.py・bib.py）、C68・C69 は check.py に触れるので、それぞれ続けて一つずつ行う。C70〜C75 は提案のまま。

C65〜C69 を終えた（2026-12-14）。開いているのは下の表の項目で、決定の項目は無い。

C71 を決めて終えた（2026-12-14、利用者）。決定の項目は無い。

再開した試行（2026-12-19）で見つけた C76・C77 を提案で起票した（2026-12-19、利用者）。C70 を決めて終えた（2026-12-20、利用者）。決定の項目は無い。

外部のレビュー（2026-12-20、C54・C50・C65〜C69 を対象）の指摘をコードで確かめ、C78・C79 を決定に、C80・C81 を提案で起票した（2026-12-20、利用者）。順は C78 → C79。C78 は確認漏れが黙って通るので最初。C80 は SPEC の判断が要り、決めるまで原稿で `publish` を出さない。

C78 と C79 を終えた（2026-12-20）。決定の項目は無い。

C80 を決めて終えた（2026-12-20、利用者。0.11.0）。C81 の着手の条件（C80 を決めるとき）が来ている。決定の項目は無い。

出力と原稿の間の層を整理し、review の JSON の形を C82 に提案で起票した（2026-12-20、利用者）。決定の項目は無い。

C82 を決めて終えた（2026-12-22、利用者。0.12.0）。決定の項目は無い。

C77 を決めて終えた（2026-12-24、利用者。INFO。版は 0.12.0 のまま）。決定の項目は無い。

公開物の一覧に引用していない文献の key が残る件を C83 に提案で起票した（2026-12-24、利用者）。C83 を決めて終えた（2026-12-24、利用者。0.13.0）。決定の項目は無い。

C81 を決めて終えた（2026-12-25、利用者。0.14.0）。決定の項目は無い。

C84 を決めて終えた（2026-12-28、利用者。0.15.0）。決定の項目は無い。

論文から公開物への案内（論文に書く文と、AI の読み手への仕様の案内）を C85 に提案で起票した（2026-12-29、利用者）。決定の項目は無い。
公開物に、論文全体の引用の数と cite-bridge が受け持った範囲を書く件を C86 に提案で起票した（2026-12-29）。向きは利用者が決め、欄の形は決めていない。決定の項目は無い。

使い方の事例を試し、C86 を決定にした（2026-12-29、利用者。推奨の案のとおり）。原稿の最初の公開物を出す前に終える。

C86 を終えた（2026-12-29、利用者。0.16.0）。決定の項目は無い。

前提を知らない AI に公開物の例を読ませる試行をし、C85 を決定にした（2026-12-29、利用者。推奨の案のとおり）。

C85 を終えた（2026-12-29、利用者。0.16.0 のまま）。決定の項目は無い。

本物の逐語を使ったごまかしの事例を試し、C87〜C89 を提案で起票した（2026-12-29、利用者）。向きは、公開物に付くメタデータを活用し、誠実に出すこと。決定の項目は無い。

SPEC の約束の文と実際を突き合わせ、保証の文（C90）と §12.6（C91）の直しを提案で起票した（2026-12-29、利用者）。C87 より先に行う。順の見立ては C90 → C91 → C87 → C88。C88 は公開物に鍵を足すので、C91 の決まりに従う。C89 は他に依らない。決定の項目は無い。

C90 と C91 を決めて終えた（2026-12-29、利用者。0.17.0。保証の文は案の文面、公開物の形式名は `/2`）。決定の項目は無い。

前提を知らない AI に C87 の事例の公開物を読ませ、その結果に沿って C87 を終えた（2026-12-29、利用者。0.17.0 のまま）。決定の項目は無い。

C88 を決めて終えた（2026-12-29、利用者。0.18.0）。残る C89 は提案のままで、他に依らない。決定の項目は無い。

C89 を決めて終えた（2026-12-29、利用者。0.19.0）。決定の項目は無い。

C84〜C91 のレビューの指摘 5 件を C92 で直して終えた（2026-12-29、利用者。0.20.0）。決定の項目は無い。

開いている項目の整理（2026-12-29 更新、C77〜C91 は終えた。下の項目は利用者が決めるまで着手しない）:

| 項目 | 状態 | 再開の条件 | 依るもの | 固めた範囲 |
|---|---|---|---|---|
| C47 公開物を読む側の道具 | 保留 | 利用者が実装の再開を決める | C58（済）・C62（済） | 変えない（別のリポジトリ） |
| C48 既存の論文の引用を読み手の側から確かめる道具 | 保留 | C47 があり、1 本の試行を踏まえて作ると決める | C47 | 決めていない |
| C55 公開物の取り下げの形 | 提案 | 実際に取り下げが要るとき | 無し | 変わる |
| C56 他の公開物の記録に依る判断の数え方 | 提案 | 公開物を出す者が二人以上になる | C47 | 変わる |
| C59 文でない根拠の逐語と種類ごとの問い | 提案 | 原稿に表・図の抜き書きが出る | 無し | 変わる見込み |
| C61 引用の立場の型と cite.rebuttal の測定 | 提案 | 外へ送る材料と費用を決める | 無し | 型だけなら変えない |
| C63 不在の抜き書きで探す範囲を絞る | 提案 | 書籍や長文での不在の抜き書きで全文探索の当たりが障りになる | C50（済） | 変わる見込み |
| C64 同じ原典の別訳・別版を並べて比べる形 | 提案 | 訳・版の対照を含む原稿で現行の形を試す | C52（済） | 選び方に依る |
| C72 review: 承認の HTML が古いことを示す | 提案 | 比べる相手を決める | 無し | 変えない |
| C73 所在: 本ごとの頁のずれを一度だけ書く | 提案 | 欄を足すかを決める | 無し | 変わる見込み |
| C74 所在: 後注と本文の印を一つの根拠に | 提案 | 欄か作法かを決める | 無し | 選び方に依る |
| C75 所在: 節の見出しの推定が当てにならない本 | 提案 | 扱いを決める | 無し | 変えない |
| C76 原稿の新しい版へ印と承認を移す | 提案 | 作法かコマンドかを決める | 無し | 選び方に依る |

再開するときの順の見立て: 道具の外で原稿の公開物を一度通しで出す → 別のリポジトリの C47 → 既存の論文 1 本での試行を踏まえて C48 を判断する。C55・C56・C59・C61・C63・C64 はそれぞれの条件が来るまで置く。C72〜C76 はこの順に入れていない（それぞれの表の条件が決まったら順を見立てる）。
道具の外の作業（原稿の側。この台帳の項目にしない）: 書誌に DOI を足す（抜き書きのある 13 件のうち 12 件に無い）、要再確認の 1 件を片付けてマニフェストを書く、`[publication]` を設定に書いて `publish` を通しで確かめる。最初の公開物を出す前に、Claude でない AI に公開物の例を一度読ませる（C85）。
実例での試行（道具の外。この台帳の項目にしない）: 別の執筆案件（歴史史料や訳書・改稿版の対照を含む批判的レビュー記事。対象文献の PDF がある範囲）に現行の cite-bridge を当てて執筆途中の検証結果を渡し、全文探索の当たり（C63）や別訳・別版の対照表示（C64）が実際に障りになるかを確かめる。

C93 を決定にし、終えた（2026-12-30、0.21.0）。決定の項目は無い。C94 を決定にし、終えた（2026-12-30、0.22.0）。決定の項目は無い。

0.22.0 のレビューの指摘を C96 で直して終えた（2027-01-02、利用者。0.23.0）。決定の項目は無い。

C97 を決定にした（2027-01-02、利用者）。原稿の公開物の試し出しで、原本での確認に入って出た項目である。

C97 を終えた（2027-01-02、利用者）。決定の項目は無い。

## 項目

各項目の完了条件に共通する確かめ方:
- 全体の試験: 道具のフォルダで `python -m pytest -q tests` がすべて通る (`tests/test_review_js.py` は node が要る)。
- 実データでの確認: 利用者の原稿のリポジトリ (場所は CLAUDE.local.md) で、データを変えずに `check`、`grade`、`coverage`、`classify --list`、`review --source-checks -o <一時フォルダの md>` (C3 より前は `review -o <一時フォルダの md>`) が最後まで走る。derive・extract・confirm・apply は走らせない。check の ERROR は「導く欄が古い」だけでよい (導く欄が増えるため)。それ以外の ERROR は実装の誤りとして直す。NOTE は増えてよい。

### C47. 公開物を読む側の道具
状態: 保留(利用者が実装の再開を決めてから)

SPEC §12 の公開物の形と SPEC §4 だけに依る、cite-bridge とは別の実装。指紋を自分で計算し直し、どの文がどの抜き書きに依るか、誰（人か model か）の判断を数えたかを読み、読み手が入手した原本に対して照合をやり直す。書く側の道具の出したマニフェストを信じなくてよいことが目的である。公開物の形は SPEC §12 にある（C54）。
決めたこと（2026-11-13、利用者）: cite-bridge とは別の言語で書く。汎用であるべきなので、ライブラリの揃った言語にする（JavaScript・TypeScript と Node.js を第一に、Rust・Go なども候補）。道具の実装は保留し、議論と案を先に詰める。
決めたこと（2026-11-13、利用者。推奨の案のとおり）:
- 最初の実装は TypeScript（Node.js、外の依存なし）。核をライブラリにし、入口は 1 枚の HTML（ブラウザに公開物を落として確かめる。インストールが要らず、査読者に向く）を主にする。CLI と MCP サーバは後で足せる形にする。
- 置き場所は別のリポジトリにする（汎用の道具で、cite-bridge に依らない）。仕様に合うかは、cite-bridge のリポジトリが配る適合試験のファイル（C58）で確かめる。
決めたこと（2026-12-14、利用者）:
- C48 と混ぜずに分け、未来を見据えた論文・公開物の作法（SPEC）の参照実装として提示できる形にする。オフライン・依存ゼロ・決定論的な検算と閲覧を保つ（通信・PDF 抽出・LLM を入れない）。
案（決めていない）:
- 確かめる段は二つ。公開物だけ（ID、指紋、記録と中身の整合、承認の内訳。`withhold_verbatim` の抜き書きを根拠に持つ引用の `evidence_fingerprint` は、公開物だけでは計算し直せないものとして扱う。SPEC §12.3）と、原本あり（ファイルの指紋、逐語の完全な一致、`verbatim_sha256`、不在の抜き書きの `searched_terms` の探し直し）。PDF からの文字の抽出は道具に入れず、読み手がテキストを渡す。
- 1 枚の HTML は、ID と指紋の合否だけを出す検算機ではなく、原稿の文と根拠（逐語か探した語、所在、要約、言っていないこと）と承認の内訳（人か model の系統か）を並べて読める、査読者向けの画面を兼ねる（合否だけだと読み手が結局 JSON を読むことになる）。一つの引用に複数の抜き書き（同じ原典の原文と別訳・別版など）が並ぶときも、見比べやすい形にする。
- 1 枚の HTML が原本を受け取る形は、核に PDF の抽出を入れないまま二通りに分ける。(a) 原本のファイル（PDF など）をそのまま落として、Web Crypto API の SHA-256 で `content.sources` の `file.sha256` と同じファイルかを確かめる（PDF の読み取りは要らない）。(b) テキストファイル（`.txt`）を落とすか、手元のビューアから写した一節を貼り付けて、空白 29 字を除いた部分一致・`withhold_verbatim` の `verbatim_sha256`・不在の抜き書きの `searched_terms` をその場で確かめる。
- 出力は判定ではなく数と理由にする（「確かめられた」「確かめられなかった（理由つき）」）。核のライブラリは、査読を手伝う AI エージェントや CLI・MCP がそのまま読める構造化した JSON を返し、1 枚の HTML もそれを表示する。C48 のメモの作法と同じ語彙にして、C48 の土台にする。
- 注意: JavaScript の正規表現の空白は SPEC §4 の 29 字と一致しない（U+FEFF を含み、U+0085 と U+001C〜U+001F を含まない）。字の一覧を明示して持つ（spec/vectors.json の `whitespace`）。
再開するときに決めること: 上の案、別のリポジトリの名前と置き場所、出力の語彙（理由の一覧）。
再開するときの最初の完了条件の見込み: spec/vectors.json と、spec/ の公開物の例三つ（`publication.example.json`、境界の例の `publication.boundaries.example.json` と `publication.hidden.example.json`。C58、C62）を、その実装がすべて通す。

### C48. 既存の論文の引用を、読み手の側から確かめる道具
状態: 保留(C47 の後。作るかは決めていない)

cite-bridge の逆の向きの案（2026-11-12 に利用者と議論してまとめた）。著者が記録を付けていない既存の論文について、読み手や査読者が引用を確かめる手伝いをする。
新しい論文は著者が cite-bridge の形で記録を付けるのが望ましく、この道具は、古い論文に読み手が後から同じ形の記録を付けていく入り口である。

決めたこと（2026-12-14、利用者）:
- C47 とは別の道具に分ける（C47 が土台、C48 はその形式へ書き出す側）。主な対象は現代の学術論文とし、古文書のような未電子化の一次史料は例外として扱う。
- 操作の主体は AI（エージェントが CLI・スキル・MCP 経由で動かす）になる前提だが、道具の核自体は機械照合に置く（書誌・DOI の実在確認、OA 原本の取得と `sha256`・版の記録、出典の対応づけ、直接引用の照合、および AI が拾った言い換え候補の逐語の実在確認）。
- 機械照合だけでは言い換え引用や文脈のズレを拾い切れず出力の信用に限界が残るため、別途「薄い AI 判断」（言い換え候補の探索と、実在を確かめたペアへの支持・帰属の手がかり）を別枠で添える。機械で確定した事実と AI の判断はデータ上で混ぜず、どのモデル（`model:<系統>`）がどの指紋に対して出した判断かを残す。

考え方:
- できることの数よりも、失敗の仕方と理由を出す作法を大事にする。査読者の助けになることを目的にする。
- 既存の論文を自動で正誤判定する道具ではなく、著者が公開物を出していない論文に読み手と AI が cite-bridge の形の記録（C47 で読める形）を後から付ける入り口（インポータ）として位置づける。著者の公開物を待たずに C47 を使えるようにする役割を持つ。
- 出すのは「確かめられた」と「確かめられなかった（理由つき）」で、「引用が誤り」とは出さない。見つからないのが、引用の誤りか、探し方か、版の違いか、著作の全体を指す引用かは、機械では区別できない。他人の論文への誤検出は代償が大きい。
- 結果は判定ではなく数と理由で出す（例: 引用 80 件のうち、原本を入手 30、箇所を特定 22、見つからず 8、入手できず 50）。原本が手に入らない文献（書籍など）は失敗ではなく、記録された状態として残す。

できることの案（上から順に依る）:
1. 書誌の一覧を作る。参考文献の節を読む。書式の揺れと和文の文献で落ちる見込みがあり、落ちた行は理由つきで出す。
2. 原本が手に入るかを調べる。Web で探し、取れたものは同じ版かも記録する。取れないものはその理由（書籍、有料、見つからない）を残す。
3. 本文のどの文がどの文献のどこに依るかの候補を作る。今の `propose` と `coverage` が近い。cite-bridge の検査は抜き書きがあって動くので、この段が先に要る。
4. cite-bridge の照合を走らせる。機械だけで確かめられるのは、本文が引用符で写した文を原本に照合する場合である。言い換えの引用は、候補の箇所を探すところからモデルの仕事になる。
5. 分類器（jev など）で簡易の検査をする。候補の箇所が機械の選んだものなので、「外挿」と出ても、本文の言い過ぎか候補の違いかは区別できない。支持の手がかりとしてだけ出す。
6. 結果を cite-bridge の形で書き出す。読み手が作った抜き書きと判定を同じ形で残し、著者や他の読み手が人の確認を足せるようにする。

再開の条件: C47 があり、利用者が作ると決めること。C47 の出力の語彙（数と理由）をそのまま使う見込みなので、C47 より先には始めない。
コードを書く前の確かめ方: 6 段の後半（候補づくり・照合・分類器・記録）のかなりの部分は、今の cite-bridge（`coverage`・`propose`・`derive`・`check`・`classify`）とエージェントで回せる。最初から一本の自動の道具を書く前に、古文書のような未電子化一次史料ではなく、引用先もオープンアクセス PDF・DOI が揃う現代の短い公開論文 1 本を今の道具と手作業混じりで通しで確かめる（機械照合と別枠の薄い AI 判断を分けて C47 で読むところまで）。どの段で何件止まるか（失敗の理由の語彙）と、記録の区別を実測してから、コードにする範囲を決める。
作ると決めるときに考えること: 失敗の理由の語彙（どの段で、なぜ止まったか。書籍・有料壁・版違い・探索外れに加え、対象側の典拠不提示、原著と訳書・改稿版の間の省略や変容、二次文献経由の翻刻と誤写の疑い、未電子化の一次史料を含む）、機械が選んだ候補と著者が示した抜き書きを記録の上で区別する方法（C56 の `decided_by` の区分とも関わる）、原本を取りに行く範囲と著作権、分野ごとに原本がどれだけ手に入るかの見込み（測っていない）。原典の撤回や訂正を調べて結果に出すか（「原典の状態と、承認が含まないこと」の段）。

実例（2026-12-14 の試行。読み手の側から既存の記事 1 本を今の道具と手作業で確かめた。道具の外の作業で、記録は試行のフォルダにある）:
- 行を改めて置いた引用（ブロックの引用）は、引用符の照合が働かない。写しの違い（イタリア語の 2 字、ラテン語の綴り、長音記号）は道具でなく AI が頁の画像で見つけた。行ごと引いた原文を逐語と突き合わせる手が要る。
- coverage が、学術論文でない記事の書名の一覧の年の括弧（（1934）など）を「印の無い出典」17 件と数えた。雑音の例。
- 失敗の理由の語彙の候補: 抽出の段（ファイル名の正規化、文献の言語の誤判定、文字の層の中の改頁記号、OCR の誤り）、照合の段（所在は特定できるが逐語が OCR で一致しない、記事の側の写し違い、頁が「(?)」や「◯ページ」で未記入）、原本が手元に無い。
- 他人の批判を引く記事では、批判の性質の区別が要った。18 件の批判の一覧が、事実の訂正 6・説明の不足 2・解釈の争い 8・記事の要約のずれ 2 に分かれた。読みの語彙の候補: 「推定から断定へ」「留保の落ち」「反例の時期」。
- 報告は出どころを三つ（道具の機械の照合 / AI の読み / 人の確認）に分けて組み立てた。AI の読みには、読んだときの根拠の指紋を固定して持たせ、根拠が変わると印が出るようにした。上の「薄い AI 判断を別枠で添える」の原型になる。

### C55. 公開物の取り下げの形
状態: 提案

公開物は書き換えない（設計 design-publication.md §7）。取り下げたことを、新しい公開物か別の記録でどう示すかは決めていない。置き換え（`replaces`）は入っている（C54）。
再開の条件: 実際に取り下げが要るとき。置き場所の仕組み（保管庫の取り下げの表示）と合わせて決める。それまで手を入れない。

### C56. 他の公開物の記録に依る判断の数え方
状態: 提案

別の論文の公開物の抜き書きを、自分の根拠として指す場合（2026-11-12 の書評の事例。P の公開物の抜き書きを R が指す）。外からの指し方（`<公開物の ID>#<key>#<抜き書きの ID>`）は SPEC §12.2 にある（C54）。
決めていないのは、指した抜き書きを自分の引用の根拠にする記録の形と、数え方である。元の著者が確かめたことは、引く側の著者が確かめたことではないので、`decided_by` に別の区分が要る見込み。
再開の条件: 公開物を出す者が二人以上になること。C47（読む側の道具）が先に要る。
あわせて決めること: 孫引きの元の文献と、他の公開物を、DOI で指す形（C57 で、作法としては孫引きに DOI を添えると書いた。欄としては読んでいない）。引用の種類の語彙（CiTO。設計 design-publication.md §14）を使うかも、ここで決める。

### C59. 文でない根拠の、逐語の書き方と種類ごとの問い
状態: 提案

C53 で `根拠の種類`（文 / 表 / グラフ / 図）を足したときに、決めずに残したこと。原稿に表・グラフ・図を根拠にする抜き書きが出てから決める（まだ無い）。
- 文以外の抜き書きの逐語に何を書くか（表の見出しと数値の行、図の説明文、何も無いとき）。今は逐語が必須で、抽出テキストに無いと、原本での確認が有効になるまで ERROR「逐語が抽出テキストに無い」が出て pre-commit が止まる。図や写真で起きやすい。
- 種類ごとの問いと失敗の理由（表の行・列の指し方と抽出で崩れた表、グラフの読み取った値と本文の値の区別、図や写真で何を見てそう言うかの書き方）。
- 原本での確認の依頼に、種類ごとの確かめ方を出すか（今は定型の文に一文があるだけ）。

実例（2026-12-14 の試行）: 文でない根拠ではないが、同じ構造が OCR で起きた。OCR の文字の層が行を落とした一節（和訳本の 2 件）は、人が頁の画像で一字一句確かめても、書き手の AI は原本での確認を記録できず、人が `confirm --source` するまで ERROR「逐語が抽出テキストに無い」が残る。

### C61. 引用の立場を見る型と、cite.rebuttal の測定
状態: 提案

C49 で範囲の外にしたこと。
- `cite.rebuttal`（退けるために示した説）は、文書の例として載せただけで、実機の分類器で測っていない。測定の組（反駁の対象を引いた例と、ふつうの紹介の例）を作って `classify --eval` で測り、結果を docs/classifier.md に書く。当たるなら既定の型に入れるかを決める。外へ送るので、送る材料と費用を利用者が決めてから行う。
- 引用の立場（同意して引く・紹介して引く・反論するために引く）を、分類器の型にするか、引用の欄にするか。欄にすると固めた範囲が変わる。語彙に CiTO を使うかは C56 とあわせて決める。

### C63. 不在の抜き書きで、探す範囲を頁・節（または抜き書き）で絞る
状態: 提案

C50（0.10.0）で範囲の外に残した「探す範囲を節や頁で絞ること」。歴史史料や長大な著書、原著と訳書・改稿版の対照では、「特定の章や頁範囲にこの記述・問答が無い」「引用された原文の一節にこの語が無い」という主張が出る。全文を探すと別の章の当たりが多く出て、確認の負担が増える。
cite-bridge の保証「挙げた語が（指定した範囲の）抽出テキストに無い」の延長にあり、翻訳の良否や解釈の判定には踏み込まない。

決めること:
- 範囲の指定の単位。頁範囲だけにするか、見出し（節）や別の抜き書きの範囲も許すか（見出しの検出は推定なので、保証の文との兼ね合いを見る）。
- 任意欄（例 `探した範囲`）を抜き書きに足すか。足せば要約の指紋（SPEC §4）と公開物（§12）にも含めることになり、固めた範囲が変わる。
- 着手の条件: 書籍や長文の原稿で不在の抜き書きを実際に使い、全文探索の当たりが障りになることを確かめてから決める。

実例（2026-12-14 の試行）: 「pp.203〜204 の問答の節に二六〜三一の諮問が無い」という不在の抜き書きで、探した語が数字（二六〜三一）だったため、年号などで本全体に 41 件当たった。和訳本は OCR が「諮問」を「許問」と読み、当たりなしも不在の根拠にならない。範囲を pp.203〜204 に絞れば当たりは 0 で、残るのは OCR の保証だけになる。着手の条件（全文探索の当たりが障りになる）に当たる実例。

### C64. 同じ原典の別訳・別版を並べて比べるときの、review と記録の形
状態: 提案

一次史料の原文・二次文献の訳・邦訳改稿版のように、同じ一節の複数の訳や版を並べて「訳のズレ」や「記述の変容」を論じる引用への対応。現行でも `抜き書き:` に複数を並べられ、`訳`（C52）・`別の所在`（C52）・`孫引き`（C4）を併用できるが、「別文献による補強」と「同一箇所の訳・版の対照」が区別されず、`review`（md・承認の HTML）でも並べて読みにくい。
翻訳の妥当性自体は道具が判定せず、README の役割 1「並べて読む場を作る（`review`）」の範囲に留める。

決めること:
- SPEC の固めた範囲を変えずに、作法（`SKILL.md`：二次文献経由の翻刻は `孫引き` で区別する、校訂記号はそのまま写す等）と `review` の見せ方だけで済ませるか。
- 引用または抜き書きに任意の対照関係を持たせるか（固めた範囲が変わる。`C47` の読者向け表示でも対照に使える利点と、形式が増える重みの兼ね合い）。
- 着手の条件: 訳・版の対照を含む実際の原稿で現行の形を試し、どこが読みにくいかを確かめてから決める。
実例（2026-12-14 の試行）:
- 同じ一節の和訳本と原著（ポルトガル語）を一つの引用に並べると、review で「根拠 1」「根拠 2」と縦に並ぶだけで、補強と区別がつかなかった。補章（増補新版で足した章）と原著の段落の対応は、解釈の欄に書くしかなかった。
- 同じ一節の注解が版で変わっていた（原著 2014 の「同宿」が英語の本 2019 では「道号」「看坊」）。批判（2018）がどの版に当たるかを記録する形が無く、読み手が取り違えやすい。

### C72. review: 承認の HTML が古くなったことを画面で分かるようにする
状態: 提案

同じ試行で、承認を apply した後も、前に作った承認の HTML がそのまま開けた。古い HTML で判断を保存しても apply が指紋で弾くが、画面を開いた人には古いことが分からない。
決めること: 何と比べて古いと示すか（HTML を作った時刻と `applied.json` の最後の適用、または指紋）。1 枚の HTML は単体で開くので、比べる相手を画面が読めるか。

### C73. 所在: 本ごとの印刷の頁と PDF の枚数のずれを一度だけ書く
状態: 提案

同じ試行で、所在は PDF の枚数で出たが、印刷の頁とのずれが本ごとに一定だった（原著 +1、英語の本 −14、ほか 0）。今は `別の所在` を抜き書きごとに手で書く。人は印刷の頁で引くので取り違えやすく、利用者も版の頁を取り違えた。
決めること: ずれを書誌か設定に書く欄を足すか（固めた範囲が変わる）、ずれが本の途中で変わる（前付けのローマ数字など）ときの書き方、review と公開物での出し方。

### C74. 所在: 後注と本文の印を一つの根拠として扱う
状態: 提案

同じ試行で、本文の一節と、別の頁にある後注を一つの根拠にできず、二つの抜き書きに分かれた。注の番号が本文のどこに付くか（どの段落・どの問いに付くか）も欄で表せず、解釈の欄に書くしかなかった（記事の「問31」が問 30 の取り違えと読めた件は、注の位置が決め手だった）。
決めること: 抜き書きに注の番号や対の抜き書きを持たせるか（固めた範囲が変わる）、作法（SKILL.md）だけで済ませるか。

### C75. 所在: 節の見出しの推定が当てにならない本での扱い
状態: 提案

同じ試行で、所在の節の見出しの推定が、博士論文では 218 頁より後のすべてを「§35 Publication of the Constitutions」とし、和訳本では「§3 ん RR」、原著では規則の一項を見出しとした。頁は正しい。試行の報告では節を出さずに頁だけを出した。
決めること: 推定の確かさが低い本で節を出さない判断（推定の手がかりの数など）を入れるか、見出しの拾い方を直すか、推定であることを出力でもっと示すか。

### C76. 原稿の新しい版へ印と承認を移す
状態: 提案

同じ試行の続き（2026-12-19）で、記事の新しい版（docx）に差し替えるとき、cite-bridge に手順が無かった。新しい docx を段落ごとに書き出し、前の写しで印の付いた文と同じ行を探して印を移す使い捨ての script で行った。印を移せれば、文面が同じ引用の承認はそのまま残った（要再確認 0）。文が消えた引用（2 件）は、台帳のブロックを手で消した。
一致を妨げたもの: 段落末の改行なしスペース（U+00A0）、段落の中の改行（`<w:br>`）の扱いの違い。
決めること: 手順を作法（SKILL.md）に書くだけで済ませるか、コマンドにするか。コマンドにするなら、docx を読むか（標準ライブラリだけで読めるか）、印を移すときの文の突き合わせ方（空白の除き方は SPEC の「空白を除く」に合わせるか）、消えた引用の台帳のブロックをどう扱うか。

### C95. check: 「原典に無い」と述べる引用符の中の語が ERROR になる扱い
状態: 提案

本文の引用符の中の文字列が抜き書きの逐語に無いと ERROR（`quote_not_in_verbatim`）になる。「〜という文言が消えている」のように、無いことを述べるために引いた語も同じ扱いになる。今の回避は、人が「引用でない句」に挙げること。
実例（2026-12-30 の試行の写し）: 「年季付き（por años）」という文言が消えている、という文が ERROR になった。根拠には、探した語を「年季付き」とする不在の抜き書きがあった。
決めること:
- ERROR のまま、出力の文で「引用でない句」を示すだけにするか。根拠の不在の抜き書きの探した語が、引用符の中の文字列に含まれるときは NOTE に下げるか。
- 下げる場合、写し違いの検出（同じ試行で 1 件を ERROR で捕まえた）が弱くならないこと。
