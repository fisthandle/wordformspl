# Polish Wordforms

Repozytorium publikuje polskie mapowanie form odmienionych na podstawowe dla Manticore Search/Sphinx. `README.md` opisuje format i użycie. Publikowanym źródłem jest snapshot `pl_wordforms.zip`; `generate.sh` tworzy tylko materiał do review.

## Generowanie i weryfikacja

```bash
bash -n generate.sh
unzip -t pl_wordforms.zip
```

Generator pobiera aktualny, niezapinowany słownik SJP.pl, wymaga `curl`, `python3` i `hunspell-tools` (`unmunch`) oraz tworzy tylko kandydata `pl_wordforms.txt` do review. Nie uruchamiaj go podczas zwykłego przeglądu ani bez potrzeby odświeżenia danych. Opublikowany ZIP zawiera jawne mappingi tożsamościowe, które skrypt celowo pomija.

Po zmianie danych sprawdź kodowanie UTF-8, format `forma > lemat`, liczbę rekordów i kilka reprezentatywnych polskich znaków. Nie commituj rozpakowanego `pl_wordforms.txt`, jeśli nie zmieniono polityki artefaktów projektu.

## Lokalna kontrola i aktualizacja

Wymagane do sprawdzenia snapshotu: Bash, Make, unzip i Python 3.
`make check` sprawdza składnię generatora, testy jednostkowe z `tests/`
(generator na mockach `curl` i `unmunch`) oraz ZIP (UTF-8, format, liczbę
rekordów, unikalność form źródłowych i komplet polskich znaków), bez pobierania
źródeł i zapisywania danych w repozytorium.
Nie dowodzi poprawności językowej lematów.

Repo nie ma usługi ani osobnego builda/deployu. Pełny cykl kandydat → review →
ZIP → aktualizacja konsumenta opisuje [README.md](README.md#promoting-a-candidate).
Generator i publikowany snapshot mają różne kontrakty; nie podmieniaj ZIP
samym wynikiem `generate.sh` bez review różnic.

## Wiedza i plany

- Trwałe reguły zapisuj tutaj albo w `README.md`; nie kopiuj historii rozmów.
- Konkretną, trwałą lekcję utrwal w tym pliku, dokumentacji albo teście.
- Nowy plan w `docs/plans/` musi deklarować status: `draft`, `approved`, `active`, `done` albo `superseded`.

## Test

`make check` waliduje istniejący snapshot bez generowania nowego słownika.
Same testy jednostkowe: `python3 -B -m unittest discover -s tests`.

## Lint

```bash
bash -n generate.sh
```

To kontrola składni powłoki; format i kodowanie danych sprawdza pełna bramka.

## Build

Nie dotyczy: repozytorium danych nie ma etapu kompilacji aplikacji.

Generowanie kandydata i pakowanie ZIP to osobny proces aktualizacji danych
opisany w README; nie uruchamiaj go do zwykłej walidacji.

## Deploy

Nie dotyczy: repozytorium danych nie wdraża usługi ani nie aktualizuje konsumentów automatycznie.

Procedurę przekazania zaakceptowanego snapshotu opisuje README.
