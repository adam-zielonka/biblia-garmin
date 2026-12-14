# Biblia na zegarek Garmin

Widżety dla zegarka Garmin Instinct 2S / 2S Solar: czytania mszalne i cała
Biblia Tysiąclecia. Wszystkie działają bez telefonu, bo teksty są zapisane w
samych aplikacjach. Stary Testament jest w czterech aplikacjach, bo cały nie
mieści się w pamięci jednego widżetu.

| Aplikacja | Katalog | Zawartość | Plik na zegarku |
| --- | --- | --- | --- |
| Czytania | [`czytania/`](czytania) | czytania mszalne na każdy dzień, na rok naprzód | `CZYTANIA.PRG` |
| Nowy Testament | [`biblia/`](biblia), wariant `nt` | 27 ksiąg Biblii Tysiąclecia | `NOWYTEST.PRG` |
| Pięcioksiąg | [`biblia/`](biblia), wariant `pt` | Stary Testament: Rdz–Pwt | `PIECIOKS.PRG` |
| Księgi historyczne | [`biblia/`](biblia), wariant `hi` | Stary Testament: Joz–2 Mch | `HISTORYC.PRG` |
| Księgi mądrościowe | [`biblia/`](biblia), wariant `md` | Stary Testament: Hi–Syr, z Psalmami | `MADROSCI.PRG` |
| Księgi prorockie | [`biblia/`](biblia), wariant `pr` | Stary Testament: Iz–Ml | `PROROCKI.PRG` |

Wspólne dla wszystkich:

- **Wygląd.** Tekst przewija się po trzy wiersze. Tytuł stoi na czarnym pasku,
  który łączy się z czarnym kołem okienka. Akapity rozdziela pusty wiersz.
- **Łamanie wierszy.** Tekst jest łamany na komputerze według zmierzonych w
  symulatorze szerokości liter. Zegarek tylko go wyświetla.
- **Zasoby.** Dane są w małych, płaskich zasobach. Widżet ma tylko 64 KB
  pamięci, a zagnieżdżone tablice JSON zajmują na zegarku kilka razy więcej
  niż plik. Długie spisy liczb są zapisane w napisach, bo każda liczba w
  tablicy zajmuje ok. 13 B. Czytnik trzyma w pamięci tylko bieżący wiersz spisu
  rozdziałów i najwyżej trzy bloki po 16 wierszy tekstu.
- **Czcionka.** Systemowa czcionka `FONT_TINY` ma źle narysowane niektóre znaki.
  Małe „a” jest o piksel wyższe od pozostałych liter. Litery ą, ę, ć, ń, ó, ś,
  ź, ż mają zbędny piksel nad literą i krzywy kształt, a « i „ zlewają się w
  plamę. Tekst jest więc pisany poprawioną kopią tej czcionki z katalogu
  [`common/`](common), zbudowaną przez `common/tools/make_font.py`. Szerokości
  liter są takie same, więc łamanie wierszy się nie zmienia.

Szczegóły budowania są w README każdej aplikacji.

## Instalacja na zegarku

1. Podłącz zegarek kablem USB. Pojawi się jako dysk `GARMIN`.
2. Skopiuj zbudowany plik `.prg` do folderu `GARMIN/APPS` pod nazwą z tabeli.
   Na macOS usuń przy okazji ukryty plik `._*.PRG`, który tworzy Finder. Potem
   bezpiecznie odłącz zegarek.
3. Jeśli widżet nie pojawi się sam na liście widżetów, dodaj go w jej
   ustawieniach na zegarku.

## Potrzebne narzędzia

- **Connect IQ SDK.** [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/)
  (sprawdzone z wersją 9.3.0) z plikami urządzenia `instinct2s`. Pobiera je
  SDK Manager po zalogowaniu do konta Garmin.
- **Java.** Sprawdzone z OpenJDK 26.
- **Python 3.10 lub nowszy.** Wystarczy biblioteka standardowa.
- **Klucz deweloperski.** Każdą kolejną wersję podpisuj tym samym kluczem,
  inaczej zegarek nie zastąpi nią poprzedniej. Klucz tworzy się tak:

```sh
openssl genrsa -out developer_key.pem 4096
openssl pkcs8 -topk8 -inform PEM -outform DER -nocrypt \
  -in developer_key.pem -out developer_key.der
```

## Licencja i prawa do tekstów

Kod jest udostępniony na licencji [MIT](LICENSE).

Teksty nie są częścią repozytorium. Czytania pochodzą z liturgia.wiara.pl
(Lekcjonarz mszalny), Biblia Tysiąclecia z biblia.deon.pl (brakujące tam
rozdziały z twojabiblia.pl). Teksty: © Wydawnictwo Pallottinum. Skrypty
pobierają je do katalogów `cache/`. Pobrane strony, wygenerowane z nich dane i
zbudowane pliki `.prg` służą tylko do własnego użytku.

Garmin, Instinct i Connect IQ to znaki towarowe Garmin Ltd. lub jej spółek
zależnych. Projekt nie jest powiązany z firmą Garmin.
