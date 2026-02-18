# Polish Wordforms

Polish language wordforms file for full-text search engines (Manticore Search, Sphinx, etc.).

Maps inflected forms to base forms, e.g. `strzelców > strzelec`, `biegali > biegać`.

## Contents

- `pl_wordforms.zip` — 3.6M wordform mappings (12MB compressed, 96MB uncompressed), UTF-8
- `generate.sh` — script to regenerate from SJP.pl MySpell dictionary

## Source

Generated from the [SJP.pl](https://sjp.pl/) Polish dictionary (MySpell/Hunspell format) using the original work from [sphinxsearch-wordforms-pl](https://github.com/m4rcinkowski/sphinxsearch-wordforms-pl).

## Usage with Manticore Search

```sql
CREATE TABLE forum_idx (title text, content text)
  wordforms='/var/lib/manticore/pl_wordforms.txt'
  html_strip='1' min_word_len='2' charset_table='non_cjk';
```

## Regenerating

To regenerate from an updated SJP dictionary:

```bash
./generate.sh
```

Requires: `curl`, `python3`, `hunspell-tools` (for `unmunch`).
