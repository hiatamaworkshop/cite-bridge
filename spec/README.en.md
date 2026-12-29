# Conformance files

Japanese original: [README.md](README.md). This English version is a translation; the Japanese version is authoritative, and where the two differ, follow it.

These files let an implementation other than cite-bridge (a tool that reads published packages, for example) check that it conforms to [SPEC.md](../SPEC.md).
All are JSON and language-neutral. SPEC.md is authoritative; what is here is a machine-readable copy of the same content, and end-to-end examples.

| File | Contents |
|---|---|
| `vectors.json` | Examples of inputs and values from SPEC.md §4 (fingerprints) and §12.2 (package ID, `verbatim_sha256`). The list of the 29 whitespace characters |
| `publication.example.json` | The minimal example of a published package (`cite-bridge-publication/2`): one ordinary verbatim excerpt and one `human` approval, written by `publish` from a small set of files |
| `publication.boundaries.example.json` | Boundary example (`names = "show"`): an excerpt with the verbatim text withheld, absence excerpts (searched terms and hits), an alternate location, a pointer citation, and a breakdown that counts a model's approval |
| `publication.hidden.example.json` | Boundary example (`names = "hide"`): the `by` of each record is null and each writer entry becomes its kind and date. `names` is a setting of the whole package, so this is a separate package from the one above |
| `review.example.json` | An example of the review JSON (`cite-bridge-review/1`, SPEC §5.2): an unapproved claim citation and a pointer citation to a source missing from the bibliography. Fields that are not frozen are kept as the tool printed them |
| `make_examples.py` | Rebuilds the five files above (`python spec/make_examples.py`). Run it after changing the examples in SPEC.md, or the shape of the published package or of the review JSON. The publication examples carry the date of the run, so their IDs change too |

## What another implementation checks

`vectors.json`:

- `whitespace` gives the code points (hexadecimal) of the 29 "whitespace" characters of SPEC §4. The whitespace class of a language's regular expressions may not match these 29 characters. Use this list.
- For each example in `fingerprints`: build `string` from the input by the rules of SPEC §4, and the first 8 digits of the SHA-1 of its UTF-8 bytes match `fingerprint`.
  `kind` is one of `verbatim` (verbatim fingerprint), `sentence` (sentence fingerprint), `evidence` (evidence fingerprint) and `summary` (summary fingerprint).
  A `summary` example with `searched_terms` is an absence excerpt; it uses the searched terms in place of the verbatim text (SPEC §4).
- For the `identity` example in `publication`: `object` serialized by the rules of SPEC §12.2 matches `string`, and its SHA-256 prefixed with `sha256-` matches `id`.
- For the `verbatim_sha256` example in `publication`: `verbatim` with whitespace removed matches `string`, and its SHA-256 matches `sha256`.

`publication.example.json`:

- The ID recomputed from `format`, `spec`, `content` and `records` matches `id` (SPEC §12.2).
- The fingerprints (verbatim, summary, sentence, evidence) and `verbatim_sha256` recomputed from the values in `content` match the values written (SPEC §4, §12.3).
- The fingerprint in each record of `records` matches the current fingerprint in `content`. The breakdown of approvals (`counted` under `approvals` in `decided_by`) matches the listed approvals (SPEC §12.5).
- `total` in `records.coverage` matches the sum of `content_checked`, `source_only`, `excluded` and `unmarked`. If `counted` is true, `has_uncovered` matches whether `unmarked` is 1 or more (SPEC §8).

A package does not attach the source files (`source/`; SPEC §12). Every `included` in `publication.files` is false, and only the fingerprints remain.

`publication.boundaries.example.json` and `publication.hidden.example.json`:

Every item for `publication.example.json` above applies. In addition, these pass the following boundaries (SPEC §12.1, §12.3 to §12.5).

- The excerpt with its verbatim text withheld (`doe2020#e1`) has a null `verbatim` and has `verbatim_sha256`. `verbatim_fingerprint` and `summary_fingerprint` are built from strings that contain the verbatim text, so they cannot be recomputed from the package alone.
  The same holds for the `evidence_fingerprint` of the citation that rests on it (`c001`). For the values that cannot be recomputed, check only that they match the fingerprint in the records (the last item above). Check the verbatim text by whether the `verbatim_sha256` of a string the reader copied from the source matches.
  The `verbatim_published` of source `doe2020` is false, and that of `yamada2002` (a source with no excerpts, cited by a pointer citation) is true.
- An absence excerpt (`doe2020#e4`, `doe2020#e5`) has a null `verbatim` and `verbatim_sha256`, and holds its searched terms in `searched_terms`. `verbatim_fingerprint` and `summary_fingerprint` can be recomputed from the searched terms (SPEC §4).
  `e5` has a hit among its searched terms and carries `derived.hits`. `e4`, which has no hit, has an empty string.
- A pointer citation (`c002`) has an empty `excerpts`, an empty-string `evidence_fingerprint`, and the bibliography key in `source`. No approval record is listed for it.
- `derived.part_of_sentence` is false for `e1`, which copies a whole sentence, and null for the absence excerpts `e4` and `e5` (SPEC §12.1).
- In the example with `approval.count_model` true, the approval (`reviewer`) is a `model` whose `family` is `other`, and `counted` under `approvals` in `decided_by` counts `model:other` (a different family from the writer `test`, whose family is `acme`).
- In the `names = "hide"` example, every `by` in the records is null, `family` and `kind` remain, a writer entry (`written_by`) becomes only the kind and the date (`model:acme 2026-01-02`). `people` is empty.

The cite-bridge tests (`tests/test_vectors.py`) check that `vectors.json` is the same as the examples in SPEC.md, and that the items above pass with calculations that follow the text of SPEC alone.
