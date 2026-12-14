# Czytania

Widżet z czytaniami mszalnymi na każdy dzień dla zegarka Garmin Instinct 2S /
2S Solar. Czytania na cały rok są zapisane w samej aplikacji, więc zegarek nie
musi łączyć się z telefonem. Po roku wystarczy zbudować i wgrać nową wersję
(patrz [Czytania na kolejny rok](#czytania-na-kolejny-rok)).

| Podgląd | Menu dnia | Czytanie |
| :---: | :---: | :---: |
| ![Podgląd na liście widżetów z nazwą dnia](docs/podglad.png) | ![Menu dnia z nazwą dnia i sygnaturami](docs/menu.png) | ![Początek Ewangelii z tytułem na czarnym pasku](docs/czytanie.png) |

Zrzuty pochodzą z symulatora Connect IQ i są powiększone dwukrotnie. Szare
pola to obudowa zegarka i obramowanie okienka w prawym górnym rogu.

## Obsługa

- **Podgląd.** Na liście widżetów (strzałki od tarczy zegarka) widać nazwę
  dzisiejszego dnia liturgicznego. **GPS** otwiera widżet.
- **Menu dnia.** Pokazuje nazwę dnia, sygnatury czytań i listę czytań. W Boże
  Narodzenie i w inne dni z kilkoma Mszami najpierw wybiera się Mszę. Na końcu
  listy są **Następny dzień** i **Poprzedni dzień**.
- **Czytanie.** Tekst się przewija:
  - **DOWN** albo **GPS** przesuwa go o trzy wiersze w dół, a **UP** w górę;
  - po dojściu do końca następne naciśnięcie otwiera kolejne czytanie;
  - **BACK** wraca do menu;
  - w okienku w prawym górnym rogu jest numer czytania i postęp w procentach.

Na początku czytania u góry ekranu stoi tytuł na czarnym pasku, który łączy się
z czarnym kołem okienka, a pod nim sygnatura. Nagłówek jest złamany na krótsze
wiersze, które mieszczą się obok okienka. Tekst pod nim ma pełną szerokość
ekranu. U góry część wiersza chowa się pod obramowaniem okienka, a na dole w
ściętych rogach. Przesunięcie o trzy wiersze sprawia, że każdy wiersz
przechodzi przez środek ekranu, gdzie widać go w całości.

Akapity rozdziela pusty wiersz, tak jak na stronie z czytaniami. W psalmach
pusty wiersz rozdziela strofy, a refren i aklamacja mają kreskę z lewej
strony.

## Czytania na kolejny rok

Aplikacja zawiera czytania na 365 dni od wybranej daty. Po ostatnim dniu
podgląd pokaże „Brak czytań na dziś”. Wtedy, a najlepiej trochę wcześniej,
trzeba zbudować nową wersję i wgrać ją na zegarek. Czytania pochodzą ze
stron [liturgia.wiara.pl](https://liturgia.wiara.pl/kalendarz/67b53.Czytania-mszalne/),
które publikują je mniej więcej na rok naprzód.

### Jednorazowe przygotowanie

Polecenia z tej sekcji uruchamiaj w katalogu `czytania/`.

Potrzebujesz:

- **Connect IQ SDK.** [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/)
  (sprawdzone z wersją 9.3.0) z plikami urządzenia `instinct2s`. Pobiera je
  SDK Manager po zalogowaniu do konta Garmin. Polecenia `monkeyc`, `monkeydo` i
  `connectiq` są w katalogu `bin` SDK.
- **Java.** Sprawdzone z OpenJDK 26.
- **Python 3.10 lub nowszy.** Wystarczy biblioteka standardowa.
- **Klucz deweloperski.** Każdą kolejną wersję podpisuj tym samym kluczem,
  inaczej zegarek nie zastąpi nią poprzedniej. Klucz tworzy się tak:

```sh
openssl genrsa -out developer_key.pem 4096
openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt \
  -in developer_key.pem -out developer_key.der
```

### Co roku

Przykład dla roku od 1 grudnia 2027. Wpisz datę, od której mają zaczynać się
nowe czytania, w obu poleceniach tę samą.

1. Pobierz strony z czytaniami do katalogu `cache/`. Trwa to około 7 minut,
   jedna strona na sekundę. Przerwane pobieranie można uruchomić ponownie, bo
   pobrane już strony są pomijane.

   ```sh
   python3 tools/fetch_wiara.py --start 2027-12-01 --days 365
   ```

2. Zbuduj dane aplikacji. Skrypt łamie tekst na wiersze i tworzy zasoby w
   `resources/data/` oraz plik `source/Data.mc`. Jeśli strona nie ma jeszcze
   czytań na któryś dzień, skrypt to zgłosi. Wtedy spróbuj później albo
   zmniejsz `--days` (w obu poleceniach).

   ```sh
   python3 tools/build_data.py --start 2027-12-01 --days 365
   ```

3. Skompiluj aplikację:

   ```sh
   monkeyc -f monkey.jungle -d instinct2s -y developer_key.der -r -o bin/Czytania.prg
   ```

   Opcjonalnie sprawdź ją w symulatorze (`connectiq &`, potem
   `monkeydo bin/Czytania.prg instinct2s`).

4. Wgraj ją na zegarek:
   1. Podłącz zegarek kablem USB. Pojawi się jako dysk `GARMIN`.
   2. Skopiuj `bin/Czytania.prg` do folderu `GARMIN/APPS` jako `CZYTANIA.PRG`,
      zastępując poprzednią wersję. Na macOS usuń przy okazji ukryty plik
      `._CZYTANIA.PRG`, który tworzy Finder.
   3. Bezpiecznie odłącz zegarek.

   Przy pierwszej instalacji, jeśli widżet nie pojawi się sam na liście
   widżetów, dodaj go w jej ustawieniach na zegarku.

## Jak to działa

- **Odczyt stron.** `tools/wiara.py` rozpoznaje kilka układów stron:
  - kolejne Msze w jednym dniu;
  - czytania Wigilii Paschalnej na osobnych podstronach;
  - starsze zapisy bez klas CSS.

  Nagrania i stary lekcjonarz są pomijane, tak samo gwiazdki, które w
  psalmach dzielą wersy do śpiewu.
- **Nazwy dni.** Strona z czytaniami nie podaje nazwy dnia, więc liczy ją
  `tools/kalendarz.py`. Okresy i tygodnie wynikają z daty Wielkanocy i
  pierwszej niedzieli Adwentu. Do tego dochodzą uroczystości i święta, także
  polskie, z regułami przenoszenia. Wspomnień nie ma.
- **Łamanie tekstu.** Zegarek nie zdążyłby łamać długich tekstów, a Męka
  Pańska ma kilkanaście tysięcy znaków. Dlatego tekst jest łamany na wiersze
  już przy budowaniu. Szerokości liter czcionki `FONT_TINY` zmierzono w
  symulatorze (`tools/fonts/instinct2s.json`).
- **Zasoby.** Kompilator Connect IQ przyjmuje najwyżej 254 zasoby JSON, a
  widżet ma 64 KB pamięci (podgląd 32 KB). Dlatego:
  - wiersze są zapisane w blokach po 16 i pakowane po kilka KB;
  - zestaw czytań dnia (tytuły, sygnatury, położenie tekstów) jest jednym
    napisem, który zegarek rozkłada dopiero dla wybranego dnia. Zagnieżdżone
    tablice JSON zajmowały na zegarku kilka razy więcej pamięci niż plik i
    widżet kończył się błędem braku pamięci;
  - spis roku ma dla każdego dnia jedną liczbę: numer zestawu czytań i numer
    nazwy dnia;
  - zegarek trzyma w pamięci tylko kilka bloków tekstu.

## Struktura

- `source/`:
  - `DayMenu.mc`: menu dnia;
  - `ReaderView.mc`: przewijany tekst;
  - `CzytaniaGlance.mc`: podgląd na liście widżetów;
  - `Days.mc`: daty i spis dni;
  - `Data.mc`: generowany.
- `tools/`:
  - `fetch_wiara.py`: pobieranie;
  - `wiara.py`: odczyt stron;
  - `kalendarz.py`: nazwy dni;
  - `build_data.py`: budowanie danych;
  - `fonts/instinct2s.json`: szerokości liter.
- `../common/`: czcionka tekstu (wspólna z Biblią).
- `resources/`: ikona i nazwa. Wygenerowane dane trafiają do `resources/data/`.

## Licencja i prawa do tekstów

Kod jest udostępniony na licencji [MIT](LICENSE).

Teksty czytań pochodzą z Lekcjonarza mszalnego (Biblia Tysiąclecia, ©
Wydawnictwo Pallottinum) i nie są częścią repozytorium. Pobrane strony
(`cache/`), wygenerowane dane (`resources/data/`, `source/Data.mc`) i zbudowany
plik `.prg` służą tylko do własnego użytku.

Garmin, Instinct i Connect IQ to znaki towarowe Garmin Ltd. lub jej spółek
zależnych. Projekt nie jest powiązany z firmą Garmin.
