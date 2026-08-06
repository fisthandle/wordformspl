# Polish Wordforms

Polish language wordforms file for full-text search engines (Manticore Search, Sphinx, etc.).

Maps inflected forms to base forms, e.g. `strzelców > strzelec`, `biegali > biegać`.

## Contents

- `pl_wordforms.zip` — 3,595,799 wordform mappings (11.6 MB compressed, 100.4 MB uncompressed), UTF-8
- `generate.sh` — creates only a candidate `pl_wordforms.txt` from the current SJP.pl MySpell dictionary

## Source

Historical reference: the [SJP.pl](https://sjp.pl/) Polish dictionary (MySpell/Hunspell format) and the original work from [sphinxsearch-wordforms-pl](https://github.com/m4rcinkowski/sphinxsearch-wordforms-pl).

## Usage with Manticore Search

```sql
CREATE TABLE forum_idx (title text, content text)
  wordforms='/var/lib/manticore/pl_wordforms.txt'
  html_strip='1' min_word_len='2' charset_table='non_cjk';
```

## Generating a candidate file

`generate.sh` downloads the current, unpinned SJP.pl dictionary and writes only a candidate `pl_wordforms.txt` for review. It uses a longest-prefix heuristic to choose a base form, does not create `pl_wordforms.zip`, and cannot reproduce the published snapshot exactly.

```bash
./generate.sh
```

Requires: `curl`, `python3`, `hunspell-tools` (for `unmunch`).

## Validation

```bash
make check
```

Runs the generator syntax check and verifies the published ZIP (format,
UTF-8, mapping count, and Polish diacritics) without downloading data or
writing files.
