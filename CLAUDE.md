# Polish Wordforms

Repozytorium publikuje polskie mapowanie form odmienionych na podstawowe dla Manticore Search/Sphinx. `README.md` opisuje format i użycie. Publikowanym źródłem jest snapshot `pl_wordforms.zip`; `generate.sh` tworzy tylko materiał do review.

## Generowanie i weryfikacja

```bash
bash -n generate.sh
unzip -t pl_wordforms.zip
```

Generator pobiera aktualny, niezapinowany słownik SJP.pl, wymaga `curl`, `python3` i `hunspell-tools` (`unmunch`) oraz tworzy tylko kandydata `pl_wordforms.txt` do review. Nie uruchamiaj go podczas zwykłego przeglądu ani bez potrzeby odświeżenia danych. Opublikowany ZIP zawiera jawne mappingi tożsamościowe, które skrypt celowo pomija.

Po zmianie danych sprawdź kodowanie UTF-8, format `forma > lemat`, liczbę rekordów i kilka reprezentatywnych polskich znaków. Nie commituj rozpakowanego `pl_wordforms.txt`, jeśli nie zmieniono polityki artefaktów projektu.

## Test

Kanoniczna lokalna bramka sprawdza składnię generatora i opublikowany artefakt bez pobierania danych ani zapisywania plików:

```bash
make check
```

## Build (brak targetu)

Repozytorium nie ma osobnego kroku build ani workflow. `pl_wordforms.zip` jest publikowanym snapshotem, a `generate.sh` tworzy wyłącznie kandydat `pl_wordforms.txt`. Lokalny preflight artefaktu to:

```bash
make check
```

To polecenie nie generuje ani nie podmienia artefaktów.

## Lint

Nie ma osobnego lintera; kontrola składni generatora wykonywana lokalnie:

```bash
bash -n generate.sh
```

## Run

Generator nie uruchamia usługi. Odświeżenie danych jest ręczne, pobiera niezapinowany słownik SJP.pl i zapisuje ignorowany kandydat `pl_wordforms.txt`; uruchamiaj je tylko przy celowym review:

```bash
./generate.sh
```

## Deploy (manual / no target)

Repozytorium nie ma targetu deploy, automatycznego workflow ani usługi produkcyjnej. Przekazanie snapshotu jest manualne; przed nim wykonaj wyłącznie lokalny, bezskutkowy preflight:

```bash
make check
```

Nie wykonuj SSH ani nie udawaj wdrożenia usługi.

## Wiedza i plany

- Trwałe reguły zapisuj tutaj albo w `README.md`; nie kopiuj historii rozmów.
- `.codex/napkin.md` twórz dopiero, gdy istnieje konkretna, nieoczywista lekcja do zachowania.
- Nowy plan w `docs/plans/` musi deklarować status: `draft`, `approved`, `active`, `done` albo `superseded`.
