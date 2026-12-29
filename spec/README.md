# 適合試験のファイル

English: [README.en.md](README.en.md)（正本はこの日本語の版で、英語の版は訳である）

cite-bridge でない実装（公開物を読む側の道具など）が、[SPEC.md](../SPEC.md) に合うかを確かめるためのファイルである。
どれも JSON で、言語に依らない。正本は SPEC.md で、ここにあるのは同じ中身の機械で読める写しと、通しの例である。

| ファイル | 中身 |
|---|---|
| `vectors.json` | SPEC.md の §4（指紋）と §12.2（公開物の ID、`verbatim_sha256`）の、入力と値の例。空白の 29 字の一覧 |
| `publication.example.json` | 公開物（`cite-bridge-publication/2`）の最小の例。通常の逐語の抜き書き 1 件と、`human` の承認 1 件。小さな一式から `publish` で書き出したもの |
| `publication.boundaries.example.json` | 境界の例（`names = "show"`）。逐語を外した抜き書き、不在の抜き書き（探した語と当たり）、別の所在、指示の引用、model の承認を数えた内訳 |
| `publication.hidden.example.json` | 境界の例（`names = "hide"`）。記録の `by` が null で、記入が種類と日付になる。`names` は公開物全体の設定なので、上の例とは別の公開物にした |
| `review.example.json` | review の JSON（`cite-bridge-review/1`、SPEC §5.2）の例。未承認の主張の引用と、書誌に無い文献を指す指示の引用。固める欄のほかの欄も、実際の出力のまま持つ |
| `make_examples.py` | 上の五つを作り直す（`python spec/make_examples.py`）。SPEC.md の例を直したときと、公開物か review の JSON の形を変えたときに走らせる。公開物の例は日付が走らせた日になるので、ID も変わる |

## 別の実装が確かめること

`vectors.json`:

- `whitespace` は、SPEC §4 の「空白」の 29 字の符号位置（16 進）である。言語の正規表現の空白は、この 29 字と一致しないことがある。この一覧を使う。
- `fingerprints` の各例について、SPEC §4 の規則で入力から `string` を作り、その UTF-8 の SHA-1 の先頭 8 桁が `fingerprint` と合うこと。
  `kind` は `verbatim`（逐語の指紋）、`sentence`（本文の指紋）、`evidence`（根拠の指紋）、`summary`（要約の指紋）のどれかである。
  `searched_terms` のある `summary` の例は不在の抜き書きで、逐語の代わりに探した語を使う（SPEC §4）。
- `publication` の `identity` の例について、`object` を SPEC §12.2 の規則で直列化した文字列が `string` と合い、その SHA-256 に `sha256-` を付けたものが `id` と合うこと。
- `publication` の `verbatim_sha256` の例について、`verbatim` から空白を除いた文字列が `string` と合い、その SHA-256 が `sha256` と合うこと。

`publication.example.json`:

- `format`・`spec`・`content`・`records` から計算し直した ID が、`id` と合うこと（SPEC §12.2）。
- `content` の値から計算し直した指紋（逐語、要約、本文、根拠）と `verbatim_sha256` が、書いてある値と合うこと（SPEC §4、§12.3）。
- `records` の各記録の指紋が、`content` の今の指紋と合うこと。承認の内訳（`decided_by` の `approvals` の `counted`）が、並んだ承認と合うこと（SPEC §12.5）。
- `records.coverage` の `total` が、`content_checked`・`source_only`・`excluded`・`unmarked` の和と合うこと。`counted` が true なら、`has_uncovered` が `unmarked` が 1 以上かどうかと合うこと（SPEC §8）。

公開物は元のファイル（`source/`）を添えない（SPEC §12）。`publication.files` の `included` はすべて false で、指紋だけが残っている。

`publication.boundaries.example.json` と `publication.hidden.example.json`:

上の `publication.example.json` の項目がすべて当たる。そのうえで、次の境界を通す（SPEC §12.1、§12.3〜§12.5）。

- 逐語を外した抜き書き（`doe2020#e1`）は `verbatim` が null で、`verbatim_sha256` を持つ。`verbatim_fingerprint` と `summary_fingerprint` は逐語を含む文字列から作るので、公開物だけでは計算し直せない。
  それを根拠に持つ引用（`c001`）の `evidence_fingerprint` も同じである。計算し直せない値は、記録の指紋との一致（上の最後の項目）だけを確かめる。逐語は、読み手が原本から写した文字列の `verbatim_sha256` と合うかで確かめる。
  文献 `doe2020` の `verbatim_published` は false で、`yamada2002`（抜き書きの無い、指示の引用の文献）は true である。
- 不在の抜き書き（`doe2020#e4`、`doe2020#e5`）は、`verbatim` と `verbatim_sha256` が null で、`searched_terms` に探した語を持つ。`verbatim_fingerprint` と `summary_fingerprint` は、探した語から計算し直せる（SPEC §4）。
  `e5` は探した語に当たりがあり、`derived.hits` を持つ。当たりのない `e4` は空の文字列である。
- 指示の引用（`c002`）は、`excerpts` が空、`evidence_fingerprint` が空の文字列で、`source` に書誌の key を持つ。承認の記録は並ばない。
- `derived.part_of_sentence` は、文の全体を写した `e1` で false、不在の抜き書き `e4`・`e5` で null である（SPEC §12.1）。
- `approval.count_model` が true の例では、承認（`reviewer`）が `model` で `family` が `other` であり、`decided_by` の `approvals` の `counted` が `model:other` を数える（書き手 `test` の系統 `acme` とは別）。
- `names = "hide"` の例では、記録の `by` がすべて null、`family` と `kind` は残り、記入（`written_by`）は種類と日付だけ（`model:acme 2026-01-02`）になる。`people` は空である。

cite-bridge の試験（`tests/test_vectors.py`）は、`vectors.json` が SPEC.md の例と同じであることと、上の項目が SPEC の文だけに従った計算で通ることを確かめている。
