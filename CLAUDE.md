# Polish Wordforms

Repozytorium publikuje polskie mapowanie form odmienionych na podstawowe dla Manticore Search/Sphinx. `README.md` opisuje format i użycie. Publikowanym źródłem jest snapshot `pl_wordforms.zip`; `generate.sh` tworzy tylko materiał do review.

## Generowanie i weryfikacja

```bash
bash -n generate.sh
unzip -t pl_wordforms.zip
```

Generator pobiera aktualny, niezapinowany słownik SJP.pl, wymaga `curl`, `python3` i `hunspell-tools` (`unmunch`) oraz tworzy tylko kandydata `pl_wordforms.txt` do review. Nie uruchamiaj go podczas zwykłego przeglądu ani bez potrzeby odświeżenia danych. Opublikowany ZIP zawiera jawne mappingi tożsamościowe, które skrypt celowo pomija.

Po zmianie danych sprawdź kodowanie UTF-8, format `forma > lemat`, liczbę rekordów i kilka reprezentatywnych polskich znaków. Nie commituj rozpakowanego `pl_wordforms.txt`, jeśli nie zmieniono polityki artefaktów projektu.

## Wiedza i plany

- Trwałe reguły zapisuj tutaj albo w `README.md`; nie kopiuj historii rozmów.
- `.codex/napkin.md` twórz dopiero, gdy istnieje konkretna, nieoczywista lekcja do zachowania.
- Nowy plan w `docs/plans/` musi deklarować status: `draft`, `approved`, `active`, `done` albo `superseded`.
