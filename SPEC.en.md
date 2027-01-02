# cite-bridge data format specification

Japanese original: [SPEC.md](SPEC.md). This English version is a translation; the Japanese version is authoritative, and where the two differ, follow it.

This document is the authoritative definition of the formats of the files the tool reads and writes. Where it disagrees with the implementation (bridge.py and cite_bridge/), fix the implementation or this document so that they agree.
How to use and run the tool is in SKILL.md.

- Format version: 0.23.0 (`TOOL_VERSION` in cite_bridge/config.py). It is recorded in the manifest. What is frozen, how changes are made, and migration steps are in §11.
- Character encoding is UTF-8; line endings are LF.
- Japanese field names and values are canonical; English aliases are also accepted (§10). Internally everything is normalized to Japanese.
  In this translation, field names and values are given in Japanese with the English alias in parentheses, e.g. 逐語 (verbatim).

## 1. Files and owners

| File | Owner | Contents |
|---|---|---|
| Settings `bridge/bridge.toml` | The user | Paths, how to read the bibliography, approvers, mark format (§9) |
| Bibliography | The user (keyline / bibtex / csl-json) | Keys and their mapping to original PDFs and URLs. Sources that have a DOI carry it (below) |
| Excerpts `<excerpts>/<key>.md` | The writer (fields) and the tool (@ lines) | Verbatim text and summary of each passage of a source (§2) |
| Citations `<citations>` | The writer (fields) and the tool (@ lines) | Each citation in the manuscript (§3) |
| Extracted text `<text_dir>/<name>.txt`, web copies `<web_dir>/<key>.txt` | The tool | What is matched against (§2.2). Starts with a header (§2.4.1) |
| Decisions files, source-check requests, worksheets, drafts, candidates | The approval HTML / the writer / the tool | Human decisions and candidate making (§5–§7). Requests are handed to an external AI or a person (§5.1) |
| `applied.json`, `excluded.json` | The tool | Record of applied files; parentheses judged not to be citations (§7) |
| `judgments.jsonl` | The tool | Ledger of classifier judgments (§6.4) |
| `checkpoints/<UTC>.json` | The tool | Manifest (§8) |

A DOI is the first handle by which a reader gets the same source. When a source has a DOI, write it in the bibliography: in the doi field for BibTeX and CSL-JSON, and for keyline as
`https://doi.org/10.…` (or `doi:10.…`) in the bibliography line. The tool picks a DOI that starts with `10.` from the entry text and uses it in lower case (DOIs are case-insensitive).
check and grade count and report sources without a DOI (INFO; books and web sources have no DOI, so it is not a pending item).

Lines starting with `@` are written by the tool. Do not edit them by hand. The tool writes two kinds of lines: derived fields are rebuilt on every check, and record fields (§2.3, §3.3) are kept and never erased.
The 原本での確認 (source_check) field (§2.1) is written only by `confirm --source` or `apply` (it needs a fingerprint, so do not write it by hand).

A bibliography key is an identifying string; once used in an excerpt or a citation, do not change it. The key appears in the excerpt file name and heading, in excerpt IDs (`key#e1`),
in the citation fields `文献` (source) and `抜き書き` (excerpts), and in the evidence fingerprint (§4). Changing it breaks references, and every approval resting on that source returns to needing recheck.
The tool has no procedure for renaming keys. The year or name inside a key is only a label; do not fix it even if it drifts from the bibliography's edition or year.

## 2. Excerpts

One file per source. Under the heading `# <key>`, list blocks `## e1`, `## e2` … (IDs unique within the source).
Directly under the source heading, the tool writes `@格` (grade) and `@抽出` (text).

### 2.1 Written fields

| Field | Required | Value |
|---|---|---|
| 逐語 (verbatim) | Required | The range copied exactly as in the original. One line. Style rules do not apply |
| 強さ (strength) | Required | 観察 / 示唆 / 主張 / 一般化 / 条件付き (observation / suggestion / claim / generalization / conditional) |
| 要約 (summary) | Required | Written from the checked verbatim text. Nothing outside the original's range. Refer to other excerpts by ID (`e6`, `key#e6`) |
| 言っていないこと (not_said) | Required | What the original does not state. If it rests on another passage of the original, make that passage an excerpt too and refer to it by ID |
| 記入 (written_by) | Required | Who wrote it and the date |
| 原本での確認 (source_check) | When human check is needed (§2.2) | Checker, date, result, page and section, note (form below). Written by `confirm --source` or `apply` |
| 要約の確認 (summary_check) | Optional | Record that a person checked the summary, what it does not say, and the strength (and the translation, if there is one) (who and date). Written by `confirm` |
| 孫引き (secondary_source) | Optional | The original work the verbatim text cites. A bibliography key, or author and year (`山田（1996）`). Separate several with 「、」. English alias secondary_source |
| 訳 (translation) | Optional | When the verbatim text is in a language other than the manuscript's, the writer's (the citing author's) own translation of the verbatim text. One line. Not used for matching. The tool does not decide whether the translation fits the verbatim text; a person looks at it in the summary check. English alias translation |
| 別の所在 (alternate_location) | Optional | Page or section numbers by edition (the page in a translated edition, conventional section numbers and so on). Written by the writer. Separate several with 「、」. It does not change the derived location (§2.2) and is not used for matching. English alias alternate_location |
| 根拠の種類 (evidence_kind) | Optional | 文 / 表 / グラフ / 図 (text / table / chart / figure) |
| 探した語 (searched_terms) | Required for an absence excerpt | The terms searched for a topic the original is claimed not to mention. One line, separated with 「、」. Written in place of the verbatim text (see "Absence excerpts" below). English alias searched_terms |

根拠の種類 (evidence_kind) says what in the original the excerpt rests on. When omitted it is `文` (text). `図` (figure) covers figures and photographs. For a kind other than `文` (numbers in a table, a reading of a chart, a figure or photograph),
the machine cannot check the content of the evidence even when the characters of the verbatim text match the extracted text, so the excerpt needs a human check (§2.2).
A value outside the vocabulary is reported by check as pending (NOTE) and is not treated as non-text evidence. English alias evidence_kind.

An absence excerpt is the evidence for a claim that "the original does not mention this topic". It has `探した語` in place of `逐語`.
Its required fields are 探した語, 要約 and 記入 (searched_terms, summary, written_by); 強さ and 言っていないこと (strength, not_said) are optional. The summary says what the original does not mention.

- The writer lists every term, including spelling variants and translations (`雑音、ノイズ、noise`). The tool does not expand terms and does not read regular expressions.
- A block that has both `逐語` and `探した語` is treated as a verbatim excerpt, and check reports it as pending (NOTE). A term with no letter or digit cannot be searched, and is also reported as pending (NOTE).
- check also reports as pending (NOTE) a 探した語 with no term at all (only 「、」 and spaces), and a 探した語 containing `,` or `，` (the only separator is 「、」, so the text around `,` is searched as one term).
- A citation points to it by ID like any other excerpt (`key#e4`).
- For the check against the original, the result `一致` means "as the summary says, the original does not mention it (a hit, if any, has another meaning)", and `違う` means "the original does mention it", with the place in the note.
  The fingerprint of condition 4 below is made from the searched terms (§4).

Form of the 原本での確認 (source_check) value:

```
原本での確認: <確認者> <YYYY-MM-DD> <一致 | 違う> [<頁と節>]（<メモ>）
```

(That is: checker, date, result 一致 (matches) or 違う (differs), optional page and section, and a note in full-width parentheses.)

- The result is `一致` (the verbatim text is in the original as written) or `違う` (it differs from the original, or was not found). With `違う`, a note is required and holds the characters of the original.
- A record is valid only when all five of the following hold.
  1. The value fits the form: the first word is the checker, then the date, then the result.
  2. If there is an approvers list, the checker is in it. If there is none, the checker is not 「確認者不明」 (unknown checker).
  3. If the checker's kind is model, the checker is independent of the writer of the excerpt. The writer is the first word of the 記入 (written_by) value, up to a space or a full-width or half-width parenthesis.
     The checker is independent only when all three of the following hold.
     - The checker's name differs from the writer's.
     - The checker has a family (`model:<family>` in the approvers list; §9).
     - The writer is in the approvers list. If the writer is a model, the writer also has a family, and it differs from the checker's family.
     When the writer is unknown, not in the list, or has no family, independence cannot be told, so the checker is not independent. A human writer is independent of any family.
     Names and families are compared after NFKC normalization of full-width and half-width forms, ignoring letter case, and without leading and trailing spaces (`Claude` and `claude` are the same; the recorded characters are not changed).
     The same rule applies to summary checks, approvals (§3.2) and candidate acceptance (§6.3). For an approval, the approver is compared with every writer of the citation and of its evidence excerpts.
     The tool refuses to write a model's record that fails this rule. A record written by hand is not counted, and check reports the reason as a pending NOTE.
     A human checker may be the writer (a human is finally responsible, and a single author is expected).
  4. `@原本での確認時の指紋` (source_check_fingerprint, §2.3) equals the current fingerprint of the verbatim text (§4).
  5. The result is `一致`.
- Free-text records from 0.2.0 and earlier fit neither the form nor the fingerprint and are not valid. The tool does not rewrite old records. Check again and record again.
  When a new record has no note and an old record exists, `前の記録: <古い値>` (previous record: old value) is kept as the note.

### 2.2 Derived fields

照合 (match), 所在 (location), 節の種類 (section_kind), 前 (before), 含む文 (sentence), 後 (after), 他の文献で一致 (also_found_in).

- 照合 (match): 一致 / 正規化で一致 / 正規化で一致（句読点・記号が異なる） / 近似一致（重なり N%） / 照合不能（格）
  (identical / matches after normalization / matches after normalization (punctuation and symbols differ) / approximate (N% overlap) / cannot be matched (grade)). The values for an absence excerpt are below.
  Matching is done only within the extracted text bound to the key. A match in another source is shown only as a hint and is not used for matching.
- 所在 (location): page and section (`PDF 5頁目 / §3.3 …`, i.e. PDF page 5). Heading detection is an estimate.
- 節の種類 (section_kind): 序論 / 関連研究 / 方法 / 結果 / 議論 / 限界 / 結論 / 要旨 / 付録 / 参考文献 / 本論
  (introduction / related work / method / results / discussion / limitations / conclusion / abstract / appendix / references / body). Words can be added in the settings.
- 前 (before), 含む文 (sentence), 後 (after): as in the extracted text. Nothing is filled in.
- 要ヒューマンチェック (human_check; a derived field of excerpts, present only when there is a reason): the applicable reasons joined with 「、」. The reasons are: the match is approximate (「照合が近似一致」), not found by matching,
  cannot be matched (grade), OCR extraction, OCR text layer (with 「（PDF n頁目）」 when the page of the verbatim text is an OCR page), unreadable characters within the verbatim range, short verbatim text, and non-text evidence (with the kind, as in `文でない根拠（表）`).
  Short verbatim text (「逐語が短い」): matching found the verbatim text in the extracted text, and the text is short. A short text can match some place in the extracted text by chance; even if matching succeeds, the location is not guaranteed.
  If the text contains even one Japanese character (kana, kanji or a full-width character), it is short when it has 10 characters or fewer excluding spaces; otherwise, when it has 3 words or fewer separated by spaces.
  Non-text evidence (「文でない根拠」): the 根拠の種類 (§2.1) is 表, グラフ or 図. It does not depend on the result of matching, and is added even when the verbatim text matches the extracted text.
  The field shows that matching against the extracted text is not enough to rely on the verbatim text being as in the source. It stays regardless of records; whether the check is done is decided by the 原本での確認 (source_check) record (§2.1).
  A misplaced page break (extraction diagnosis 2, §2.4.2) is not a reason.
- The derived fields of an absence excerpt (§2.1) are only 照合 (match), 当たり (hits) and 要ヒューマンチェック (human_check). 所在, 節の種類, 前, 含む文 and 後 are not written.
  - 照合 (match): 当たりなし / 当たりあり（`<語> <数>、…`） / 照合不能（格） (no hits / hits (term and count) / cannot be matched (grade)). Each term is searched in the body of the extracted text bound to the key (the whole text without its header).
    Both the term and the body go through NFKC, are lower-cased and keep only letters and digits (the loosest level of verbatim matching; punctuation and whitespace differences are ignored), and occurrences are counted as substrings. Overlapping occurrences are not counted.
    The search leans toward finding too much. A false hit only goes to a person's check; it never hides a mention.
  - 当たり (hits; English alias hits): written only when there are hits. Its form is `<語>：<所在>、<所在>；<語>：…` (term, then locations), with the first 3 places per term and `（ほか N）` (N more) for the rest.
  - Human-check reasons: 「探した語に当たりがある」 (a searched term has hits), 照合不能（格） (no extracted text, or an extracted text whose grade is not machine-checkable, §2.4), OCR extraction, OCR text layer (without a page, because the whole source is the target), non-text evidence (when the evidence kind is 表, グラフ or 図; characters inside a figure do not appear in the extracted text, so this is added even with no hits).
  - The machine counts an absence as checked only when the grade is machine-checkable and there are 0 hits. Characters inside figures and mentions that do not use the terms cannot be searched. What the tool guarantees is only that "the listed terms are not in the extracted text";
    whether the original does not mention the topic is judged by the one who checks the summary and the one who approves.

### 2.3 Record fields

- `@要約の確認時の指紋` (summary_check_fingerprint): the fingerprint of the excerpt (§4) at the time of the summary check. When the fields change, 「確認し直す」 (check again) is reported.
- `@原本での確認時の指紋` (source_check_fingerprint): the fingerprint of the verbatim text (§4) at the time of the check against the original. Editing the verbatim text invalidates the record, and the human check remains (the NOTE says 「確かめた後に逐語が変わった」, the verbatim text changed after the check).
  Written by the tool in `confirm --source` and `apply`. English alias source_check_fingerprint.

### 2.4 Source grades

Decided by the tool from the material the bibliography points to and the state of the extracted text.

PDF所持（抽出あり）/ PDF所持（OCR の抽出）/ PDF所持（OCR の文字の層）/ PDF所持（抽出が化けている 等）/ PDF所持（抽出なし）/
Web 写し（保存あり）/ Web 資料（写しなし）/ 未入手 / 書誌に無い
(PDF held (extracted) / PDF held (OCR extraction) / PDF held (OCR text layer) / PDF held (garbled extraction etc.) / PDF held (not extracted) /
web copy (saved) / web source (no copy) / not obtained / not in bibliography).
Only "抽出あり" (extracted) and "Web 写し" (web copy) can be matched by machine. An OCR extraction is marked by the header `<!-- ocr`, and its matches are often approximate.
An OCR text layer (an extraction containing pages listed in the header's ocr_pages) is not counted as machine-checkable either.
Whether an extraction is readable (garbled extraction, etc.) is judged from the body alone; the language of the bibliography line is not used. If Japanese characters (only kana and kanji are counted here, not full-width symbols or alphanumerics) make up 20% or more, it is taken as readable Japanese text;
otherwise the letters in Latin-script words (accented Latin letters included) must make up 20% or more of the body, and the share of frequent English words (including those added with `detect.common_words`) must also be high enough (whitespace is not counted).
The PDF name in the bibliography and the names of the extracted text and the PDF in the folders are compared after normalizing to Unicode NFC.

### 2.4.1 Header of extracted text

Extracted text written by extract starts with the following header, then one line break, then the body. The header is not matched against (it is replaced by spaces before normalization).
Pages of the body are separated by form feed characters. A form feed inside the text of one page is replaced with a line break (so that the page numbers of later locations do not shift).

```
<!-- extract
pdf: <設定の pdf_dir からの PDF のファイル名>
sha256: <PDF のバイト列の sha256（16進）>
pages: <PDF の頁の数>
ocr_pages: <OCR の文字の層と判定した頁。例 1-7、2,5-6。該当が無ければこの行は無い>
body_sha256: <本文の sha256（16進）>
extractor: pymupdf <版>
extracted: <YYYY-MM-DD>
-->
```

(pdf: the PDF file name relative to pdf_dir in the settings; sha256: the sha256 (hex) of the PDF bytes; pages: the number of pages of the PDF; ocr_pages: the pages judged to be an OCR text layer, e.g. 1-7 or 2,5-6, omitted when there are none; body_sha256: the sha256 (hex) of the body; extractor: pymupdf and its version; extracted: the date.)

- Key and value lines are read with `^(\w+): (.*)$` (the same way as the header of web copies).
- `extract --header-only` adds a header made from the PDF to extracted text that has none (the body is unchanged). That header has `extractor: 不明（頭書きは後から足した）` (unknown; header added later) and, in place of `extracted:`, `annotated: <YYYY-MM-DD>`.
- `body_sha256` is the fingerprint of the body when the header was written: what remains after the one line break that follows the header, with line breaks normalized to LF, in UTF-8. It is there to find later changes to the body even without the PDF (diagnosis 5).
  It does not show that the body is as in the PDF. For a header added with `extract --header-only`, it is the fingerprint of the body at that time. The fingerprint can be rewritten too, so this prevents accidents, not misuse.
- For extracted text in which a person corrected OCR errors and the like, change the start of the header to `<!-- ocr`. The grade becomes 「PDF所持（OCR の抽出）」 (PDF held, OCR extraction) and its excerpts get the human-check mark (§2.2). `file` in a published package (§12.1) becomes null. `extract --force` does not rebuild `<!-- ocr` text (to rebuild it, delete the file and then run extract).
- A page belongs to an OCR text layer when it meets both: (1) invisible characters (render mode 3) make up half or more of its characters; (2) images cover 80% or more of the page area.

### 2.4.2 Extraction diagnoses

Only breakages of extracted text with a known fix are diagnosed. Web copies and `<!-- ocr` text are not diagnosed.

| No. | Condition | Message | Where |
|---|---|---|---|
| 1 | The PDF is in the folder and the extracted text has no header | 頭書きが無い（extract --header-only で足す） (no header; add with extract --header-only) | NOTE of check |
| 2 | The header's pages differs both from the number of pages (not counting trailing empty pages) and from the number of form feeds in the body + 1 | 頁の区切りが PDF と合わない（extract <key> --force で作り直す） (page breaks do not match the PDF; rebuild with extract <key> --force) | NOTE of check |
| 3 | The PDF is in the folder and its sha256 differs from the header's sha256 | 抽出の後に PDF が替わった（extract <key> --force で作り直す） (the PDF changed after extraction; rebuild with extract <key> --force) | NOTE of check |
| 4 | Unreadable characters in the body (replacement characters, private use area, cid) exceed 1 per 1,000 characters excluding spaces | 読めない字 N（置換文字・私用領域・cid） (N unreadable characters) | INFO of check |
| 5 | The header has body_sha256 and it differs from the fingerprint of the body | 本文が、抽出したときから変わっている（extract <key> --force で作り直す。人が直したものを使うなら、頭書きの <!-- extract を <!-- ocr に替える） (the body has changed since extraction; rebuild with extract <key> --force, or, to use text corrected by a person, change <!-- extract in the header to <!-- ocr) | NOTE of check |

- Diagnoses 1 and 3 are given only when the PDF is in the folder.
- Diagnosis 5 is given even without the PDF. It is not given for extracted text whose header has no `body_sha256` (made by 0.18.0 or earlier).
  It is not written in `@抽出の診断`. If it were, check right after an edit would report the ERROR that derived fields are outdated, and everyday commits would stop too.
- Only when there is a diagnosis, `@抽出の診断: <messages joined with 「；」>` is written among the derived fields of the excerpt (English alias extraction_diagnosis). It also appears in grade and in the propose worksheet.
- Characters of diagnosis 4 that fall within the verbatim range become the human-check reason 「逐語の範囲に読めない字」 (unreadable characters within the verbatim range, §2.2).
- An absence excerpt of a source with diagnosis 4 gets the human-check reason 「抽出に読めない字」 (unreadable characters in the extraction) wherever those characters are (§2.2).

### 2.4.3 Comparing with the PDF again

`extract --verify [<key> ...]` compares extracted text with text made again from the PDF. It writes nothing. Differences in whitespace are ignored (page breaks are covered by diagnosis 2).
For each source that differs, it prints how many lines on each side are found nowhere in the other, the lines found only in the extracted text (the first three, with pages), and the IDs of excerpts whose verbatim text is found in the current extracted text but not in the text made again (after evening out end-of-line hyphens, character forms, and differences in punctuation and symbols, as in matching).
A difference does not always mean an edit. Text extracted outside cite-bridge and a different version of pymupdf also cause differences. For this reason it is not part of check and never becomes a pending item. `<!-- ocr` text and web copies are not compared.

## 3. Citations

Under the heading `# 引用`, write `対象: <path to the manuscript>` (target), then list blocks `## c001`, `## c002` … (the IDs of the marks in the manuscript).
Put a mark right after the citation in the manuscript (〔c001〕 by default). Each ID has one mark in one place.
Put the mark before the 「。」 or period that ends the sentence. A mark placed after it leaves a citation whose text is only the mark, and check reports it as awaiting confirmation.
check also reports it as awaiting confirmation when nothing with letters (kana, kanji, Latin letters and the like) is left in the sentence after removing the mark and the contents of parentheses （） and () that do not contain a mark (only a footnote number, only a source parenthesis).
The fingerprint of the sentence and the quotation check look only at the one sentence containing the mark. When a sentence outside it, in the same paragraph (`manuscript.paragraph`), is contained in the verbatim text of the evidence (compared keeping letters and digits only; sentences with their own mark are left out, as are sentences whose kept characters include no letter or are only one character), check reports it as awaiting confirmation.
It goes away when the quotation is put inside 「」 within that one sentence, or when that sentence gets its own mark. Neighboring paragraphs are not looked at. A sentence whose notation or extracted characters differ from the verbatim text is not caught.

### 3.1 Written fields

| Field | Required | Value |
|---|---|---|
| 種類 (kind) | Required | 指示 / 主張 (pointer / claim) |
| 文献 (source) | Required for a pointer | A bibliography key |
| 抜き書き (excerpts) | Required for a claim | `key#e1, key#e2` (comma separated) |
| 理由 (reason) | Required for a claim | What this citation shows |
| 解釈 (interpretation) | Optional | Interpretation added by the writer. States the difference from the original |
| 人の読み (human_reading) | Optional | Follows the rules of §4. A reading, not in the words of the original, that a person puts into the sentence |
| 人の読みの記入 (human_reading_by) | Required when there is a human reading | The person who wrote it and the date |
| 原文との差 (diff) | Required for a claim | 一致 / 言い換え / 限定つき一般化 / 外挿 (identical / paraphrase / qualified_generalization / extrapolation) |
| 引用でない句 (not_quotes) | Optional | Phrases inside quotation marks that are not verbatim from the original. Separated by `／`, with reasons in parentheses |
| 記入 (written_by) | Required for a claim | Who wrote it and the date |
| 承認 (approval) | Required for a claim | 未 (none) / `<approver> <date>` / 差し戻し (returned) |
| 承認の理由 (approval_note) | Optional | The substance of the judgment |
| 差し戻しの理由 (returned_reason) | Required when returned | |
| 指摘 (remarks) | Optional | Remarks on the manuscript itself. Separate from the judgment. Not part of any fingerprint |

An extrapolation stays pending, and is resolved only when the sentence is qualified or rewritten as the writer's own claim.

A pointer citation (one that only names a work or mentions that it exists) needs only the `文献` (source) key, present in the bibliography. In citation practice, it is enough that the referenced work is in the bibliography; the content is not matched.
A reason, written_by and approval are not required. If written, they appear in the review material, but their absence does not make the citation pending. Pointer citations have no approval state; check counts them as 「指示」 (pointer).

### 3.2 Approval states

They apply to claim citations. There are five: 未承認 / 承認済 / 要再確認 / 差し戻し / 差し戻し後に直された (not approved / approved / needs recheck / returned / fixed after return). The tool decides them by comparing the records of §3.3 with the current fingerprints.

- 承認済 (approved): the fingerprint at approval equals the fingerprint of the current sentence, and the evidence fingerprint at approval equals the current evidence fingerprint
  (an old approval without an evidence record looks only at the sentence). When the settings have an approvers list, the approver must also be human in that list (or, when the setting `approval.count_model` is true, a model independent of the writer).
  An approval by someone listed as model is kept in the record; when `approval.count_model` is false (the default) it is counted as not approved, and check reports a pending NOTE 「承認を数えない」 (approval not counted). When it is true, an approval by a model independent of the writer (condition 3 of §2.1) counts as approved. Whether the source supports the claim rests on the judgment of whoever approved it (when false, a person's approval guarantees it).
  Without a list the kind is unknown, so the approver's name does not matter. Checks against the original (§2.1) and summary checks accept a model checker independent of the writer (outside this rule).
  review (md, JSON) and the approval HTML count approvals in the same way as check. A citation whose approval is not counted (an approval by someone listed as model, or by a model not independent of the writer, condition 3 of §2.1) gets the state 未承認 (not approved), with 「承認を数えない（<reason>）」 (approval not counted) as the detail, and is in the default pending list.
  A citation whose approval is not counted has the field `model_approval` in review's JSON (null for a counted approval, not approved and sent back). Its contents are `{by, date, note, why, text, evidence, approved_text}`:
  who approved and when, the approval reason, why it is not counted, whether the text and evidence at approval match the current ones (合う matches / 変わった changed / 記録が無い no record), and `@承認時の本文` (approved_text) only when the text changed. It is also present when the text changed afterwards and the citation became 要再確認 (needs recheck).
  An approved citation has the field `approved_by` in review's JSON, `{by, kind, family}` (kind and family are null when not in the list; null for a citation that is not approved).
  When `approval.count_model` is true, the approver's kind (a person / a model and its family) is shown in check's count of approved citations, and in the state in review's md and the approval HTML.
  When the kind is looked up in the list, differences of full-width and half-width, and of upper and lower case, in the name are ignored.
- 要再確認 (needs recheck): the sentence or the evidence changed after approval.
- 差し戻し (returned): the fingerprint and evidence at the return equal the current ones (the writer has not fixed it yet). If they differ, the state is 「差し戻し後に直された」 (fixed after return), waiting for approval.

### 3.3 Record fields

`@承認時の指紋` (approved_fingerprint), `@承認時の本文` (approved_text), `@承認時の根拠` (approved_evidence), `@差し戻し時の指紋` (returned_fingerprint), `@差し戻し時の根拠` (returned_evidence). The tool writes them at approval and at return.

## 4. Fingerprints and human readings

A fingerprint is made from the string in the table below: encode it as UTF-8, take its SHA-1, and keep the first 8 digits of the hex form (lower case).

| Fingerprint | String |
|---|---|
| Sentence fingerprint | The sentence that contains the citation, without marks and HTML comments, with whitespace removed. It includes the inside of source parentheses, so changing how the parenthesis is written also leads to recheck |
| Evidence fingerprint | The IDs written in the citation's `抜き書き` (excerpts) field (including the key) sorted, each as `<ID>\t<verbatim>`, joined by line breaks. If there is a human reading, `\n人の読み\t<human reading>` is appended |
| Summary fingerprint | The excerpt's 逐語, 強さ, 要約 and 言っていないこと (verbatim, strength, summary, not_said), in this order, joined by line breaks. Only when there is a 孫引き (secondary_source), `\n孫引き\t<secondary source>` is appended (otherwise nothing is appended). Only when there is a 訳 (translation), `\n訳\t<translation>` is appended after that (otherwise nothing is appended). Only when the 根拠の種類 (evidence_kind) is not `文`, `\n根拠の種類\t<evidence kind>` is appended after that (nothing is appended when it is omitted or `文`). 別の所在 (alternate_location) is not included |
| Verbatim fingerprint | The verbatim text with whitespace removed. Compared with the fingerprint at the check against the original (§2.3) |

For an absence excerpt (§2.1), the evidence fingerprint, the summary fingerprint and the verbatim fingerprint all use the value of 探した語 (searched_terms) in place of the verbatim text. 強さ and 言っていないこと in the summary fingerprint are empty when absent.

The string is built as follows. An implementation other than cite-bridge gets the same fingerprints by following these rules.

- Removing whitespace means removing all of these 29 characters: U+0009 to U+000D, U+001C to U+001F, U+0020, U+0085, U+00A0, U+1680, U+2000 to U+200A, U+2028, U+2029, U+202F, U+205F, U+3000.
  U+FEFF is not removed (in some languages the whitespace class of regular expressions includes this character and leaves out U+0085 and U+001C to U+001F).
- Whitespace is removed from each value on its own (the sentence, the verbatim text, the searched terms, the strength, the summary, not_said, the human reading, the secondary source, the translation, the evidence kind). The tab (U+0009) and the line break (U+000A) that join the values stay. Nothing is removed from an ID.
- Apart from removing whitespace, no character is changed. There is no Unicode normalization and no case folding.
- A value is the field's value with the whitespace at both ends removed. A value written with a value alias (§10) is turned into the Japanese value first (`observation` becomes `観察`).
- `人の読み`, `孫引き`, `訳` and `根拠の種類` are fixed words inside the string. They stay the same when the field names are written with their English aliases.
- The IDs of the evidence fingerprint are the characters written in the citation's `抜き書き` field, sorted by Unicode code point (`key#e10` comes before `key#e2`). When there is no excerpt with that ID, its verbatim text is empty.
- For the sentence fingerprint, only the calculation after the sentence is cut out is defined here. How the sentence is cut out and the form of the mark depend on the settings (`manuscript` in §9).

A fingerprint is for noticing a change. It has only 32 bits, and another string with the same fingerprint can be computed, so it is not strong enough to prevent tampering.

Examples of inputs and fingerprints. `string` is the string before SHA-1. `sentence` is the sentence after its marks are removed, and `excerpts` maps IDs to verbatim texts (for an absence excerpt, to its searched terms). An example with `searched_terms` is an absence excerpt.

```json
[
 {"kind": "verbatim", "verbatim": "Trust  is built　slowly.", "string": "Trustisbuiltslowly.", "fingerprint": "27797cc1"},
 {"kind": "sentence", "sentence": "先行研究は 信頼の形成を論じた（Doe 2020）。", "string": "先行研究は信頼の形成を論じた（Doe2020）。", "fingerprint": "78c5e4cd"},
 {"kind": "evidence", "excerpts": {"doe2020#e2": "Trust is built slowly.", "doe2020#e10": "信頼は ゆっくり築かれる。"}, "human_reading": "", "string": "doe2020#e10\t信頼はゆっくり築かれる。\ndoe2020#e2\tTrustisbuiltslowly.", "fingerprint": "99be9079"},
 {"kind": "evidence", "excerpts": {"doe2020#e2": "Trust is built slowly.", "doe2020#e10": "信頼は ゆっくり築かれる。"}, "human_reading": "doe2020#e2 は 条件つきの主張と読む", "string": "doe2020#e10\t信頼はゆっくり築かれる。\ndoe2020#e2\tTrustisbuiltslowly.\n人の読み\tdoe2020#e2は条件つきの主張と読む", "fingerprint": "24f6f2fd"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。", "fingerprint": "6e98a8a3"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "山田（1996）、 doe2019", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。\n孫引き\t山田（1996）、doe2019", "fingerprint": "57652cea"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "", "translation": "信頼は ゆっくり築かれる。", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。\n訳\t信頼はゆっくり築かれる。", "fingerprint": "6bf2ea40"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "山田（1996）、 doe2019", "translation": "信頼は ゆっくり築かれる。", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。\n孫引き\t山田（1996）、doe2019\n訳\t信頼はゆっくり築かれる。", "fingerprint": "88d2ed37"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "", "evidence_kind": "文", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。", "fingerprint": "6e98a8a3"},
 {"kind": "summary", "verbatim": "Trust is built slowly.", "strength": "観察", "summary": "信頼の形成は 遅い。", "not_said": "速さの原因は述べていない。", "secondary_source": "", "evidence_kind": "表", "string": "Trustisbuiltslowly.\n観察\n信頼の形成は遅い。\n速さの原因は述べていない。\n根拠の種類\t表", "fingerprint": "03546877"},
 {"kind": "summary", "verbatim": "", "searched_terms": "latency、 遅延", "strength": "", "summary": "応答の遅延には 触れていない。", "not_said": "", "secondary_source": "", "string": "latency、遅延\n\n応答の遅延には触れていない。\n", "fingerprint": "885fa80a"},
 {"kind": "evidence", "excerpts": {"doe2020#e2": "Trust is built slowly.", "doe2020#e4": "latency、 遅延"}, "human_reading": "", "string": "doe2020#e2\tTrustisbuiltslowly.\ndoe2020#e4\tlatency、遅延", "fingerprint": "dfea40cc"}
]
```

### 4.1 Rules for human readings

Human judgments (approval, return) are the person's authority, but a reading that goes into the sentence needs a supporting excerpt. A reading not in the words of the original is not moved into the sentence without showing its supporting excerpt.

- The writer is a person. When the settings have an approvers list, the writer must be of kind human.
- It points to a supporting excerpt: the reading contains one or more IDs of the excerpts listed in this citation's `抜き書き` (excerpts) (`e6` or `key#e6`).
  A reading that points to a nonexistent ID, or to an ID not among this citation's excerpts, is refused.
- The reading is part of the evidence fingerprint. Editing it after approval returns the citation to needing recheck.

## 5. Decisions file (`cite-bridge-decisions/1`)

JSON saved by the approval HTML. `apply` reads it and writes the decisions.

```json
{"format": "cite-bridge-decisions/1", "manuscript": "<原稿のパス>", "generated": "<HTML を作った時刻>", "by": "<判断した者>",
 "saved": "<保存時刻 ISO>",
 "decisions": [{"id": "c001", "action": "approve | send_back | ''", "note": "理由", "remark": "指摘",
                "fingerprint": "<HTML を作った時の本文の指紋>", "evidence": "<同、根拠の指紋>"}],
 "candidates": [{"id": "<item>", "action": "accept | reject", "note": "理由", "cfp": "<候補の指紋>"}],
 "confirms": [{"id": "key#e1", "fingerprint": "<要約の指紋>"}],
 "source_checks": [{"id": "key#e1", "fingerprint": "<逐語の指紋>", "result": "一致 | 違う", "page": "", "note": ""}]}
```

(manuscript: path to the manuscript; generated: when the HTML was made; by: who decided; saved: ISO time of saving; note: reason; remark: remarks;
fingerprint and evidence: the sentence and evidence fingerprints when the HTML was made; cfp: the candidate fingerprint; in confirms, the summary fingerprint; in source_checks, the verbatim fingerprint.)

- confirms can point to any excerpt, not only the evidence of citations, including excerpts used by no citation (the approval HTML's 「引用に使われていない抜き書き」, excerpts not used by any citation).
- A return and a rejection require a note.
- apply writes only entries whose fingerprints at the time the HTML was made match the current ones (others are skipped with the reason).
- check marks it as pending when the Downloads folder holds a decisions file for this manuscript whose `saved` is newer than that of the last one applied.
- `by` must be in the approvers list. A name not in the list is refused.
- `source_checks` (optional) are records of checks against the original (§2.1). Only those whose fingerprint matches the current verbatim fingerprint are written, under the name in `by`. Others are not written, and the reason is given.
  When the result is `違う`, the note must hold the characters of the original.

### 5.1 Source-check request (`cite-bridge-source-checks/1`)

Written by `review --source-checks --json`. It lists the excerpts that need human check and still wait for a check against the original, whether or not a citation uses them.
An external AI or a person receives it and answers with a decisions file in the form of `answer_example`. The tool does not call external AIs.

```json
{"format": "cite-bridge-source-checks/1", "manuscript": "<原稿のパス>", "generated": "<作った時刻>",
 "instructions": "<道具が持つ定型の文（各件の逐語を原本で確かめ、結果と原本の字を答える）>",
 "answer_example": {"format": "cite-bridge-decisions/1", "manuscript": "<原稿のパス>", "generated": "<作った時刻>", "by": "<名前>",
                    "saved": "<ISO 時刻>", "decisions": [], "candidates": [], "confirms": [],
                    "source_checks": [{"id": "<id>", "fingerprint": "<fingerprint>", "result": "一致", "page": "", "note": ""}]},
 "items": [{"id": "key#e1", "reasons": "<要ヒューマンチェックの理由>", "verbatim": "<逐語>", "location": "<所在>",
            "fingerprint": "<逐語の指紋>", "grade": "<格>", "evidence_kind": "<根拠の種類。文 / 表 / グラフ / 図>",
            "alternate_location": "<別の所在。無ければ空の文字列>",
            "searched_terms": "<探した語。不在の抜き書きでなければ空の文字列>", "hits": "<当たり。無ければ空の文字列>", "page_image": "<--images の PNG のパス、無ければ null>",
            "record": "<今の原本での確認の値>", "problem": "<問題の文（§2.1 の五つの条件のどれに欠けるか）>", "written_by": "<記入>"}]}
```

(instructions: fixed text held by the tool (check each item's verbatim text against the original and answer the result and the original's characters); reasons: the human-check reasons; verbatim, location, fingerprint, grade, evidence_kind: of the excerpt; alternate_location: the excerpt's 別の所在, or an empty string; searched_terms: the 探した語 of an absence excerpt, or an empty string; hits: its 当たり, or an empty string;
page_image: path of the PNG from --images, or null; record: the current source_check value; problem: which of the five conditions of §2.1 is missing; written_by: the excerpt's 記入.)

- The answer's `by` is a name listed as model in the approvers list. A model with the same name or the same family as the excerpt's writer (written_by) cannot answer (condition 3 of §2.1).
- The answer is written by `apply`. Only those whose fingerprint matches the current verbatim fingerprint are written (source_checks of §5).
- An item for an absence excerpt (§2.1) has an empty string in `verbatim` and its searched terms in `searched_terms`. Its `fingerprint` is made from the searched terms (§4).
  The answer's result is `一致` when the original does not mention the topic and `違う` when it does.

### 5.2 The review JSON (`cite-bridge-review/1`)

Written by `review --json`. It is the form read by external displays (a diff review, for example); the tool does not read it back. By default it lists only the citations waiting for review; `--all` lists every citation.
The example below shows only the frozen fields. The actual output has other fields too.

```json
{"format": "cite-bridge-review/1", "manuscript": "<原稿のパス>",
 "citations": [{"id": "c001", "state": "未承認", "sentence": "<印を含む本文の文>", "fingerprint": "<本文の指紋>", "evidence_fp": "<根拠の指紋>",
                "errors": [], "notes": [{"code": "unapproved", "text": "<check の文>"}],
                "evidence": [{"id": "key#e1", "verbatim": "<逐語>", "searched_terms": "", "strength": "<強さ>", "summary": "<要約>",
                              "not_said": "<言っていないこと>", "secondary": "", "translation": "", "alternate_location": "",
                              "evidence_kind": "文", "written_by": "<記入>", "source_check": "", "summary_checked": null,
                              "check_ok": false, "verbatim_fp": "<逐語の指紋>", "summary_fp": "<要約の指紋>"}]}]}
```

Frozen fields:

- `format`, `manuscript`, and `citations` at the top level. `citations` is in manuscript order.
- For a citation: `id`, `state` (未承認 = not approved / 承認済 = approved / 要再確認 = needs re-review / 差し戻し = sent back / 差し戻し後に直された = fixed after send-back / 指示 = pointer), `sentence`, `fingerprint` (the sentence fingerprint), `evidence_fp` (the evidence fingerprint; empty string for a pointer citation and for a citation whose kind is outside the vocabulary), `errors`, `notes`, `evidence` (empty list for a pointer citation). How fingerprints are made is in §4.
- `code` and `text` of the elements of `errors` and `notes`. What is frozen is the name and meaning of `code`; the wording of `text` (the message of check as it is, for display) is not.
- `id` of an element of `evidence`. When the excerpt does not exist, the element has only `id` and `missing` (true). Otherwise it has `verbatim`, `searched_terms`, `strength`, `summary`, `not_said`,
  `secondary`, `translation`, `alternate_location`, `evidence_kind`, `written_by`, `source_check` (the value of the check against the original), `summary_checked` (the value of a valid summary confirmation, or null),
  `check_ok` (whether the check against the original is valid), `verbatim_fp`, `summary_fp`.

Fields that are not frozen (for reference; they may change without a version bump):

- For a citation, `line`, `section`, `paragraph` (they move with the manuscript version) and any other field not listed above.
- For `evidence`, values the tool derives such as `location`, `match`, `grade`, `hits`, `needs_check`, and any other field not listed above.
- At the top level, `candidates`, `excerpts_only`, the classifier verdict fields, and any other field not listed above.

The issue codes are as follows. Only issues attached to a citation block are listed here; issues about excerpts, sources, or the manuscript as a whole are printed by `check` and do not appear here. `orphan_block` is also printed only by `check` and does not appear in `citations` of `review --json`, because the block has no mark in the manuscript.
Adding a code is a change to the frozen range (§11.2). A reader must not fail on a code it does not know.

| code | list | meaning |
|---|---|---|
| `duplicate_block_id` | notes | duplicate citation block ID |
| `orphan_block` | errors | the block has no mark in the manuscript |
| `duplicate_mark` | errors | the manuscript has the same mark more than once |
| `invalid_kind` | errors | `種類` is outside the vocabulary |
| `mark_only_sentence` | notes | the sentence is only the mark, or only numbers or parentheses (§3) |
| `pointer_source_unknown` | errors | the source of a pointer citation is not in the bibliography |
| `pointer_key_mismatch` | errors | the key of the manuscript mark does not match `文献` |
| `excerpt_key_mismatch` | errors | the key of the manuscript mark does not match the excerpts' source |
| `no_excerpt` | errors | a claim citation has no excerpt |
| `excerpt_missing` | errors | an excerpt named in `抜き書き` does not exist |
| `field_ref_missing` | errors | an excerpt referred to by `理由` or `解釈` does not exist |
| `empty_field` | errors | a required field is empty |
| `human_reading_no_writer` | errors | `人の読み` has no `人の読みの記入` |
| `human_reading_writer_not_human` | errors | the writer of `人の読み` is not a human |
| `human_reading_no_anchor` | errors | `人の読み` points to no excerpt ID |
| `human_reading_ref_missing` | errors | an excerpt referred to by `人の読み` does not exist |
| `human_reading_ref_not_in_evidence` | errors | an excerpt referred to by `人の読み` is not among the citation's evidence |
| `human_reading_writer_only` | errors | only `人の読みの記入` is present |
| `invalid_diff` | errors | `原文との差` is outside the vocabulary |
| `quote_not_in_verbatim` | errors | a quoted phrase in the sentence is not in the verbatim text |
| `outside_sentence_in_verbatim` | notes | a sentence outside the citation's sentence is in the verbatim text (§3) |
| `approval_not_counted` | notes | the approval is not counted as approved (§3.2) |
| `unapproved` | notes | not approved |
| `changed_after_approval` | notes | the sentence or the evidence changed after approval |
| `sent_back` | notes | sent back, waiting for a fix |
| `fixed_after_send_back` | notes | fixed after being sent back |
| `approver_unlisted` | notes | the approver is not in the approver list |
| `evidence_needs_source_check` | notes | the evidence needs a human check and has no check against the original |
| `extrapolation` | notes | `原文との差` is extrapolation |

## 6. Making candidates

Sources without a mark are turned into candidate excerpts and citations. The authoritative candidates live in `<candidates>/`, and are not put into the excerpt and citation files until a person accepts them.

### 6.1 Worksheet (`cite-bridge-work/1`, written by `propose`)

`{format, manuscript, generated, items:[{item, line, section, paren, nth, sentence, fingerprint, clause, keys}]}`.
item is an ID made from "the sentence fingerprint, the parenthesis, and which occurrence of the same parenthesis in the sentence"; it does not change while the sentence does not change.
keys are key candidates, with the match against the bibliography, the grade, the top sentences of the source, and existing excerpts of the same source.

### 6.2 Drafts (`cite-bridge-drafts/1`, written by the writer and checked by `propose --load`)

`{format, items:[{item, kind, key, 理由, 記入, …}]}`.

- Pointer: `kind: 指示`, `key`, `理由`, `記入`.
- Not a citation: `kind: 引用でない`, `理由`, `記入`. On acceptance, the parenthesis is added to `excluded.json` (§7).
- Claim: `kind: 主張`, `key`, `excerpts`, `理由`, `解釈`, `原文との差`, `記入`.
  `excerpts` is a list; an existing excerpt is `{use: "e3"}`, a new one is
  `{sentences: [a, b], from?, to?, 強さ, 要約, 言っていないこと}` (from a to b, up to 6 consecutive sentences of the source).
  The writer does not write the verbatim text; the tool copies it from the sentence range of the source.

The check refuses when: the key is not in the bibliography, the range is not in the source, the sentence fingerprint changed after the worksheet, the source text changed after the worksheet,
the copied verbatim text does not match in the source, or a required field is empty.

### 6.3 Candidates (`cite-bridge-candidates/1`)

`{format, items:{<item>: {item, kind, 理由, 記入, line, section, paren, nth, sentence, fingerprint, key, excerpts, status, loaded, decided}}}`.
status is pending / accepted / rejected. decided is `{by, date, cid}` on acceptance (the ID of the accepted citation) and `{by, date, reason}` on rejection.

Accepting writes the new excerpts and citation, records the approval and the summary check at the same time, and puts a mark in the manuscript sentence.
It is refused if the sentence fingerprint has changed. It is also refused if the one accepting is a model not independent of the candidate's writer (condition 3 of §2.1). A rejection (reject) needs a reason, and the next worksheet marks that item with `rejected_before`.

## 6.4 Classifier check

An external classifier independently assigns the bridge's closed vocabularies, and the result is compared with the records. It only raises flags; it does not change approval states.
Confidence (score) is for display and for the ledger, and is not used in any rule.

### Type definitions (`[[checks]]` in bridge.toml; defaults are `DEFAULT_CHECKS` in judge.py)

| Field | Required | Contents |
|---|---|---|
| type | Required | Name of the type (`cite.diff` etc.). A definition with the same name overrides the default |
| version | Required | Logical version |
| for | Required | `citation` (per citation) or `excerpt` (per excerpt) |
| question | Required | Wording of the question. The text of `about` goes into `{about}` |
| labels | Required | Closed choices. Include 「判定できない」 (cannot judge) |
| gloss | Optional | Short explanation per label (it becomes the wording of the classifier's choices) |
| materials | Required | Slot of material → field reference. `citation.sentence`, `citation.<field>`, `excerpt.<field>` |
| about | Optional | Field of the text being judged (e.g. `excerpt.言っていないこと`) |
| compare | One of the two | Field of the record to compare with. Not passed to the classifier |
| flag_on | One of the two | Labels to flag (when there is no record to compare with) |
| order | Optional | Used with compare. Groups of labels from light to heavy (e.g. `[["一致", "言い換え"], ["限定つき一般化"], ["外挿"]]`). Only judgments heavier than the record are flagged |
| on_disagree | Optional | Only `flag` (the default). An action that lowers the approval state does not exist yet |
| cleared_by | Optional | A field reference (e.g. `excerpt.孫引き`). When this field has a value, even a flag_on label gives the status 一致 (the record says the same thing). Cannot be used with compare |

The field reference `excerpt.<field>` covers the excerpt's 逐語, 前, 含む文, 後, 強さ, 要約, 言っていないこと and 孫引き. Types with `for = excerpt` cannot use `citation.*`.

### Judgment ledger (`bridge/judgments.jsonl`, append-only; a later line for the same item and type is newer)

```json
{"item": "cite:c007 | exc:key#e1", "type": "cite.diff", "version": 1, "spec": "<型の文面の指紋>", "mat": "<材料の指紋>",
 "label": "外挿", "score": 0.91, "scores": {"一致": 0.02, "…": 0.0}, "record": ["言い換え"], "status": "食い違い",
 "lang": "ja/en", "provider": "jev", "model": "jev-latest", "at": "2026-01-01T10:00:00"}
```

(spec: fingerprint of the type's wording; mat: fingerprint of the material.)

- lang is the language pair (`sentence/source` for citations, only the source for excerpts; detected in the same way as for eval sets below). It is not used for branching; it is kept for counting per language later.
  Comparison across languages is left to the provider; the tool does not translate.
- A judgment is fresh when version, spec and mat equal the current ones. When the material or wording changes it becomes outdated, and `classify` judges again.
- Unreadable lines are skipped: lines that are not UTF-8, lines that are not JSON, and JSON lines without item, type or label (strings). `check`, `checkpoint` and `classify` run to the end, and `check` reports the skipped line numbers as INFO (`判定の台帳の読めない行を <n> 行飛ばした（<行番号>）`, skipped n unreadable lines of the ledger (line numbers)). The ledger is not rewritten.
- status is the comparison with the record at the time of judgment: 一致 / 食い違い / 記録より軽い / 判定できない / 記録なし / 要確認 / 問題なし
  (agrees / disagrees / lighter than the record (for a type with order, a judgment lighter than the record) / cannot judge / no record (the compare field is empty) / needs attention (a flag_on label) / no problem).
  For a type with order, labels in the same group agree, and a judgment heavier than the record disagrees.
  Flags are 食い違い and 要確認. Comparison with the current record is given by `classify --list` and `review`.
- What is shown (`classify --list`, `review`, the classifier counts of `check` and `checkpoint`) is decided by comparing judgments with the current records (including cleared_by).
  Judgments outdated by a change of the type's wording or the material are not counted; only their number (K outdated judgments) is shown. The ledger's status stays as at the time of judgment.

### Eval set (`cite-bridge-eval/1`) and results (`cite-bridge-eval-result/1`)

```json
{"format": "cite-bridge-eval/1", "note": "…", "types": ["cite.diff"],
 "items": [{"id": "c001", "split": "tune"},
           {"id": "m01", "base": "c001", "split": "tune", "flag": ["cite.diff"], "level": 1, "mutation": "何をどう壊したか", "claim": "壊した本文の文"},
           {"id": "m01.en", "twin": "m01", "claim": "同じ内容を別の言語で書いた本文"}]}
```

(mutation: what was broken and how; claim: the broken sentence, or for a twin, the same content written in another language.)

- An item with only an id is an approved citation; it is correct that no type in types raises a flag.
- An item with flag is a mutation: a test item where the sentence of the base citation is replaced by claim. It is correct that the types listed in flag raise a flag (types not listed are not counted).
  The other parts of the material (verbatim text, surrounding sentences, record) are those of the base. claim goes neither into the manuscript nor into the citations file.
- evidence (a list of excerpt IDs) and record (record fields, e.g. `{"原文との差": "言い換え"}`) replace the base's material (optional).
  An item without base and with only evidence compares a sentence without a citation (such as the actual wording of an error found earlier) with those excerpts.
  evidence can use excerpts not used by any citation.
- level is the difficulty of the mutation (optional). Results are also counted per difficulty and per language pair. Write what the levels mean in the set's note.
- An item with twin has only a sentence (claim) that says the same as the twin item in another language, and inherits base, split, flag, level and mutation from the twin item.
  If the original is approved, base is the original's id. Flags of pairs that differ only in language are compared, and differing pairs are reported.
- Results are rows of `{variant, rep, item, split, lang, level, twin, type, label, status, record, margin, flagged, expected, ok, mutation}`.
  margin is the difference between the top two confidences, kept as a sign of ambiguity (not used in rules). It is not written to the ledger.
- lang is the language pair of sentence and source (`sentence/source`, e.g. `ja/en`; if the evidence's verbatim texts span several languages, `ja/en+ja`). Text containing kana or kanji is ja,
  text with only Latin letters is en (Western languages other than English are also counted as en). It is not written in the eval set; the tool detects it.
- `citation.出典` is the first author and year of the evidence source (derived from the bibliography). It is used in the question to name which part of the sentence to look at.

The contract of provider adapters, and the order in which the classifier key is read, are in docs/classifier.md.

## 7. Records of applying

- `applied.json`: `{<manuscript>: {last_saved, files:[{file, saved, sha256, by, applied, written, skipped, note?}]}}`.
  apply refuses the same file, and files saved before the last applied one (`--allow-older` applies them on purpose).
- `excluded.json`: `[{item, paren, nth, part, fingerprint, …}]`. Sources a person judged 「引用でない」 (not a citation). Not counted in coverage.
  `part` is the number (from 0) of the source within the parenthesis, for per-source items. For a parenthesis with one source it is null, and a record without `part` is treated as null. Matching uses (sentence fingerprint, parenthesis, nth, part).

## 8. Manifest (`cite-bridge-manifest/1`)

Written by `checkpoint` at a point that has passed `check --strict`. When there is an approvers list, `checkpoint --by <name>` is required, and the name must be human (the final submission is made by a person).

```json
{"format": "cite-bridge-manifest/1",
 "tool": {"name": "cite-bridge", "version": "0.23.0", "sha256": "<道具のソースの指紋>", "commit": "<道具のフォルダの最終コミット | null>", "dirty": false},
 "checkpoint": "<UTC 時刻>", "label": "",
 "git": {"head": "<HEAD>", "uncommitted": ["…"]},
 "files": {"config": {"path", "sha256"}, "bibliography": {…}, "manuscript": {…}, "citations": {…},
           "excerpts": {"<path>": "<sha256>"}, "texts": {"<path>": "<sha256>"}},
 "excerpts": {"total": 0, "match": {}, "grade": {}},
 "citations": {}, "approvers": {}, "approver_kinds": {}, "coverage": {}, "summary_checks": {},
 "source_checks": {}, "by": "<提出者 | null>",
 "decided_by": {"approvals": {"counted": {}, "uncounted": {}}, "source_checks": {…}, "summary_checks": {…}},
 "classifier": null}
```

(tool.sha256: fingerprint of the tool's source; tool.commit: last commit of the tool's folder, or null; checkpoint: UTC time; by: the submitter, or null.)

`coverage` holds the coverage counts: `spans` (number of sources, excluding those recorded as not citations), `in_marked_sentences` (sources with a mark), `unmarked` (sources without a mark),
`parens` (number of parentheses; a parenthesis split into several sources counts as one), `excluded` (number of sources recorded as not citations that are still in the current manuscript).
The following keys show the scope cite-bridge covered.

| Key | Value |
|---|---|
| `total` | Everything counted: the sum of `content_checked`, `source_only`, `excluded` and `unmarked` |
| `content_checked` | Sources tied to the mark of a claim citation. Their content was compared with the evidence |
| `source_only` | Sources tied to the mark of a pointer citation. Only the presence of the source in the bibliography was checked (§3.1) |
| `counted` | Whether the whole could be counted. false if there are marked citations but `content_checked` and `source_only` are both 0, otherwise true |
| `has_uncovered` | Whether there are citations not covered. true if `unmarked` is 1 or more, false if 0. null if `counted` is false |
| `declared_total` | The total the author counted (the setting `declared_total`, §9), or null. A difference from `total` is not checked |
| `method` | How it was counted. `pattern` and `repeat_pattern` are the regular expressions used, `default` is true / false for whether both are the defaults |

`total` counts, per source, the parentheses that match the pattern. Its unit differs from the number of citation blocks, and the two may not agree.
For a manuscript where `counted` is false, check gives a NOTE, and `check --strict` and `checkpoint` stop. Set `pattern` to match how the manuscript writes its citations.
`source_checks` is the tally of the checks against the original (§2.1): `marked` (excerpts with the human-check mark), `done` (checked), `by_kind` (per kind of checker), `pending` (remaining).
`by` is the name given to `checkpoint --by`, or null.
`decided_by` is the breakdown of who judged. Each of `approvals` (citation approvals whose current state is approved), `source_checks` (records of checks against the original, regardless of the human-check mark) and `summary_checks` (summary checks) has `counted` and `uncounted`.
`counted` counts the judgments that were counted, per kind of the one who judged. The keys are `human`, `model:<family>`, `model` (a model without a family) and `unlisted` (someone not in the list, or when there is no list). The family is normalized by the same rule as names (ignoring full-width and half-width, upper and lower case, and surrounding spaces) and written in lower case.
`uncounted` counts the judgments not counted because of who judged, per reason. The keys are `same_writer` (the same as the writer), `same_family` (the same family as the writer), `no_family` (the judging model has no family),
`unknown_writer` (the writer is unknown, not in the list, or has no family) `model_not_counted` (a citation approval while `approval.count_model` is false) and `unlisted` (a check against the original whose checker is not in the approvers list).
Records that are not valid for reasons that do not depend on who judged, such as a stale fingerprint, go in neither. The manifest is written at a point that passed `check --strict`, so `uncounted` is usually empty.

`tool` records which version of the check was passed. sha256 is the sha256 taken over the relative paths and content sha256s of the tool's source (bridge.py and the .py, .html and .js files under cite_bridge/), listed in path order. Even when the tool is used from another repository, the version is known on the user's side. `classifier` is null when no classifier is configured and there is no ledger. Otherwise it is `{provider, model, types:[{type, version, spec}], judgments, flagged, note}` (§6.4).

## 9. Settings (bridge.toml)

A template is in the "設定" (Settings) section of SKILL.md. The table lists the keys.

| Table | Keys | Contents |
|---|---|---|
| bibliography | path, format, files_field, pdf_pattern, web_pattern | Path of the bibliography, how to read it (keyline / bibtex / csl-json), how to recognize PDFs and web sources |
| sources | pdf_dir, text_dir, web_dir | Where originals, extracted text and web copies are kept |
| bridge | excerpts, citations, checkpoints, applied, candidates, excluded, judgments | Where the data is kept |
| manuscript | mark_pattern, mark_format, quote_patterns, not_quote_separator, sentence_end, paragraph | Rules for marks and sentences in the manuscript |
| output | language | Language of the names of derived fields (ja / en) |
| section_kinds | <kind> = [words] | Adds words for section kinds |
| detect | common_words | Adds frequent words used to see whether an extraction is readable |
| approvers | <name> = human / model / model:<family> | Who can approve, and their kind. For a model, write its family (the provider and so on, e.g. `model:anthropic`), used to see independence from the writer (condition 3 of §2.1). The family is written in ASCII, and the tool stops otherwise (it becomes a key in a published package; §12.2). List the writers of excerpts and citations too. If omitted, names are not checked. Only approvals by human approvers count as approved for citations (approval.count_model also counts models; §3.2) |
| approval | count_model | If true, an approval of a citation by a model independent of the writer counts as approved (default false; §3.2) |
| coverage | pattern, repeat_pattern, declared_total | Regular expression for parentheses that look like sources (default: parentheses containing a year), and for parentheses that are only a page or "ibid." (default below). declared_total is the total number of citations the author counted (an integer of 0 or more, optional; §8) |
| hook | watch | Paths pre-commit watches besides those the settings point to |
| classifier | provider, model, endpoint, max_chars, types | Classifier provider and limits (§6.4). Do not write the key (docs/classifier.md) |
| publication | published_by, license, reference, withhold_verbatim, names, notes, replaces, people | Settings for writing a published package (§12). Read only by `publish`. published_by (who publishes) is required. withhold_verbatim lists source keys or excerpt IDs whose verbatim text is withheld. names and notes are show (default) or hide. people is `<name> = { orcid = "…" }` |
| checks (array) | type, version, for, question, labels, … | Adding and overriding question types (§6.4) |

When applied, candidates, excluded or judgments in `bridge` is omitted, the tool keeps it as `applied.json`, `candidates/`, `excluded.json` or `judgments.jsonl` in the same folder as the citations file (citations).
When `--citations` replaces the citations file, the omitted locations also move to that citations file's folder.
Locations set explicitly in the settings do not move. To share the classifier ledger with a copy, set judgments explicitly.
`--citations` replaces only the citations file and these four locations. The excerpts (including the records of summary checks and checks against the original) and the checkpoints are the ones at the locations in the settings, and the mark written when a candidate is accepted goes into the manuscript named by `対象` (target) in the citations file.

The default of `repeat_pattern` is `[（(](?:同書[^（）()\n]*|同上|同|ibid\.?[^（）()\n]*|pp?\.\s?\d[^（）()\n]*)[）)]`.
Parentheses that are only a page or "ibid." are not sources; they count as one item, a repetition of the preceding source. A parenthesis that matches both `pattern` and `repeat_pattern` counts on the `pattern` side.
For a parenthesis matching `pattern`, its content is split at 「;」 and 「；」, and each part that, wrapped in full-width parentheses, fully matches `pattern` is a source.
If there are two or more sources, each source is one item (`part` is the same number as in excluded.json of §7).

## 10. English aliases

| Japanese | English | Japanese | English |
|---|---|---|---|
| 逐語 | verbatim | 人の読み | human_reading |
| 強さ | strength | 人の読みの記入 | human_reading_by |
| 要約 | summary | 原文との差 | diff |
| 言っていないこと | not_said | 引用でない句 | not_quotes |
| 記入 | written_by | 承認 | approval |
| 原本での確認 | source_check | 承認の理由 | approval_note |
| 種類 | kind | 差し戻しの理由 | returned_reason |
| 抜き書き | excerpts | 要約の確認 | summary_check |
| 文献 | source | 指摘 | remarks |
| 理由 | reason | 解釈 | interpretation |
| 要ヒューマンチェック | human_check | 原本での確認時の指紋 | source_check_fingerprint |
| 孫引き | secondary_source | 抽出の診断 | extraction_diagnosis |
| 対象 | target | 要約の確認時の指紋 | summary_check_fingerprint |
| 承認時の指紋 | approved_fingerprint | 承認時の本文 | approved_text |
| 承認時の根拠 | approved_evidence | 差し戻し時の指紋 | returned_fingerprint |
| 差し戻し時の根拠 | returned_evidence | 訳 | translation |
| 別の所在 | alternate_location | 根拠の種類 | evidence_kind |
| 探した語 | searched_terms | 当たり | hits |

Value aliases: 強さ (observation / suggestion / claim / generalization / conditional), 種類 (pointer / claim),
原文との差 (identical / paraphrase / qualified_generalization / extrapolation), 承認 (none = 未, returned = 差し戻し),
根拠の種類 (text / table / chart / figure).
The table covers all written fields and record fields (frozen by §11.1) and some of the derived fields. The mapping of derived field names is in `FIELD_ALIASES` in cite_bridge/config.py and is not frozen.

## 11. Version policy

### 11.1 What is promised

The tool promises two things: the shape of the data, and the guarantee statement ("What it does" in the README). It does not promise commands or features.
Of the shape of the data, the following, which people and other tools read and write, is frozen.

- The written fields (§2.1) and record fields (§2.3) of excerpts; `対象` (target) of the citations file, and the written fields (§3.1) and record fields (§3.3) of citations. Field names (including English aliases, §10), value vocabularies and meanings.
- How fingerprints are made (§4).
- The shapes of the decisions file (§5), the source-check request (§5.1), the judgment ledger (§6.4) and the manifest (§8).
- The format name and frozen fields of the review JSON, and the issue codes (§5.2).
- The form of a published package and how its ID is made (§12). For published packages the promise of §12.6 applies, not the procedure of §11.2.

The following are not frozen. They may change without a version bump.

- Names, values and wording of derived fields (`@` lines that are not record fields). Derived fields are rebuilt on every check.
- Worksheets, drafts and candidates (§6). Likewise other files not listed above (the eval sets and results of §6.4, the records of §7).
- Output text of check and the other commands. Users are expected to localize or adjust it.

### 11.2 How changes are made

Changes to the frozen part follow these steps, before 1.0 as well.

1. Raise the minor version (x in 0.x). Raise it even for a change that only adds fields and lets existing files pass the check.
2. For a change that alters the state of existing files (the meaning of a field, how fingerprints are made, how approvals or checks are counted), write migration steps in the version's entry in §11.3.
3. Old shapes are read until the next minor version. When a field name changes, the previous name is accepted as an alias until the next minor version. When the number of a format name (`/1`) goes up, files with the previous number are also read until the next minor version.
   From the minor version after that, previous names and numbers need not be accepted.

Formats that are not frozen (worksheets, drafts, candidates, eval sets and results) also raise the number of the format name when their shape changes. Continued reading of the previous number is not promised.

### 11.3 Version history

- As of 0.1.0, the human reading is part of the evidence fingerprint. An approval including a human reading needs recheck when the reading is edited.
- 0.2.0 added the classifier check (ledger `judgments.jsonl`, `[[checks]]` and `order` of types, eval sets and results, `classifier` in the manifest).
  As these were added fields, existing excerpts, citations and decisions files pass the check as before, and approval states do not change. When the wording of a default type changes (cite.diff version 4 etc.),
  ledger judgments become outdated by the wording fingerprint, and the next `classify` judges again.
- 0.3.0 added the extraction header and diagnoses (§2.4), human check and checks against the original (§2.1, §2.2, §5.1), secondary sources (§2.1, §4), aligned classifier counts (§6.4),
  per-source coverage (splitting parentheses and repeat, §8, §9), and the request JSON (§5.1). Some fields were added, and the meaning of some fingerprints and records changed.
  The format names of the decisions file, worksheet, drafts, candidates and request all stay at `/1`.
- 0.4.0 stopped counting citation approvals by someone listed as model in the approvers list as approved, and made them pending (§3.2). Fields and format names are unchanged.
  A citation with an approval by a model in the list changes from approved to not approved, and `check --strict` and `checkpoint` stop.
  Without a list, and for human approvals, nothing changes. Checks against the original and summary checks do not change either.
  It also added the human-check reason 「逐語が短い」 (short verbatim text, §2.2), and names of writers and checkers are now compared after normalization (condition 3 of §2.1).
  Excerpts with short verbatim text get the human-check mark after derive, and `check --strict` stops while they have no check against the original.
  Records and approvals by a model checker whose name differs from the writer's only in letter case or full-width and half-width forms are no longer counted.
  From this version, the scope of §11.1 is frozen, and changes follow the steps of §11.2.
- 0.4.1 made review (md, JSON) and the approval HTML count approvals in the same way as check (§3.2). A citation whose approval is not counted changes from approved to not approved (with the reason as the detail) and appears in the default pending list.
  Fields, format names, fingerprints and the state of files do not change, so no migration steps are needed. External viewers that read `state` in review's JSON receive such a citation as not approved instead of approved.
- 0.4.2 looks up the kind in the approvers list ignoring differences of upper and lower case and of full-width and half-width in the name (§3.2). An approval by a name that differs only in spelling from someone listed as model is no longer counted as approved, and `check --strict` and `checkpoint` stop.
  It also refuses to write an approval by someone listed as model for a citation with a human approval that is counted now, and writes `@承認時の本文` (approved_text) on one line. Fields, format names, fingerprints and the state of files do not change, so no migration steps are needed.
- 0.5.0 checks whether a model checker or approver is independent of the writer by family as well as by name (condition 3 of §2.1). The kind in the approvers list can be `model:<family>` (§9).
  For an approval, the approver is compared with the writers of the evidence excerpts as well as the writer of the citation. Records by a model without a family, by a writer not in the list, or by a model of the same family as the writer are not counted, and the tool refuses to write them.
  Nothing changes without a list, or for human checkers and approvers. Fields, format names and fingerprints do not change, but when the list has models, the counting of checks against the original and summary checks changes (the migration steps below).
  It adds the field `decided_by`, the breakdown of who judged, to the manifest (§8). The format name stays `/1`.
  It also adds the setting `approval.count_model` (default false). When true, an approval of a citation by a model independent of the writer counts as approved (§3.2). It adds the field `approved_by` to review's JSON. By default the counting of citation approvals does not change.
- 0.5.1 fixes the manifest's `decided_by` (§8). A check against the original whose checker is not in the approvers list is counted under `unlisted` in `uncounted` (it used to be dropped).
  The family in the keys of `counted` and in review's kind heading is normalized by the same rule as names and written in lower case (families that differ only in case count as one).
  It also fixes `review --html` stopping when there is no approvers list and `approval.count_model` is true. Fields, format names, fingerprints and the counting of approvals do not change, so no migration steps are needed.
- 0.6.0 adds two optional excerpt fields, `訳` (translation: the citing author's own translation of the verbatim text) and `別の所在` (alternate_location: page or section numbers by edition) (§2.1). `訳` enters the summary fingerprint (§4). `別の所在` does not enter any fingerprint.
  The fingerprint of an excerpt with neither field does not change, so existing files pass the check as they are and the states of approvals and checks do not change. No migration steps are needed.
  Adding `訳` to an excerpt whose summary check is done, or editing `訳`, sends it back to "check again". Format names do not change.
- 0.7.0 adds the optional excerpt field `根拠の種類` (evidence_kind: 文 / 表 / グラフ / 図) (§2.1). A kind other than `文` enters the summary fingerprint (§4) and gets the human-check reason 「文でない根拠」 (non-text evidence, §2.2).
  It adds the field `evidence_kind` to the request for checks against the original (§5.1). The format name stays `/1`.
  An excerpt without the field is `文`, and neither its fingerprint nor its derived fields change, so existing files pass the check as they are and the states of approvals and checks do not change. No migration steps are needed.
  Writing a kind other than `文` in an excerpt makes it need a human check after `derive`; without a check against the original, `check --strict` and `checkpoint` stop. Its summary check goes back to "check again".
- 0.8.0 adds writing a published package (`publish`, `cite-bridge-publication/1`, §12) and the setting `[publication]` (§9). Fields, format names and fingerprints of working files do not change, so no migration steps are needed.
- 0.8.1 normalizes `doi` in a published package's `sources` to the lower-case form that starts with `10.`, and no longer puts a DOI URL in `url` (§12.1). In 0.8.0 it was the text as written in the bibliography entry, and a DOI URL also went into `url`.
  If the bibliography has a DOI with upper-case letters or a DOI URL, writing the same package again changes its ID. Packages published with 0.8.0 stay as they are (a published package is never rewritten).
  check and grade gain a line (INFO) with the number of sources whose bibliography entry has a DOI. Fields, format names and fingerprints of working files do not change, so no migration steps are needed.
- 0.9.0 adds the field `alternate_location` (the excerpt's `別の所在`, or an empty string) to each item of the request for checks against the original (§5.1). The format name stays `/1`.
  The alternate location is used for neither matching nor any fingerprint (§2.1). Fields and fingerprints of working files and the states of approvals and checks do not change, so no migration steps are needed.
- 0.10.0 adds the absence excerpt (an excerpt with `探した語` in place of `逐語`; the evidence for a claim that the original does not mention something) (§2.1, §2.2). Its fingerprints are made from the searched terms in place of the verbatim text (§4).
  It adds `searched_terms` and `hits` to each item of the request for checks against the original (§5.1), and `searched_terms` and `hits` under `derived` to the excerpts of a published package (§12.1). Every format name stays `/1`.
  An excerpt without `探した語` keeps its fingerprints and derived fields, so existing files pass the check as they are and the states of approvals and checks do not change. No migration steps are needed.
  An absence excerpt needs a human check after `derive` when a searched term has hits or the extracted text's grade is not machine-checkable; without a check against the original, `check --strict` and `checkpoint` stop.
- 0.11.0 stops attaching the source files to a published package (every `included` in `publication.files` is false), and reduces `written_by` and `human_reading_by` under `names = "hide"` to the kind and the date (§12.4).
  The fields of a package, the format name (`/1`) and the way the ID is made are unchanged. The fields and fingerprints of working files and the states of approvals and checks do not change either, so no migration steps are needed.
  Under `names = "hide"`, if a value has characters other than the date after the name, writing the same set out again changes the package ID. Packages already published stay as they are (a package is not rewritten).
- 0.12.0 gives the review JSON the format name `cite-bridge-review/1` and fixes which fields are frozen (§5.2). The elements of a citation's `errors` and `notes` changed from a message string to `{"code", "text"}`.
  `text` is the former message as it was. An external display that reads these lists as strings has to read `text` instead. The md and approval HTML output, the output of check, the fields and fingerprints of working files and the states of approvals and checks are unchanged, so no migration steps are needed.
- 0.13.0 limits the excerpt files listed in a package's `publication.files` to those of sources in `content.sources` (§12.1), because a file name is a source key and revealed sources that are not cited.
  The package fields, the format name (`/1`) and the way the ID is made are unchanged (`publication.files` is not part of the ID). Fields and fingerprints of the working files and the states of approvals and checks are unchanged, so no migration is needed. Packages already published stay as they are.
- 0.14.0 changed the following four things. Fields, format names, fingerprints and the way the ID is made are unchanged.
  (1) Families in the approvers list are limited to ASCII (§9). The tool stops when there is a non-ASCII family; rewrite it as an ASCII name. Records are counted as before as long as the same family gets the same name.
  (2) Absence excerpts of sources with extraction diagnosis 4 get the human-check reason 「抽出に読めない字」 (§2.2). After `derive`, `check --strict` and `checkpoint` stop unless there is a check against the original.
  (3) The judgment of whether an extraction is garbled counts only kana and kanji as Japanese characters (§2.4). An extraction garbled into full-width symbols or alphanumerics gets the grade "garbled extraction"; redo it with `extract <key> --force` or OCR.
  (4) `publish --reference` was added (§12).
- 0.15.0 changed values of frozen fields in the review JSON, and which citations the approval HTML shows. Field names, format names (`/1`), and the way fingerprints and the ID are made are unchanged.
  (1) The top-level `manuscript`, which was already written, was added to the frozen fields (§5.2).
  (2) A pointer citation has an empty string for `evidence_fp` and an empty list for `evidence`. Before, it had the fingerprint of empty evidence (`da39a3ee`) if it named no excerpt, and the fingerprint and list of the excerpts if it named any.
  (3) The `state` of a citation whose kind is outside the vocabulary changed from 指示 (pointer) to 未承認 (not approved), and its `evidence_fp` is an empty string. It appears among the pending ones by default, and the approval HTML shows its errors and evidence in a card without decision inputs.
  (4) `errors` and `notes` of citation blocks sharing an ID hold only the issues of each block.
  (5) The judgment of whether an extraction is garbled (§2.4) counts after normalizing the text and the `common_words` setting to NFC. The grade of an extraction with decomposed accented letters may change (`derive` again).
  Fields, fingerprints and records of the working files and the states of approvals and checks are unchanged, so no migration is needed. External displays that read the review JSON should expect an empty string as `evidence_fp` of a pointer citation.
- 0.16.0 added keys to `coverage` in the manifest and the package that show the scope cite-bridge covered (`total`, `content_checked`, `source_only`, `counted`, `has_uncovered`, `declared_total`, `method`; §8).
  `excluded` now counts only what is still in the current manuscript. Before, it also counted records whose sentence had changed and was no longer there. `declared_total` was added to the `[coverage]` settings (§9).
  `coverage` in a package is now the result of the check at the time of writing, not a copy from the manifest. The format names (`/1`) and the way fingerprints and the ID are made are unchanged, but `coverage` is part of the ID, so writing the same set again changes the package ID. Packages already published stay as they are.
  For a manuscript with marked citations but no source-like items (numbered citations such as `[1]`, or `[@key]`), check now gives a NOTE, and `check --strict` and `checkpoint` stop.
  Setting `pattern` in `[coverage]` to match how the manuscript writes its citations lets it pass (for example `pattern = '\[\d+\]'`). Citations, excerpts and approval records need no change.
- 0.17.0 raised the format name of the published package to `cite-bridge-publication/2` and rewrote when the number is raised (§12.6). Under `/1`, keys were added, and the meaning of some keys and the form of some values also changed, although §12.6 said that changing the form raises the number.
  How to read `/1` packages, version by version, is kept in §12.6. The keys and values of the form, and the way fingerprints and the ID are made, are the same as in 0.16.0, but the format name is part of the ID, so writing the same set again changes the package ID. Packages already published stay as they are.
  The guarantee statement (the README's "What it does") was narrowed to what is actually checked: from "exists in the source" to "is in the extracted text or web copy the writer prepared". What is checked has not changed.
  Fields and fingerprints of the working files and the states of approvals and checks are unchanged, so no migration steps are needed.
- 0.18.0 added `part_of_sentence` under `derived` of the excerpts in a published package; it tells whether the verbatim text is part of a sentence in the source (§12.1). Only a key was added, so the format name stays `/2` (§12.6).
  `content` differs, so writing the same set again changes the package ID. Packages already published stay as they are.
  In the statement for the paper that `publish` prints, "the content was checked against the original" now reads "the content was checked against evidence prepared by the authors (verbatim text copied from the original, or the result of searching the original for terms)". The way of counting has not changed.
  Fields and fingerprints of the working files and the states of approvals and checks are unchanged, so no migration steps are needed.
- 0.19.0 added `body_sha256`, the fingerprint of the body, to the header of extracted text (§2.4.1), and check now gives a NOTE when the body changed later (extraction diagnosis 5, §2.4.2). `check --strict` and `checkpoint` stop.
  It added `extract --verify`, which compares extracted text with text made again from the PDF (§2.4.3).
  Existing extracted text without the fingerprint passes the check as it is and no state changes, so no migration steps are needed. To add the fingerprint, make the text again with `extract <key> --force`. For text extracted outside cite-bridge, characters may change and matches may be lost, so look with `--verify` first.
  The first sentence of the statement for the paper that `publish` prints now says "checking them against evidence" instead of "checking them against the original sources". The form of the package has not changed.
- 0.20.0 widened the condition under which `counted` in `coverage` is false (§8). Before, it was only when `total` was 0, so a single year parenthesis that was not a citation made it true. Now it is false when no source is counted in the marked sentences, and check gives a NOTE.
  For such a manuscript `check --strict` and `checkpoint` stop, so set `coverage.pattern` to match how the manuscript writes its citations. Fields and the states of approvals and confirmations do not change.
  `part_of_sentence` in the package (§12.1) is now decided on the whole sentence instead of on the containing sentence cut at 600 characters. For excerpts from long sentences the value changes, and writing the package again also changes its ID. A published package can stay as it is.
  Three more fixes: `extract --verify` also looks at verbatim text that matches apart from punctuation, `extract --force` no longer overwrites `<!-- ocr` text, and the list of excerpts no citation uses in review also shows excerpts written only in a pointer citation.
- 0.21.0 added the issue code `outside_sentence_in_verbatim` (§3, §5.2). A manuscript it applies to stops at `check --strict` and `checkpoint`, so either put the quotation inside 「」 to make one sentence, or give the outside sentence its own mark.
  Inside 「」 the quotation check applies, so the verbatim text of the excerpt must contain the whole quoted span. Fields, format names, fingerprints and the states of approvals and confirmations do not change.
- 0.22.0 widened which sentences get `mark_only_sentence` (§3). Before, it was a sentence that is only the mark; now a sentence of only numbers or symbols, or only parentheses, gets it too. A manuscript it applies to stops at `check --strict` and `checkpoint`, so move the mark before the 「。」 of the quoted text.
  The sentence changes, so the approval of that citation needs recheck. Fields, format names, how fingerprints are made, and how approvals and confirmations are counted do not change.
- 0.23.0 narrowed two conditions for awaiting confirmation (§3). `mark_only_sentence` now keeps the contents of parentheses that contain a mark (a supplementary sentence wrapped in parentheses no longer gets it; neither does a sentence whose mark is placed inside a source parenthesis).
  `outside_sentence_in_verbatim` no longer counts outside sentences with no letter, or with only one letter or digit (list numbers and the like). Fields, format names, fingerprints and file states do not change, so no migration is needed.

### Migration steps for 0.5.0

If there is no approvers list, no steps are needed.

1. Write a family for each model in the list (`"claude-opus-5-5" = "model:anthropic"`). Write models from the same provider as the same family.
2. List the writers of excerpts and citations (the first word of 記入, written_by). A person as human, a model as `model:<family>`. Records written with a generic name such as `AI` are listed under that name if you know which model it was; if not, a person redoes the check.
3. Run `check` and look at the records with a NOTE saying independence cannot be told, or the same family. Redo those records with `confirm` (`--source`) or `approve`, by a model of a family different from the writer's or by a person.

### Migration steps for 0.4.0

1. Run `check` and look at citations with the NOTE 「承認を数えない（model … の承認は記録に残るが、承認済には人（human）の承認が要る）」 (approval not counted: the approval by model … stays in the record, but approval needs a human).
   If there are none, step 2 is not needed.
2. For those citations, a person looks at the material with `review <ID>` and approves again with `approve <ID> --by <human name>`. To see them in the approval HTML, use `review --html --all -o <file>`
   (in 0.4.0 these citations are not in review's default pending list, so point to them by ID or with `--all`; from 0.4.1 they appear in the default pending list as not approved).
   The model's approval stays in the record until a human approval overwrites it.
3. Make sure the kinds in the approvers list (human / model) match reality. If a person is listed as model, fix the list.
4. Run `derive`. Excerpts with short verbatim text get the human-check reason 「逐語が短い」 (before derive, check reports 「導く欄が古い」, derived fields outdated, for those excerpts).
   Check the location in the original with `review --source-checks`, and record it with `confirm --source`.
5. If `check` newly reports the NOTE 「書き手と同じモデル」 (same model as the writer), redo that record or approval with someone other than the writer.

### Migration steps for 0.3.0

To check an existing manuscript and extracted text with 0.3.0, do the following in order.

1. Existing extracted text has no header. Add it with `extract --header-only` (the body does not change). Rebuild those whose page breaks do not match (diagnosis 2) with `extract <key> --force`.
2. Run `derive`. The derived fields gain human-check marks and extraction diagnoses.
3. Excerpts from sources with an OCR text layer need human check even when the match is exact, and `check --strict` stops. Check the characters of the original with `review --source-checks` or `review --html`, and record them with `confirm --source`.
   Checks against the original from 0.2.0 and earlier (free text) are not valid, so check again.
4. Excerpts with a secondary source need their summary checked again (the summary fingerprint changes).
5. Coverage counts per source, so the numbers change. Item IDs of parentheses with one source do not change.

## 12. Published package (`cite-bridge-publication/2`)

A package released together with a published paper so that its citations can be checked again. `publish -o <folder>` writes it from a point that has a manifest (§8).
The reading side does not have to be cite-bridge; it can be implemented from this section and §4 alone. Files for checking that an implementation conforms (a machine-readable copy of the examples, and an example package) are in [spec/](spec/README.en.md). A published package is never rewritten. To correct one, release a new package and point to the previous ID with `replaces`.

- It is written only when the fingerprints in the manifest's `files` match the current files and the current check (`check --strict`) passes. Otherwise the tool lists the files that differ and refuses.
  Without `--checkpoint <manifest>`, the latest manifest in the checkpoints folder is used.
  `--reference <pointer>` is written to `publication.reference` in preference to the configured `reference`. A paper DOI decided after submission can be passed this way without changing the configuration or rewriting the manifest.
- The folder gets only the publication JSON `publication.json`. The source files (citations, excerpts, settings, manifest) are not attached; only their names and fingerprints are kept in `publication.files` (which excerpt files are kept is in §12.1).
  This is because the source files contain things listed below as not released. Working files are not changed.
- Not released: extracted text, page images, surrounding sentences (前・含む文・後), excerpts no citation rests on, the names and fingerprints of excerpt files of sources not in `content.sources`, work sheets, drafts and candidates, decisions files, the applied record,
  return records, remarks, the contents of the classifier ledger, and the full manuscript (only the sentences that contain citations are released). Originals are not bundled.
- The tool does not vouch for who published it (it does not sign). Writing the package ID in the paper or its supplementary material lets readers check that the package they received is the same one.

### 12.1 Form of the publication JSON

```json
{"format": "cite-bridge-publication/2",
 "id": "sha256-<64 桁>",
 "spec": {"fingerprint": "sha1-8", "identity": "sha256-jcs"},
 "tool": {"name": "cite-bridge", "version": "0.23.0", "sha256": "…", "commit": "…", "dirty": false},
 "vocabulary": {"strength": {"観察": "observation"}, "diff": {"一致": "identical"}, "kind": {"主張": "claim"},
                "evidence_kind": {"文": "text"}, "result": {"一致": "match", "違う": "differs"}},
 "content": {
  "manuscript": {"title": "<原稿の最初の見出し | null>", "file": {"path": "<原稿のパス>", "sha256": "…"}},
  "sources": [{"key": "doe2020", "entry": "<書誌の一件の文>", "doi": null, "url": null, "accessed": null, "retrieved": null,
               "grade": "<格>", "file": {"sha256": "…", "pages": 12, "ocr_pages": null}, "verbatim_published": true}],
  "excerpts": [{"id": "doe2020#e1", "verbatim": "<逐語 | null>", "verbatim_fingerprint": "<8 桁>", "verbatim_sha256": "<64 桁 | null>",
                "searched_terms": "",
                "strength": "観察", "summary": "…", "not_said": "…", "secondary_source": "", "translation": "",
                "alternate_location": "", "evidence_kind": "文", "written_by": "<記入>", "summary_fingerprint": "<8 桁>",
                "derived": {"match": "一致", "location": "…", "section_kind": "結果", "human_check": "", "hits": "",
                            "part_of_sentence": false}}],
  "citations": [{"id": "c001", "kind": "主張", "sentence": "<印を外した文>", "sentence_fingerprint": "<8 桁>",
                 "excerpts": ["doe2020#e1"], "source": "", "reason": "…", "interpretation": "", "human_reading": "",
                 "human_reading_by": "", "diff": "言い換え", "not_quotes": "", "written_by": "<記入>",
                 "evidence_fingerprint": "<8 桁>", "section": "<原稿の節の見出し>"}]},
 "records": {
  "approvals": [{"citation": "c001", "by": "<名前 | null>", "kind": "human", "family": null, "date": "2026-01-01",
                 "note": null, "sentence_fingerprint": "<8 桁>", "evidence_fingerprint": "<8 桁>"}],
  "summary_checks": [{"excerpt": "doe2020#e1", "by": "<名前 | null>", "kind": "human", "family": null, "date": "2026-01-01",
                      "summary_fingerprint": "<8 桁>"}],
  "source_checks": [{"excerpt": "doe2020#e1", "by": "<名前 | null>", "kind": "model", "family": "acme", "date": "2026-01-01",
                     "result": "一致", "page": "", "note": null, "verbatim_fingerprint": "<8 桁>"}],
  "decided_by": {}, "coverage": {}, "classifier": null},
 "publication": {"published_by": "<公開した者>", "published_at": "<UTC 時刻>", "license": null, "reference": null,
                 "checkpoint": "<もとにしたマニフェストの時刻>", "replaces": null,
                 "people": {"<名前>": {"orcid": null}},
                 "files": {"source/<元のファイルのパス>": {"sha256": "…", "included": false}}}}
```

- Content (`content`), records of checks (`records`) and publication information (`publication`) are kept apart. The ID (§12.2) covers `format`, `spec`, `content` and `records`.
- Keys are English (the aliases of §10); values stay in the Japanese vocabulary. `vocabulary` maps the Japanese values to English (the same as the value aliases of §10; `result` is the result of a check against the original) and is not used for fingerprints.
- `spec` says by which definitions to recompute fingerprints (`fingerprint`: the name of the definition in §4) and the ID (`identity`: the name of the definition in §12.2). When a definition changes, its name changes.
- `tool` has the same form as the manifest's `tool` and points to the tool that wrote the package.
- `content.sources` lists the sources of the released excerpts and of pointer citations. `doi` is the DOI picked from the bibliography entry, normalized to the lower-case form that starts with `10.` (without `https://doi.org/`). `url` is the first URL in the entry that is not a DOI URL. Either is null when nothing is found. `accessed` is the access date in the bibliography; `retrieved` is the date the web copy was taken.
  `file` is the fingerprint and page count of the file the author used, taken from the header of the extracted text or web copy (§2.4.1), or null when there is no header.
- `content.excerpts` lists only the excerpts that claim citations rest on, in the order of the citations. It has every written field (§2.1); an optional field that is absent is an empty string (`evidence_kind` is `文`).
  `derived` holds the derived fields the writing tool produced (match, location, section kind, human check, hits); it is a record that the writing side produced them.
  `derived.part_of_sentence` is true when the verbatim text is part of a sentence in the source, and false when it is a whole sentence (or two or more whole sentences). It is decided on the whole sentence, delimited as for 含む文 (the containing sentence, §2.2; the derived field 含む文 is cut at 600 characters, but no cut is made here); differences in whitespace and symbols only are not counted. The text that was cut off is not released.
  Where sentences end is a guess from the extracted text, and it can be true because a title or heading just before was taken as part of the sentence. It is null for an excerpt whose location is unknown, for an excerpt with an approximate match (the matched range is not certain), and for an absence excerpt. It was added in 0.18.0. A package without this key does not tell whether the text is part of a sentence.
  An absence excerpt (§2.1) has its searched terms in `searched_terms`, and `verbatim` and `verbatim_sha256` are null. Its `verbatim_fingerprint` is made from the searched terms (§4).
  `searched_terms` of a verbatim excerpt is an empty string.
- `content.citations` lists the citations that have a mark in the manuscript, in manuscript order. `sentence` is the sentence that contains the citation without marks and HTML comments, so a reader can check the sentence fingerprint without the settings.
  A pointer citation has an empty `excerpts`, the bibliography key in `source`, and an empty string as `evidence_fingerprint`.
- The three lists in `records` hold only counted records (approvals counted as approved, valid summary checks, valid checks against the original; §2.1, §3.2), and only those about released excerpts and citations.
  Each record carries the fingerprint at the time of the check. `kind` is the kind in the approvers list (human / model), or `unlisted` for someone not in the list or when there is no list. `family` is the model family, normalized as in `decided_by` of the manifest (NFKC, surrounding whitespace removed, case folded), or null.
  `decided_by` and `classifier` are copies of the manifest fields of the same names (§8). `coverage` has the same form as in the manifest and is counted again at the time of writing. The summary-check and source-check counts in `decided_by` can exceed the listed records by the excerpts that were not released.
- `publication.reference` points to the published paper (a DOI or URL). It is decided after the ID is written in the paper, so it sits on the side the ID does not cover.
  `publication.files` gives the fingerprints of the source files. Each name is written as a path under `source/`. The files are not attached, so `included` is false. `publication.json` itself is not listed.
  Only the excerpt files of sources in `content.sources` are listed (a file name is a source key, so this keeps other sources from showing; cite-bridge up to 0.12.0 listed all of them).
  Packages written by cite-bridge up to 0.10.0 attach copies under `source/` and have entries whose `included` is true. A reader checks either kind with `publication.json` alone.

### 12.2 Package ID

Take the JSON that has only the four keys `format`, `spec`, `content` and `records`, serialize it with RFC 8785 (JSON Canonicalization Scheme), and take the SHA-256 of its UTF-8 bytes. `id` is `sha256-` followed by all 64 hexadecimal digits (lower case).

- Serialization sorts keys by code point, puts in no spaces or line breaks, escapes only `"`, `\` and characters before U+0020 in strings, and writes everything else as UTF-8.
  Characters before U+0020 are written as `\b`, `\f`, `\n`, `\r`, `\t`, and otherwise as `\u` with four hexadecimal digits (lower case). Keys are ASCII only. Numbers are integers only; there are no fractions.
- `tool`, `vocabulary` and `publication` are not covered by the ID. The same content and records written on another day, by another person, with another version of the tool have the same ID. Between versions before and after a key was added (§12.6), however, `content` or `records` differs, so the ID differs too.
- To point from outside, write a citation as `<ID>#<citation ID>` and an excerpt as `<ID>#<key>#<excerpt ID>` (for example `sha256-…#doe2020#e1`). Since the ID is determined by the content, what it points to does not change.

Examples of inputs and values. `string` is the string before SHA-256.

```json
[
 {"kind": "identity", "object": {"format": "cite-bridge-publication/2", "spec": {"fingerprint": "sha1-8", "identity": "sha256-jcs"}, "content": {"citations": [{"id": "c001", "sentence": "信頼は \"ゆっくり\" 築かれる（Doe 2020）。", "excerpts": ["doe2020#e1"]}], "excerpts": [{"id": "doe2020#e1", "verbatim": null, "evidence_kind": "文"}]}, "records": {"approvals": [], "coverage": {"spans": 1}}}, "string": "{\"content\":{\"citations\":[{\"excerpts\":[\"doe2020#e1\"],\"id\":\"c001\",\"sentence\":\"信頼は \\\"ゆっくり\\\" 築かれる（Doe 2020）。\"}],\"excerpts\":[{\"evidence_kind\":\"文\",\"id\":\"doe2020#e1\",\"verbatim\":null}]},\"format\":\"cite-bridge-publication/2\",\"records\":{\"approvals\":[],\"coverage\":{\"spans\":1}},\"spec\":{\"fingerprint\":\"sha1-8\",\"identity\":\"sha256-jcs\"}}", "id": "sha256-0afb730d22e527dd1fa27b73c28d050d82eabb2e85156216039bb495e0ed24ea"},
 {"kind": "verbatim_sha256", "verbatim": "Trust  is built　slowly.", "string": "Trustisbuiltslowly.", "sha256": "e9adb0ce1d9f2af0f7d41c6c4f56ef72d4524e615b56206387ac8bf21b534c52"}
]
```

### 12.3 How much verbatim text is released

Verbatim text is released by default. For the sources (`doe2020`) and excerpts (`doe2020#e1`) listed in the setting `withhold_verbatim`, `verbatim` is null. Which sources' verbatim text may be released is decided by the writing side.

- `verbatim_sha256` is all 64 hexadecimal digits (lower case) of the SHA-256 of the UTF-8 bytes of the verbatim text with whitespace (the 29 characters of §4) removed. It is present whether or not the verbatim text is released.
  A reader uses it to check that a string they copied from the original is the same as the author's verbatim text (the verbatim fingerprint has 32 bits, and a different string can match it).
- An excerpt whose verbatim text is withheld still has its fingerprints, location, summary, not_said and translation. The summary and the translation are the writer's own text.
- The searched terms of an absence excerpt are the writer's own text, so they are published even for a source listed in `withhold_verbatim`. A reader can search the same terms in their own copy of the original.
- The `verbatim_published` of a source that has a withheld excerpt is false.
- The verbatim fingerprint and summary fingerprint of a withheld excerpt, and the evidence fingerprint of a citation that rests on it, cannot be recomputed from the package alone.
- Withholding keeps the verbatim text out of the package; it is not a way to keep it secret. When the text is short, or part of it is quoted in the paper's sentence, a reader can make candidate sentences and find it by checking them against `verbatim_sha256`.

### 12.4 Names

When the setting `names` is `hide`, `by` in the records is null and only `kind` and `family` are given. `written_by` and `human_reading_by` become only the kind of the name at the start of the value (the writer of §2.1) and the date in the value (the first one in the form `YYYY-MM-DD`).
The two are separated by one space; without a date only the kind is written. The kind uses the same words as the keys of the manifest's `decided_by` (human / model:<family> / model / unlisted), and a value whose leading name cannot be read is `unlisted`.
The characters after the name are not released, because a given name or a name in parentheses could remain there (cite-bridge up to 0.10.0 released them as they were).
In that case `people` is empty. When the setting `notes` is `hide`, `note` in the records is null.

### 12.5 What the reading side can check again

From the package alone: the ID (§12.2), the fingerprints (§4, computed from the values in `content`; those involving withheld excerpts are excluded, §12.3), that each record's fingerprint matches the current content, and that the breakdown of approvals matches the listed records.
With the originals: whether a file is the one the author used (`file.sha256`), and whether the verbatim text is in the original.

For whether the verbatim text is in the original, this specification promises exact match only. Remove whitespace (the 29 characters of §4) from both the verbatim text and the string the reader got from the original; it matches if the verbatim text is a substring of the original's string.
How the reader gets the string from the original (PDF extraction, OCR) is not defined. Extraction changes characters, so a failure to match does not mean the verbatim text is absent from the original.
`derived.match` is the matching result the writing tool produced (§2.2) and includes levels looser than exact match. Redoing looser matching is a hint left to each implementation.

What a package does not guarantee: whether the source supports the claim (that is the approver's judgment), whether an approver really is that person, and whether the writing side's `derived` is right.
Nor does a package record whether retractions or corrections of the sources were checked. Such a record soon goes out of date, so the reading side uses `doi` to look up the information at that time.

A package speaks only for the citations cite-bridge covered. Nothing was checked about the citations counted in `unmarked` of `records.coverage` (when `has_uncovered` is true).
For the citations counted in `source_only`, only the presence of the source in the bibliography was checked, not the content. Even when `has_uncovered` is false, it does not mean that every citation in the paper is correct.
cite-bridge looks only at sentences with a citation mark. A sentence with neither a source nor a mark appears in no count and no record. Even when the sentence after a citation stretches what was cited into a stronger claim, `has_uncovered` stays false. Readers should also read the sentences around the citation in the paper.
The counts of the whole (`total`, `excluded`, `declared_total`, and the way of counting in `method`) and the kinds of approvers (human / model) are the author's statement. A reader can count the citations in the paper and compare with `total`.

### 12.6 Version promise for published packages

A published package stays as it is, and readers come with later versions of tools. "Old forms are read until the next minor version" in §11.2 is a promise for working files and does not apply to published packages.

- The current form is `cite-bridge-publication/2`, and this section (§12) defines it. The definition for each number of the format name, and the definitions named in `spec` (`sha1-8`, `sha256-jcs`), stay in later versions of this specification.
- The fields that never change are `format`, `id` and `spec`. With these three, the reading side knows by which definitions to read the rest.
- Adding keys alone does not raise the number. When a key is added, §12.1 says in which version it was added and how to read a package without it.
  The reading side must not stop at a key it does not know. The ID (§12.2) is computed by serializing the contents of the four keys as they are, including unknown keys.
- Removing a key, renaming it, or changing its meaning or the form of its value raises the number, and the definition of the previous number is kept.
- The wording of the values of `grade` and `derived` is a copy of the writing tool's derived fields (not frozen, §11.1). It may change without raising the number, so the reading side does not rely on a fixed list of wordings.
- Whether a later version of cite-bridge reads packages of an older number is not promised.

`cite-bridge-publication/1` is the form written by cite-bridge 0.8.0 to 0.16.0. Apart from the format name, the form of 0.16.0 is the same as the first form of `/2` (0.17.0).
It dates from before the rules above, so the meaning of some keys and the form of some values changed along the way under the same `/1`. The version that wrote a package is in `tool.version` (not part of the ID). Read packages from earlier versions as follows.

| Changed in | How to read packages from before it |
|---|---|
| 0.8.1 | `doi` is as written in the bibliography and may contain uppercase letters. `url` may hold a DOI URL |
| 0.10.0 | There is no `searched_terms` or `derived.hits`. There are no absence excerpts, so a null `verbatim` means withheld text. From 0.10.0, an excerpt whose `searched_terms` is not empty is an absence excerpt, and its `verbatim_fingerprint` is the fingerprint of the searched terms |
| 0.11.0 | Even when `names` is `hide`, characters after the name remain in the writer entries (`written_by`, `human_reading_by`). `source/` may hold copies of the source files, with `included` true for those items. `family` may be as written in the approvers list, so normalize full-width and half-width characters and letter case before comparing it with the family in `decided_by` |
| 0.13.0 | `publication.files` also lists excerpt files of sources not in `content.sources` |
| 0.16.0 | `coverage` lacks the scope keys such as `total` (§8), so the scope covered cannot be told from the package alone. `excluded` also counts records of sentences no longer in the manuscript |

### 12.7 Fields that are easy to misread

| Field | How to read it |
|---|---|
| `derived.human_check` | The reason a human check is needed, not the result of a check. Whether it was checked is in `records.source_checks` |
| 「一致」 in `derived.match` | The writing side's tool found the verbatim text in the extracted text (§2.2) |
| 「一致」 in `result` of `records.source_checks` | The checker recorded that the excerpt is as in the original. For an absence excerpt it means "the original does not mention it"; even when a searched term has hits, the result is 「一致」 if the checker judged that they have another meaning (§2.1) |
| 「一致」 in `diff` of `content.citations` | The kind of difference between the manuscript's sentence and the original text: the writer's entry that it is not a paraphrase (§3.1) |
| `verbatim_fingerprint` of an absence excerpt | The fingerprint of the searched terms, not of verbatim text (§4). It does not show that anything was compared with a sentence of the original |
| `verbatim_published` | True unless the verbatim text is set to be withheld. It is also true for a source without excerpts (one with pointer citations only), so it does not mean that verbatim text is included |
| `grade` | The state of the material the author has at hand (§2.4). It is neither the result of checking a citation nor an offer of the material to the reader |
| `spans` and `parens` in `coverage` | `spans` is the number of source references (without those excluded as not being citations) and `parens` is the number of parentheses. Two sources in one pair of parentheses count as 2 in `spans` and 1 in `parens`. Read the scope covered from `total` and its parts (§8) |

Reading fields together gives hints about where to look first in the original. None of them is a finding of error. Records written in good faith can match them too.

| What to read together | Hint |
|---|---|
| The sentence in the paper, and `verbatim`, `strength`, `summary` and `not_said` | If the verbatim text or the writer's entries stop at a possibility but the paper states it as fact, the paper may overstate it, even when `diff` is 「言い換え」 (paraphrase) and the citation is approved |
| `strength` and `derived.section_kind` | If verbatim text entered as 「観察」 (observation) is in a 「議論」 (discussion) section, it may be the author's conjecture, not a result |
| `derived.section_kind` and `secondary_source` | If the section is 「関連研究」 (related work) and `secondary_source` is empty, it may be a result of another work that the source's author describes |
| `derived.part_of_sentence` | If true, the verbatim text is part of a sentence in the source. Quoting briefly is legitimate, and this is not a mark of error. In the original, look first at whether the rest of the sentence holds conditions or limits |
| `searched_terms`, and the words of the paper's sentence and the language of the source | If the very word the paper says is not mentioned, its translations, or the words in the language of the source are missing, having no hits tells nothing |

`derived.section_kind` is a guess from the headings. Records made from altered extracted text or from a source that does not exist may show no disagreement between fields. That can be found only by looking at the original or by looking up the bibliography elsewhere.
