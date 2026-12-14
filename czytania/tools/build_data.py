#!/usr/bin/env python3
"""Buduje dane aplikacji z pobranych czytań (cache/).

Każdy dzień ma czytania ze swojej strony na liturgia.wiara.pl (strona
publikuje je mniej więcej na rok naprzód). Powtarzające się teksty, np. ten sam
psalm, są zapisane raz.

Tekst jest łamany na wiersze już tutaj: szerokości liter czcionki FONT_TINY
zmierzono w symulatorze (tools/fonts/instinct2s.json). Wiersze mają pełną
szerokość ekranu. Przy przewijaniu każdy wiersz przechodzi przez środek ekranu,
gdzie widać go w całości, choć u góry przykrywa go obramowanie okienka.

Wynik:
  resources/data/y<RRRR>.json  dni roku: zestaw czytań * 1000 + nazwa dnia (albo -1)
  resources/data/n<K>.json     nazwy dni do menu
  resources/data/g<K>.json     nazwy dni do podglądu (małe części: podgląd ma tylko 32 KB pamięci)
  resources/data/s<K>.json     zestawy czytań, każdy jako jeden napis (patrz encode_set)
  resources/data/c<K>.json     paczki bloków tekstu (wiersze rozdzielone \\n)
  resources/data/data.xml      deklaracje zasobów
  source/Data.mc               stałe: zakres dat, identyfikatory zasobów, układ tekstu

    python3 tools/build_data.py --start 2026-12-01 --days 365
"""
import argparse
import calendar
import datetime as dt
import json
import math
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kalendarz import day_name  # noqa: E402
from wiara import Day, Reading, parse_day  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

FONT = "tiny"                  # Graphics.FONT_TINY: Roboto 15 px, wyraźna na ekranie MIP
LINE_H = 17                    # odstęp wierszy
INK_TOP = 5                    # pierwszy wiersz pikseli z tuszem względem y rysowania
TEXT_LEFT, TEXT_RIGHT = 2, 153  # wiersz tekstu na całą szerokość głównego ekranu
# Pas, w którym wiersz widać w całości: poniżej okienka, powyżej ściętych rogów.
BAND_TOP, BAND_BOTTOM = 63, 130
TOP0 = BAND_TOP - INK_TOP      # na początku pierwszy wiersz tekstu stoi u góry tego pasa
END_Y = BAND_BOTTOM - LINE_H - 4  # na końcu ostatni wiersz stoi u dołu pasa
# Nad tekstem, w górnej części ekranu, stoi nagłówek: tytuł i sygnatura. Wiersze są
# tam krótsze (ścięty róg i okienko), więc nagłówek ma własne łamanie. Zakresy x
# odczytane z kształtu ekranu (instinct2s.png z katalogu urządzeń Connect IQ)
# dla wierszy rysowanych na y = HEADER_Y0 + k * LINE_H; dalsze mają pełną szerokość.
HEADER_Y0 = 2
HEADER_SLOTS = [(16, 97), (2, 97), (2, 100), (2, 114)]
HEADER_GAP = 4                 # odstęp między nagłówkiem a tekstem
STEP_LINES = 3                 # przesunięcie na jedno naciśnięcie; 3 wiersze mieszczą się w pasie,
                               # więc każdy wiersz choć raz jest widoczny w całości
INDENT = 8                     # wcięcie kolejnych wierszy wersu w psalmie
BAR = 5                        # miejsce na pionową kreskę przy refrenie
BLOCK_LINES = 16               # tyle wierszy zegarek wczytuje naraz (ekran mieści ok. 8)

# Znaczniki na początku wiersza (zegarek je odcina i rysuje odpowiedni styl).
# Te znaki nie występują w tekstach czytań, a w JSON zajmują po jednym bajcie.
TITLE, MARK, INDENTED = "^", "@", "~"

MAX_JSON_RESOURCES = 254       # limit kompilatora na członków modułu Rez.JsonData
# Wczytany zasób zajmuje na zegarku kilka razy więcej niż plik JSON, a widżet ma
# tylko 64 KB pamięci. Dlatego spisy są w małych częściach, a zestawy czytań
# to napisy, nie zagnieżdżone tablice (każda tablica i napis to osobny obiekt).
PART_BYTES = 4 * 1024
GLANCE_PART_BYTES = 1536       # części dla podglądu muszą być małe
NAME_BASE = 1000               # w spisie roku: zestaw * NAME_BASE + nazwa


class Layout:
    def __init__(self, widths: dict[str, int]):
        self.widths = widths

    def width(self, text: str) -> int:
        try:
            return sum(self.widths[c] for c in text)
        except KeyError as exc:
            raise SystemExit(f"brak szerokości znaku {exc.args[0]!r} (U+{ord(exc.args[0]):04X}) w czcionce")

    def wrap(self, text: str, avail) -> list[str]:
        """Łamie wiersz tekstu; avail(i) to szerokość dostępna dla i-tego wiersza."""
        lines: list[str] = []
        cur = ""
        for word in text.split(" "):
            if not word:
                continue
            cand = word if not cur else cur + " " + word
            if self.width(cand) <= avail(len(lines)):
                cur = cand
                continue
            if cur:
                lines.append(cur)
                cur = ""
            while self.width(word) > avail(len(lines)):      # słowo dłuższe niż wiersz
                cut = len(word)
                while cut > 1 and self.width(word[:cut]) > avail(len(lines)):
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            cur = word
        if cur or not lines:
            lines.append(cur)
        return lines

    def lines(self, reading: Reading) -> tuple[list[str], int]:
        """Wiersze czytania i liczba wierszy nagłówka (tytuł i sygnatura) na początku."""
        header: list[str] = []
        out: list[str] = []
        full = TEXT_RIGHT - TEXT_LEFT + 1

        def slot(k: int) -> tuple[int, int]:
            return HEADER_SLOTS[k] if k < len(HEADER_SLOTS) else (TEXT_LEFT, TEXT_RIGHT)

        def emit_header(prefix: str, text: str):
            start = len(header)
            for line in self.wrap(text, lambda i: slot(start + i)[1] - slot(start + i)[0] + 1):
                header.append(prefix + line)

        def emit(prefix: str, text: str, first_indent: int, rest_indent: int, extra: int = 0):
            def avail(i: int) -> int:
                return full - (first_indent if i == 0 else rest_indent) - extra
            for i, line in enumerate(self.wrap(text, avail)):
                indent = first_indent if i == 0 else rest_indent
                out.append(prefix + (INDENTED if indent else "") + line)

        def blank():
            if out and out[-1]:
                out.append("")

        emit_header(TITLE, reading.title)
        if reading.ref:
            emit_header("", reading.ref)
        for n, para in enumerate(reading.paras):
            mark = MARK if para.style == "r" else ""
            extra = BAR if mark else 0
            if reading.verse:
                if n:
                    blank()
                for line in para.text.split("\n"):
                    emit(mark, line, 0, INDENT, extra)
            else:
                # akapity rozdziela pusty wiersz, jak na stronie z czytaniami
                if n:
                    blank()
                for line in para.text.split("\n"):
                    emit(mark, line, 0, 0, extra)
        while out and not out[-1]:
            out.pop()
        return header + out, len(header)


GLANCE_W = 92                  # podgląd: szerokość tekstu na lewo od okienka
MENU_FONT = "small"            # czcionka etykiet w systemowym menu (Menu2)
MENU_W = 136                   # szerokość etykiety w menu, zanim utnie ją prawa krawędź
# Krótsze nazwy do podglądu, stosowane po kolei, dopóki nazwa się nie zmieści.
ABBREVIATIONS = [
    (r" \((Gaudete|Laetare)\)$", ""),
    (r"^Niedziela Zmartwychwstania Pańskiego$", "Wielkanoc"),
    (r"^Najświętszego Ciała i Krwi Chrystusa$", "Boże Ciało"),
    (r"^Wspomnienie wszystkich wiernych zmarłych$", "Dzień Zaduszny"),
    (r"^Jezusa Chrystusa, Króla Wszechświata$", "Chrystusa Króla"),
    (r"^Jezusa Chrystusa, Najwyższego i Wiecznego Kapłana$", "Chrystusa Kapłana"),
    (r"^Niedziela Zesłania Ducha Świętego$", "Zesłanie Ducha Świętego"),
    (r"^Wielka Sobota – ", ""),
    (r"^Niedziela Palmowa Męki Pańskiej$", "Niedziela Palmowa"),
    (r"^(\w+) dzień w oktawie Narodzenia Pańskiego$", "Oktawa Narodzenia Pańskiego"),
    (r"^Rocznica poświęcenia ", "Poświęcenie "),
    (r"^Najświętszego Serca", "Serca"),
    (r"Najświętszej Maryi Panny Częstochowskiej", "Matki Bożej Częstochowskiej"),
    (r"Najświętszej Maryi Panny", "NMP"),
    (r"^(Uroczystość|Święto) ", ""),
    (r"^Świętych ", "Śś. "),
    (r" tygodnia ", " tyg. "),
    (r"^Poniedziałek ", "Pn "), (r"^Wtorek ", "Wt "), (r"^Środa ", "Śr "),
    (r"^Czwartek ", "Czw "), (r"^Piątek ", "Pt "), (r"^Sobota ", "Sob "),
    (r"Wielkiego Postu", "Wlk. Postu"),
    (r"wielkanocnego", "wielkan."),
    (r"Narodzenia Pańskiego", "Nar. Pańskiego"),
    (r"Objawieniu Pańskim", "Objawieniu"),
    (r"Niedziela zwykła", "Niedz. zwykła"),
    (r"Chrzciciela", "Chrzc."),
    (r"Świętego$", "Św."),
    (r"Szymona i Judy Tadeusza", "Szymona i Judy"),
    (r"[,:].*$", ""),                     # dopiski po przecinku: "Apostoła", "patrona Europy"...
]


def fit(layout: Layout, text: str, width: int, max_lines: int = 2, abbreviate: bool = True) -> str:
    """Tekst złamany na najwyżej max_lines wierszy; najpierw skróty, na końcu wielokropek.

    Systemowe menu i podgląd łamią tekst same, ale nie liczą się z kształtem
    ekranu, więc łamiemy go tutaj, a wiersze rozdzielamy znakiem \\n.
    """
    def lines_of(t):
        return layout.wrap(t, lambda i: width)
    lines = lines_of(text)
    for pattern, short in ABBREVIATIONS if abbreviate else []:
        if len(lines) <= max_lines:
            break
        text = re.sub(pattern, short, text)
        lines = lines_of(text)
    if len(lines) > max_lines:
        last = lines[max_lines - 1]
        while layout.width(last + "…") > width:
            last = last[:-1].rstrip()
        lines = lines[:max_lines - 1] + [last + "…"]
    return "\n".join(lines)


def json_size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


GROUP_SEP, ITEM_SEP, FIELD_SEP = "#", "|", ";"


def encode_set(summary: str, groups: list) -> str:
    """Zestaw czytań jako jeden napis.

    sygnatury#nazwa Mszy|czytanie|czytanie#nazwa kolejnej Mszy|...
    czytanie: nr tytułu;paczka;blok;liczba wierszy;wiersze nagłówka;sygnatura (sygnatura na końcu,
    bo sama może zawierać średnik).
    """
    for t in [summary] + [g[0] for g in groups] + [item[1] for g in groups for item in g[1]]:
        if GROUP_SEP in t or ITEM_SEP in t:
            raise SystemExit(f"separator w opisie zestawu: {t!r}")
    parts = [summary]
    for label, items in groups:
        fields = [label] + [FIELD_SEP.join([str(i[0]), str(i[2]), str(i[3]), str(i[4]), str(i[5]), i[1]])
                            for i in items]
        parts.append(ITEM_SEP.join(fields))
    return GROUP_SEP.join(parts)


def split_parts(entries: list, limit: int = PART_BYTES) -> int:
    """Stała liczba wpisów na część, tak żeby żadna część nie przekroczyła limitu."""
    per = len(entries)
    while per > 1:
        if all(json_size(entries[i:i + per]) <= limit for i in range(0, len(entries), per)):
            return per
        per = per * 9 // 10
    return 1


def build(args) -> None:
    fonts = json.loads((ROOT / "tools/fonts/instinct2s.json").read_text("utf-8"))
    text = Layout(fonts[FONT]["widths"])
    menu = Layout(fonts[MENU_FONT]["widths"])

    start = dt.date.fromisoformat(args.start)
    end = start + dt.timedelta(days=args.days - 1)
    archive: dict[dt.date, Day] = {}
    d = start
    while d <= end:
        parsed = parse_day(pathlib.Path(args.cache), d)
        if parsed is None:
            raise SystemExit(f"brak czytań na {d} - uruchom tools/fetch_wiara.py z tym samym zakresem dat")
        archive[d] = parsed
        d += dt.timedelta(days=1)

    for day in archive.values():
        for m in day.masses:
            for r in m.readings:
                for t in [r.title, r.ref] + [p.text for p in r.paras]:
                    if any(c in t for c in TITLE + MARK + INDENTED):
                        raise SystemExit(f"znak znacznika w tekście: {t[:60]!r}")

    # Zestawy czytań (jeden na dzień), teksty i nazwy dni - teksty i nazwy zapisane raz.
    sets: list = []
    texts: list[list[str]] = []
    heads: list[int] = []                            # liczba wierszy nagłówka każdego tekstu
    text_ids: dict[str, int] = {}
    set_readings: list[list[list]] = []               # zestaw -> grupy -> numery tekstów
    titles: list[str] = []                           # tytuły czytań (w zestawach jako numery)
    names: list[list[str]] = []
    name_ids: dict[str, int] = {}
    days: dict[dt.date, int] = {}
    for d in sorted(archive):
        day = archive[d]
        groups, refs = [], []
        for mass in day.masses:
            items, ids = [], []
            for reading in mass.readings:
                lines, head = text.lines(reading)
                content = "\n".join(lines)
                if content not in text_ids:
                    text_ids[content] = len(texts)
                    texts.append(lines)
                    heads.append(head)
                ids.append(text_ids[content])
                # paczka, blok i liczba wierszy - uzupełnione po rozłożeniu tekstów
                title = fit(menu, reading.title, MENU_W, abbreviate=False)
                if title not in titles:
                    titles.append(title)
                # w menu sygnatura mieści się w jednym wierszu; pełna jest w nagłówku czytania
                ref = fit(menu, reading.ref, MENU_W, max_lines=1, abbreviate=False) if reading.ref else ""
                items.append([titles.index(title), ref, 999, 99, 9999, 9])
            groups.append([fit(menu, mass.label, MENU_W, abbreviate=False), items])
            refs.append(ids)
        sets.append([fit(menu, day.summary, MENU_W, max_lines=1, abbreviate=False), groups])
        set_readings.append(refs)
        name = day_name(d)
        if name not in name_ids:
            name_ids[name] = len(names)
            names.append([fit(menu, name, MENU_W), fit(text, name, GLANCE_W)])
        days[d] = (len(sets) - 1) * NAME_BASE + name_ids[name]
    if len(names) >= NAME_BASE:
        raise SystemExit("za dużo nazw dni na kodowanie zestaw * NAME_BASE + nazwa")

    # Teksty w blokach po BLOCK_LINES wierszy, bloki w paczkach.
    years = list(range(start.year, end.year + 1))
    sets_per = split_parts([encode_set(*st) for st in sets])   # z zapasem: liczby jeszcze tymczasowe
    menu_names = [n[0] for n in names]
    glance_names = [n[1] for n in names]
    names_per = split_parts(menu_names)
    glance_per = split_parts(glance_names, GLANCE_PART_BYTES)
    fixed = (len(years) + math.ceil(len(names) / names_per) + math.ceil(len(names) / glance_per)
             + math.ceil(len(sets) / sets_per))
    blocks = [["\n".join(lines[i:i + BLOCK_LINES]) for i in range(0, len(lines), BLOCK_LINES)] for lines in texts]
    total = sum(json_size(b) + 1 for bs in blocks for b in bs)
    budget = MAX_JSON_RESOURCES - fixed - 2
    chunk_bytes = max(args.chunk_kb * 1024, math.ceil(total / budget * 1.1))
    chunks: list[list[str]] = [[]]
    size = 0
    position: list[tuple[int, int]] = []
    for bs in blocks:
        first = None
        for b in bs:
            if size + json_size(b) + 1 > chunk_bytes and chunks[-1]:
                chunks.append([])
                size = 0
            if first is None:
                first = (len(chunks) - 1, len(chunks[-1]))
            chunks[-1].append(b)
            size += json_size(b) + 1
        position.append(first)
    if fixed + len(chunks) > MAX_JSON_RESOURCES:
        raise SystemExit(f"za dużo zasobów ({fixed + len(chunks)}); zwiększ --chunk-kb")
    for s, refs in zip(sets, set_readings):
        for group, ids in zip(s[1], refs):
            for item, tid in zip(group[1], ids):
                item[2:6] = [position[tid][0], position[tid][1], len(texts[tid]), heads[tid]]

    out = ROOT / "resources" / "data"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    xml = ["<!-- Wygenerowane przez tools/build_data.py - nie edytuj ręcznie. -->", "<resources>"]

    def resource(rid: str, value, glance: bool = False) -> None:
        write_json(out / f"{rid}.json", value)
        scope = ' scope="glance"' if glance else ""
        xml.append(f'    <jsonData id="{rid}" filename="{rid}.json"{scope}/>')

    for y in years:
        n = 366 if calendar.isleap(y) else 365
        resource(f"y{y}", [days.get(dt.date(y, 1, 1) + dt.timedelta(days=i), -1) for i in range(n)], True)
    for i in range(0, len(names), names_per):
        resource(f"n{i // names_per}", menu_names[i:i + names_per])
    for i in range(0, len(names), glance_per):
        resource(f"g{i // glance_per}", glance_names[i:i + glance_per], True)
    encoded = [encode_set(*st) for st in sets]
    for i in range(0, len(sets), sets_per):
        resource(f"s{i // sets_per}", encoded[i:i + sets_per])
    for i, chunk in enumerate(chunks):
        resource(f"c{i}", chunk)
    xml.append("</resources>")
    (out / "data.xml").write_text("\n".join(xml) + "\n", "utf-8")

    def ids(prefix: str, count: int) -> str:
        return ", ".join(f"Rez.JsonData.{prefix}{i}" for i in range(count))

    (ROOT / "source" / "Data.mc").write_text(f"""// Wygenerowane przez tools/build_data.py - nie edytuj ręcznie.
import Toybox.Lang;

//! Zakres dat, spisy dni i nazwy dni.
(:glance)
module Data {{
    const FIRST_DAY = {start:%Y%m%d};      // RRRRMMDD
    const LAST_DAY = {end:%Y%m%d};
    const FIRST_YEAR = {years[0]};
    const YEARS = [{", ".join(f"Rez.JsonData.y{y}" for y in years)}];
    const NAME_BASE = {NAME_BASE};               // wpis dnia: zestaw * NAME_BASE + nazwa
    const GLANCE_NAMES = [{ids("g", math.ceil(len(names) / glance_per))}];
    const GLANCE_NAMES_PER_PART = {glance_per};
}}

//! Zestawy czytań, paczki tekstu i układ tekstu (tylko w pełnym widoku).
module Pages {{
    const SETS = [{ids("s", math.ceil(len(sets) / sets_per))}];
    const SETS_PER_PART = {sets_per};
    const NAMES = [{ids("n", math.ceil(len(names) / names_per))}];
    const NAMES_PER_PART = {names_per};
    const TITLES = {json.dumps(titles, ensure_ascii=False)};
    const CHUNKS = [{ids("c", len(chunks))}];
    // Liczba bloków w paczce: kod znaku minus 256. Napis zajmuje na zegarku dużo mniej
    // pamięci niż tablica liczb (ok. 13 B na liczbę).
    const CHUNK_BLOCKS = {json.dumps(''.join(chr(256 + len(c)) for c in chunks), ensure_ascii=False)};
    const BLOCK_LINES = {BLOCK_LINES};
    const LINE_H = {LINE_H};
    const TEXT_LEFT = {TEXT_LEFT};
    const TEXT_RIGHT = {TEXT_RIGHT};
    const TOP0 = {TOP0};                  // najmniejsze y pierwszego wiersza tekstu przed przewinięciem
    const HEADER_Y0 = {HEADER_Y0};              // y pierwszego wiersza nagłówka przed przewinięciem
    const HEADER_LEFT = {[l for l, _ in HEADER_SLOTS]};
    const HEADER_RIGHT = {[r for _, r in HEADER_SLOTS]};
    const HEADER_GAP = {HEADER_GAP};
    const END_Y = {END_Y};                // y ostatniego wiersza po przewinięciu do końca
    const STEP = {STEP_LINES * LINE_H};                 // przesunięcie na jedno naciśnięcie
    const INDENT = {INDENT};
    const BAR = {BAR};
}}
""", "utf-8")

    data = sum(f.stat().st_size for f in out.glob("*.json"))
    print(f"{len(archive)} dni ({start} – {end}), {len(texts)} tekstów, {len(names)} nazw dni, "
          f"{sum(len(b) for b in blocks)} bloków w {len(chunks)} paczkach po ≤{chunk_bytes // 1024} KB, "
          f"razem {data // 1024} KB danych, {fixed + len(chunks)} zasobów")


def write_json(path: pathlib.Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), "utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default=dt.date.today().isoformat(), help="pierwszy dzień (RRRR-MM-DD)")
    ap.add_argument("--days", type=int, default=365, help="liczba dni")
    ap.add_argument("--cache", default=str(ROOT / "cache"))
    ap.add_argument("--chunk-kb", type=int, default=6, help="najmniejsza wielkość paczki tekstu w KB")
    build(ap.parse_args())


if __name__ == "__main__":
    main()
