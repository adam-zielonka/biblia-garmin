# Nowy i Stary Testament

Dwa widżety z Biblią Tysiąclecia dla zegarka Garmin Instinct 2S / 2S Solar.
Oba mają wspólny kod, a różnią się wariantem: `nt` to Nowy Testament (27 ksiąg,
260 rozdziałów), `st` to Stary Testament (46 ksiąg, 1068 rozdziałów).

| Podgląd | Menu | Rozdział |
| :---: | :---: | :---: |
| ![Podgląd z miejscem czytania](docs/nt-podglad.png) | ![Menu z pozycją Kontynuuj](docs/nt-menu.png) | ![Początek Mt 5 z tytułem na czarnym pasku](docs/nt-rozdzial.png) |

Zrzuty pochodzą z symulatora Connect IQ i są powiększone dwukrotnie.

## Obsługa

- **Podgląd.** Na liście widżetów widać, gdzie skończyło się czytanie, np.
  „Łk 2 · 34%”. **GPS** otwiera widżet.
- **Menu.** Najpierw jest **Kontynuuj**, czyli powrót do miejsca, w którym
  skończyło się czytanie. Potem są księgi. W Starym Testamencie księgi są w
  grupach: Pięcioksiąg, Księgi historyczne, Księgi mądrościowe i Księgi
  prorockie.
- **Rozdziały.** Po wybraniu księgi pojawia się lista rozdziałów, z pierwszym
  tytułem sekcji jako podpisem. Księgi dłuższe niż 30 rozdziałów mają najpierw
  przedziały po 10, np. „Psalmy 21–30”.
- **Czytanie.** Tekst się przewija:
  - **DOWN** albo **GPS** przesuwa go o trzy wiersze w dół, a **UP** w górę;
  - po końcu rozdziału kolejne naciśnięcie otwiera następny rozdział, także w
    następnej księdze;
  - **BACK** wraca do menu;
  - w okienku w prawym górnym rogu jest numer rozdziału i postęp w procentach.

Na początku rozdziału u góry stoi skrót księgi z numerem rozdziału na czarnym
pasku, a pod nim pełna nazwa księgi. Tytuły sekcji mają kreskę z lewej strony,
a akapity rozdziela pusty wiersz. Numery wersetów są w tekście, przypisy są
pominięte.

## Budowanie

Polecenia uruchamiaj w katalogu `biblia/`. Potrzebne narzędzia są opisane w
[głównym README](../README.md).

```sh
# Nowy Testament: 260 rozdziałów, ok. 7 minut pobierania
python3 tools/fetch_deon.py --testament nt
python3 tools/build_data.py --testament nt
monkeyc -f monkey-nt.jungle -d instinct2s -y developer_key.der -r -o bin/NowyTestament.prg

# Stary Testament: 1068 rozdziałów, ok. 30 minut pobierania
python3 tools/fetch_deon.py --testament st
python3 tools/build_data.py --testament st
monkeyc -f monkey-st.jungle -d instinct2s -y developer_key.der -r -o bin/StaryTestament.prg
```

### Pobieranie

`fetch_deon.py` pobiera rozdziały z biblia.deon.pl do `cache/` (jedna strona
na 1,5 s) i pomija już pobrane:

- **Adres.** Rozdział otwiera się po skrócie, np. `otworz.php?skrot=Rdz 27`.
- **Gdy skrót zawodzi.** Ten adres czasem zwraca stronę bez tekstu: chwilowy
  błąd bazy danych serwera, a dla niektórych rozdziałów stale. Wtedy skrypt
  bierze numer poprzedniego rozdziału plus jeden (`rozdzial.php?id=`) i
  sprawdza, że strona pokazuje właściwy rozdział.
- **Kontrola liczby rozdziałów.** Na końcu każdej księgi skrypt sprawdza, że
  liczba rozdziałów w `tools/ksiegi.py` się zgadza.

### Budowanie danych

`build_data.py` łamie tekst na wiersze i tworzy dane w `variants/<nt|st>/`.
Kompilator przyjmuje najwyżej 254 zasoby JSON i osobno 254 napisy. Stary
Testament nie mieści się w samych zasobach JSON, więc część paczek tekstu jest
zapisana jako napisy.

## Struktura

- `source/`: wspólny kod:
  - `BookMenu.mc`: menu ksiąg i rozdziałów;
  - `ReaderView.mc`: przewijany rozdział;
  - `BibliaGlance.mc`: podgląd;
  - `Position.mc`: zapamiętane miejsce czytania.
- `variants/nt`, `variants/st`: nazwa i ikona, a po zbudowaniu dane
  (`resources/data`, `source/Data.mc`).
- `manifest-nt.xml` z `monkey-nt.jungle` i `manifest-st.xml` z
  `monkey-st.jungle`. Warianty mają różne identyfikatory, więc są osobnymi
  aplikacjami.
- `tools/`:
  - `ksiegi.py`: lista ksiąg;
  - `fetch_deon.py`: pobieranie;
  - `deon.py`: odczyt rozdziałów;
  - `build_data.py`: budowanie danych;
  - `fonts/instinct2s.json`: szerokości liter.
