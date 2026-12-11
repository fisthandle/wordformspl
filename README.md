# Polish Wordforms

Polish language wordforms file for full-text search engines (Manticore Search, Sphinx, etc.).

Maps inflected forms to base forms, e.g. `strzelców > strzelec`, `biegali > biegać`.

## Contents

- `pl_wordforms.zip` — 3,595,799 wordform mappings (11.6 MB compressed, 100.4 MB uncompressed), UTF-8
- `generate.sh` — creates only a candidate `pl_wordforms.txt` from the current SJP.pl Hunspell dictionary

## Source

Historical reference: the [SJP.pl](https://sjp.pl/) Polish dictionary (MySpell/Hunspell format) and the original work from [sphinxsearch-wordforms-pl](https://github.com/m4rcinkowski/sphinxsearch-wordforms-pl).

## Usage with Manticore Search

```sql
CREATE TABLE forum_idx (title text, content text)
  wordforms='/var/lib/manticore/pl_wordforms.txt'
  html_strip='1' min_word_len='2'
  charset_table='non_cjk, U+0105, U+0104->U+0105, U+0107, U+0106->U+0107, U+0119, U+0118->U+0119, U+0142, U+0141->U+0142, U+0144, U+0143->U+0144, U+00F3, U+00D3->U+00F3, U+015B, U+015A->U+015B, U+017A, U+0179->U+017A, U+017C, U+017B->U+017C';
```

Manticore applies [charset_table when loading wordforms](https://manual.manticoresearch.com/Creating_a_table/NLP_and_tokenization/Wordforms).
Keep the [overrides](https://manual.manticoresearch.com/Creating_a_table/NLP_and_tokenization/Low-level_tokenization)
after `non_cjk` to lowercase Polish letters while preserving diacritics.
With `non_cjk` alone, `paczki` and `pączki` collapse to one key, as do
`kupie` and `kupię`. Accent-insensitive search requires resolving these
conflicts before loading the mappings.

## Generating a candidate file

`generate.sh` follows the versioned Hunspell link in the [SJP.pl directory](https://sjp.pl/sl/ort/) and writes only a candidate `pl_wordforms.txt` for review. It uses a longest-prefix heuristic to choose a base form, does not create `pl_wordforms.zip`, and cannot reproduce the published snapshot exactly.

```bash
./generate.sh
```

The generator prints the release filename and SHA-256 of the downloaded ZIP.
It reads `pl_PL.dic` and `pl_PL.aff` from the nested `pl_PL.zip`, passes the
original bytes to `unmunch` and decodes both the dictionary and the expanded
forms using the AFF `SET` declaration (ISO-8859-2 or UTF-8). Output is UTF-8.

Requires: `curl`, `python3`, `hunspell-tools` (for `unmunch`).

## Validation

```bash
make check
```

Runs the generator syntax check, the unit tests in `tests/` (the generator
runs there against mocked `curl` and `unmunch`) and verifies the published ZIP
(format, UTF-8, mapping count, unique source forms after lowercasing, and all
nine Polish diacritics) without downloading data or writing into the repository.

For the snapshot's ASCII and Polish alphabet, lowercasing matches the SQL
example. The checker rejects repeated keys even with identical lemmas.
It does not simulate the full tokenizer for other alphabets or custom tables.
The duplicate check keeps every source form in memory, about 330 MB for the
current snapshot.

## Promoting a candidate

1. Generate only when an update is intended. Record the retrieval date, release
   filename and SHA-256 alongside the change description. The upstream download
   is unpinned, and this generator cannot reconstruct the old snapshot.
2. Review the candidate against the published mappings, including removed
   identity mappings, ambiguous lemmas, diacritics and representative queries
   used by consumers. The checker validates structure, not linguistic quality.
3. Package a separate candidate ZIP, with exactly one root member named
   `pl_wordforms.txt`:

   ```bash
   test ! -e pl_wordforms.candidate.zip && zip -j pl_wordforms.candidate.zip pl_wordforms.txt
   python3 tools/check_artifact.py pl_wordforms.candidate.zip
   ```

   Packaging additionally requires `zip`. This step leaves the published ZIP
   intact. After review, replace `pl_wordforms.zip` with the accepted candidate,
   update the count/size in this README from the actual archive, and run
   `make check`. Do not commit the unpacked candidate.
4. Deliver the accepted snapshot through each consumer's own update procedure.
   The table configuration must point to its extracted file; an existing search
   index needs the consumer's rebuild/reindex procedure to apply new mappings
   to already indexed documents. Verify representative inflected-word queries
   and index completeness after that operation. On a fresh table, check that
   `paczki` → `paczka`, `pączki` → `pączek`, `kupie` → `kupa` and `kupię` →
   `kupić` remain distinct, including uppercase queries. Updating this
   repository alone does not update any running search service.

Keep the previous published Git revision identifiable for recovery. Reverting
this ZIP also requires the consumer's corresponding file/index recovery; there
is no automatic deploy or rollback from this repository.
