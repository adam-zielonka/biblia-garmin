# Nowy i Stary Testament

Biblia Tysiąclecia na zegarek Garmin Instinct 2S / 2S Solar w pięciu widżetach
o wspólnym kodzie. Każdy wariant to osobna aplikacja:

| Wariant | Aplikacja | Księgi | Plik na zegarku |
| --- | --- | --- | --- |
| `nt` | Nowy Testament | 27 ksiąg, 260 rozdziałów | `NOWYTEST.PRG` |
| `pt` | Pięcioksiąg | Rdz–Pwt | `PIECIOKS.PRG` |
| `hi` | Księgi historyczne | Joz–2 Mch | `HISTORYC.PRG` |
| `md` | Księgi mądrościowe | Hi–Syr, z Psalmami | `MADROSCI.PRG` |
| `pr` | Księgi prorockie | Iz–Ml | `PROROCKI.PRG` |

Stary Testament jest podzielony na cztery aplikacje, bo cały nie mieści się w
pamięci widżetu (64 KB). Każdy zasób z tekstem zajmuje w pamięci zegarka stałą
porcję, ok. 50 B, nawet gdy nie jest wczytany. Przy 660 zasobach widżet
potrzebowałby ok. 68 KB, a każda z czterech części potrzebuje 33–42 KB.

| Podgląd | Menu | Rozdział |
| :---: | :---: | :---: |
| ![Podgląd z miejscem czytania](docs/nt-podglad.png) | ![Menu z pozycją Kontynuuj](docs/nt-menu.png) | ![Początek Mt 5 z tytułem na czarnym pasku](docs/nt-rozdzial.png) |

Zrzuty pochodzą z symulatora Connect IQ i są powiększone dwukrotnie.

## Obsługa

- **Podgląd.** Na liście widżetów widać, gdzie skończyło się czytanie, np.
  „Łk 2 · 34%”. **GPS** otwiera widżet.
- **Menu.** Najpierw jest **Kontynuuj**, czyli powrót do miejsca, w którym
  skończyło się czytanie.
  - **Nowy Testament** ma potem grupy: Ewangelie, Dzieje, Listy św. Pawła,
    Listy katolickie i Apokalipsa.
  - **Części Starego Testamentu** pokazują od razu swoje księgi.
  - **Nazwy ksiąg** są krótkie, np. „Mateusza”, „1 Koryntian”, „Izajasza”.
    Systemowe menu pokazuje zaznaczoną pozycję dużą pogrubioną czcionką tylko
    wtedy, gdy mieści się w jednym wierszu, a z niezaznaczonych pokazuje tylko
    pierwszy wiersz.
- **Rozdziały.** Lista rozdziałów ma jako podpis pierwszy tytuł sekcji. Księgi
  dłuższe niż 30 rozdziałów mają najpierw przedziały po 10, np.
  „Psalmy 21–30”.
- **Czytanie.** Tekst się przewija:
  - **DOWN** albo **GPS** przesuwa go o trzy wiersze w dół, a **UP** w górę;
  - po końcu rozdziału kolejne naciśnięcie otwiera następny rozdział, także w
    następnej księdze;
  - **BACK** wraca do menu;
  - w okienku w prawym górnym rogu jest numer rozdziału i postęp w procentach.

Na początku rozdziału u góry stoi skrót księgi z numerem rozdziału na czarnym
pasku, a pod nim pełna nazwa księgi.

- **Tytuły sekcji** mają kreskę z lewej strony.
- **Akapity** rozdziela pusty wiersz.
- **Psalmy i inne utwory poetyckie** mają kolejne wiersze jeden pod drugim. Za
  długi wiersz łamie się, a dalszy ciąg ma wcięcie.
- **Numery wersetów** są w tekście. Przypisy są pominięte.

## Budowanie

Polecenia uruchamiaj w katalogu `biblia/`. Potrzebne narzędzia są opisane w
[głównym README](../README.md).

```sh
python3 tools/fetch_deon.py --testament nt     # Nowy Testament: 260 rozdziałów, ok. 7 minut
python3 tools/fetch_deon.py --testament st     # Stary Testament: 1068 rozdziałów, ok. 30 minut

python3 tools/build_data.py --testament nt     # i tak samo pt, hi, md, pr
monkeyc -f monkey-nt.jungle -d instinct2s -y developer_key.der -r -o bin/NowyTestament.prg
monkeyc -f monkey-pt.jungle -d instinct2s -y developer_key.der -r -o bin/Piecioksiag.prg
monkeyc -f monkey-hi.jungle -d instinct2s -y developer_key.der -r -o bin/KsiegiHistoryczne.prg
monkeyc -f monkey-md.jungle -d instinct2s -y developer_key.der -r -o bin/KsiegiMadrosciowe.prg
monkeyc -f monkey-pr.jungle -d instinct2s -y developer_key.der -r -o bin/KsiegiProrockie.prg
```

### Pobieranie

`fetch_deon.py` pobiera rozdziały z biblia.deon.pl do `cache/` (jedna strona
na 1,5 s) i pomija już pobrane:

- **Adres.** Rozdział otwiera się po skrócie, np. `otworz.php?skrot=Rdz 27`.
- **Gdy skrót zawodzi.** Ten adres czasem zwraca stronę bez tekstu: chwilowy
  błąd bazy danych serwera, a dla niektórych rozdziałów stale. Wtedy skrypt
  próbuje numeru rozdziału (`rozdzial.php?id=`):
  - numer poprzedniego rozdziału plus jeden;
  - dla pierwszego rozdziału księgi numer drugiego minus jeden.

  W obu przypadkach sprawdza, że strona pokazuje właściwy rozdział.
- **Zapasowe źródło.** Rozdziały, których biblia.deon.pl w ogóle nie oddaje (np.
  Ps 101 i Ps 112), skrypt bierze z [twojabiblia.pl](https://twojabiblia.pl/).
  To ten sam przekład. Zapisuje je jako `*.tb.html`.
- **Kontrola liczby rozdziałów.** Na końcu każdej księgi skrypt sprawdza, że
  liczba rozdziałów w `tools/ksiegi.py` się zgadza.

### Budowanie danych

`build_data.py` łamie tekst na wiersze i tworzy dane w `variants/<wariant>/`.
Sprawdza też, czy nazwa każdej księgi mieści się w jednym wierszu menu.
Kompilator przyjmuje najwyżej 254 zasoby JSON. Gdyby paczek tekstu było
więcej, reszta trafiłaby do zasobów napisowych (osobny limit). Po podziale
Starego Testamentu żadna aplikacja tego nie potrzebuje.

## Struktura

- `source/`: wspólny kod:
  - `BookMenu.mc`: menu ksiąg i rozdziałów;
  - `ReaderView.mc`: przewijany rozdział;
  - `BibliaGlance.mc`: podgląd;
  - `Position.mc`: zapamiętane miejsce czytania.
- `../common/`: czcionka tekstu (wspólna z Czytaniami).
- `variants/<wariant>/`: nazwa i ikona, a po zbudowaniu dane
  (`resources/data`, `source/Data.mc`).
- `manifest-<wariant>.xml` i `monkey-<wariant>.jungle`: każdy wariant ma
  własny identyfikator aplikacji.
- `tools/`:
  - `ksiegi.py`: księgi, krótkie nazwy i grupy;
  - `fetch_deon.py`: pobieranie;
  - `deon.py`: odczyt rozdziałów z obu stron;
  - `build_data.py`: budowanie danych;
  - `fonts/instinct2s.json`: szerokości liter.
