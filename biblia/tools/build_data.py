#!/usr/bin/env python3
"""Buduje dane aplikacji Nowy Testament albo jednej z czterech części Starego
Testamentu (pt, hi, md, pr) z pobranych rozdziałów (cache/).

Tekst jest łamany na wiersze już tutaj: szerokości liter czcionki FONT_TINY
zmierzono w symulatorze (tools/fonts/instinct2s.json). Na początku rozdziału
stoi nagłówek (skrót księgi z numerem rozdziału na czarnym pasku i pełna nazwa
księgi), złamany na krótsze wiersze, które mieszczą się obok okienka w prawym
górnym rogu. Tekst pod nim ma pełną szerokość ekranu: przy przewijaniu każdy
wiersz przechodzi przez środek ekranu, gdzie widać go w całości.

Wiersze są w blokach po BLOCK_LINES, bloki w paczkach po kilka KB. Kompilator
przyjmuje najwyżej 254 zasoby JSON i osobno 254 napisy, więc gdyby paczek było
więcej, reszta trafiłaby do zasobów napisowych: jeden napis na paczkę, bloki
rozdzielone znakiem BLOCK_SEP. Każdy zasób zajmuje jednak stałą porcję pamięci
zegarka (ok. 50 B), dlatego Stary Testament jest podzielony na cztery aplikacje.

Wynik (dla wariantu nt, pt, hi, md albo pr):
  variants/<t>/resources/data/b<K>.json  rozdziały księgi K: "paczka;blok;wiersze;wiersze nagłówka;pierwszy tytuł"
  variants/<t>/resources/data/c<K>.json  paczki bloków (tablica napisów)
  variants/<t>/resources/data/data.xml   deklaracje zasobów, w tym paczki-napisy
  variants/<t>/source/Data.mc            stałe: księgi, identyfikatory zasobów, układ tekstu

    python3 tools/build_data.py --testament nt
    python3 tools/build_data.py --testament pt     # także hi, md, pr
"""
import argparse
import json
import math
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deon import parse_chapter, parse_twojabiblia  # noqa: E402
from ksiegi import GROUPS, SHORT, TESTAMENTS, cache_name  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

FONT = "tiny"                  # Graphics.FONT_TINY: Roboto 15 px, wyraźna na ekranie MIP
LINE_H = 17                    # odstęp wierszy
INK_TOP = 5                    # pierwszy wiersz pikseli z tuszem względem y rysowania
TEXT_LEFT, TEXT_RIGHT = 2, 153  # wiersz tekstu na całą szerokość głównego ekranu
# Pas, w którym wiersz widać w całości: poniżej okienka, powyżej ściętych rogów.
BAND_TOP, BAND_BOTTOM = 63, 130
TOP0 = BAND_TOP - INK_TOP      # najmniejsze y pierwszego wiersza tekstu przed przewinięciem
END_Y = BAND_BOTTOM - LINE_H - 4  # na końcu ostatni wiersz stoi u dołu pasa
STEP_LINES = 3                 # przesunięcie na jedno naciśnięcie; 3 wiersze mieszczą się w pasie
# Nagłówek: wiersze rysowane na y = HEADER_Y0 + k * LINE_H mają zakresy x odczytane
# z kształtu ekranu (instinct2s.png z katalogu urządzeń Connect IQ); dalsze mają pełną szerokość.
HEADER_Y0 = 2
HEADER_SLOTS = [(16, 97), (2, 97), (2, 100), (2, 114)]
HEADER_GAP = 4                 # odstęp między nagłówkiem a tekstem
BAR = 5                        # miejsce na pionową kreskę przy tytule sekcji
BLOCK_LINES = 16               # tyle wierszy zegarek wczytuje naraz (ekran mieści ok. 8)

# Znaczniki na początku wiersza (zegarek je odcina i rysuje odpowiedni styl):
# "^" tytuł rozdziału na czarnym pasku, "@" tytuł sekcji z kreską z lewej,
# "~" wcięcie (dalszy ciąg złamanego wiersza utworu poetyckiego).
TITLE, MARK, INDENTED = "^", "@", "~"
INDENT = 8                     # wcięcie dalszego ciągu wiersza psalmu

MAX_JSON_RESOURCES = 254       # limit kompilatora na członków modułu Rez.JsonData
MAX_STRING_RESOURCES = 253     # tak samo Rez.Strings; jeden napis to nazwa aplikacji
BLOCK_SEP = "¦"                # rozdziela bloki w paczce zapisanej jako napis

# Wariant: tytuł menu i napisy podglądu. Grupy ksiąg są w tools/ksiegi.py.
VARIANTS = {
    "nt": {
        "title": "Nowy Testament",
        "glance": ["NOWY", "TESTAMENT"],
        "summary": "27 ksiąg",
    },
    "pt": {
        "title": "Pięcioksiąg",
        "glance": ["PIĘCIOKSIĄG", "MOJŻESZA"],
        "summary": "5 ksiąg",
    },
    "hi": {
        "title": "Księgi historyczne",
        "glance": ["KSIĘGI", "HISTORYCZNE"],
        "summary": "16 ksiąg",
    },
    "md": {
        "title": "Księgi mądrościowe",
        "glance": ["KSIĘGI", "MĄDROŚCI"],      # „MĄDROŚCIOWE” schowałoby się pod okienkiem
        "summary": "7 ksiąg",
    },
    "pr": {
        "title": "Księgi prorockie",
        "glance": ["KSIĘGI", "PROROCKIE"],
        "summary": "18 ksiąg",
    },
}
RANGE = 10                     # księgi z więcej niż 30 rozdziałami mają w menu przedziały po 10
RANGE_FROM = 30
MENU_FONT = "small"            # czcionka etykiet w systemowym menu (Menu2)
MENU_W = 136                   # szerokość etykiety w menu, zanim utnie ją prawa krawędź
LABEL_FONT, LABEL_W = "large", 138   # zaznaczona pozycja menu: większa nazwa przełamie się na mniejszą czcionkę
MISSING = ("Tego rozdziału nie udało się pobrać z biblia.deon.pl (błąd serwera). "
           "Uruchom ponownie tools/fetch_deon.py i zbuduj aplikację jeszcze raz.")


class Layout:
    def __init__(self, widths: dict[str, int]):
        self.widths = widths

    def width(self, text: str) -> int:
        try:
            return sum(self.widths[c] for c in text)
        except KeyError as exc:
            raise SystemExit(f"brak szerokości znaku {exc.args[0]!r} (U+{ord(exc.args[0]):04X}) w czcionce")

    def wrap(self, text: str, avail) -> list[str]:
        """Łamie tekst; avail(i) to szerokość dostępna dla i-tego wiersza.

        Numer wersetu (samo liczba) nie zostaje na końcu wiersza: łączymy go z
        następnym słowem.
        """
        words: list[str] = []
        for word in text.split(" "):
            if not word:
                continue
            if words and words[-1].isdigit():
                words[-1] += " " + word
            else:
                words.append(word)
        lines: list[str] = []
        cur = ""
        for word in words:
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
                lines.append(word[:cut].rstrip())
                word = word[cut:].lstrip()
            cur = word
        if cur or not lines:
            lines.append(cur)
        return lines

    def chapter(self, abbr: str, name: str, number: int, blocks: list[tuple[str, str]]) -> tuple[list[str], int]:
        """Wiersze rozdziału i liczba wierszy nagłówka na początku."""
        header: list[str] = []

        def slot(k: int) -> tuple[int, int]:
            return HEADER_SLOTS[k] if k < len(HEADER_SLOTS) else (TEXT_LEFT, TEXT_RIGHT)

        def emit_header(prefix: str, text: str):
            start = len(header)
            for line in self.wrap(text, lambda i: slot(start + i)[1] - slot(start + i)[0] + 1):
                header.append(prefix + line)

        emit_header(TITLE, f"{abbr} {number}")
        emit_header("", name)

        out: list[str] = []
        full = TEXT_RIGHT - TEXT_LEFT + 1
        for kind, text in blocks:
            if out:
                out.append("")             # akapity i tytuły sekcji rozdziela pusty wiersz
            if kind == "heading":
                out.extend(MARK + line for line in self.wrap(text, lambda i: full - BAR))
            elif "\n" not in text:
                out.extend(self.wrap(text, lambda i: full))
            else:
                # utwór poetycki: każdy wiersz osobno, dalszy ciąg złamanego wiersza z wcięciem
                for verse in text.split("\n"):
                    wrapped = self.wrap(verse, lambda i: full - (INDENT if i else 0))
                    out.append(wrapped[0])
                    out.extend(INDENTED + line for line in wrapped[1:])
        return header + out, len(header)


def fit_line(layout: Layout, text: str, width: int) -> str:
    """Jeden wiersz etykiety menu, w razie potrzeby z wielokropkiem."""
    if layout.width(text) <= width:
        return text
    while text and layout.width(text + "…") > width:
        text = text[:-1].rstrip()
    return text + "…"


def fit_lines(layout: Layout, text: str, width: int, max_lines: int = 2) -> str:
    lines = layout.wrap(text, lambda i: width)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [fit_line(layout, " ".join(lines[max_lines - 1:]), width)]
    return "\n".join(lines)


def json_size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


FORMS = {
    "rozdział": ("rozdział", "rozdziały", "rozdziałów"),
    "księga": ("księga", "księgi", "ksiąg"),
    "list": ("list", "listy", "listów"),
}


def plural(n: int, noun: str) -> str:
    one, few, many = FORMS[noun]
    if n == 1:
        return f"1 {one}"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} {few}"
    return f"{n} {many}"


def chapters_label(n: int) -> str:
    return plural(n, "rozdział")


def build(args) -> None:
    fonts = json.loads((ROOT / "tools/fonts/instinct2s.json").read_text("utf-8"))
    text = Layout(fonts[FONT]["widths"])
    menu = Layout(fonts[MENU_FONT]["widths"])
    cache = pathlib.Path(args.cache)
    books = TESTAMENTS[args.testament]
    variant = VARIANTS[args.testament]
    target = ROOT / "variants" / args.testament

    chapters = []                      # (księga, rozdział, wiersze, nagłówek, pierwszy tytuł sekcji)
    for b, (abbr, name, count) in enumerate(books):
        for n in range(1, count + 1):
            path = cache / cache_name(abbr, n)
            backup = cache / cache_name(abbr, n, "tb")
            if path.exists():
                blocks = parse_chapter(path.read_text("utf-8"))
            elif backup.exists():
                blocks = parse_twojabiblia(backup.read_text("utf-8"))
            else:
                print(f"uwaga: brak {abbr} {n} - zamiast tekstu będzie informacja o błędzie pobierania",
                      file=sys.stderr)
                blocks = [("para", MISSING)]
            for _, t in blocks:
                if any(line.startswith((TITLE, MARK, INDENTED)) for line in t.split("\n")) or BLOCK_SEP in t:
                    raise SystemExit(f"znak znacznika w tekście: {t[:60]!r}")
            lines, head = text.chapter(abbr, name, n, blocks)
            first = next((t for k, t in blocks if k == "heading"), "")
            chapters.append((b, n, lines, head, first))

    # Bloki po BLOCK_LINES wierszy, pakowane w paczki tak, żeby zmieścić się w limitach zasobów.
    blocks = [["\n".join(lines[i:i + BLOCK_LINES]) for i in range(0, len(lines), BLOCK_LINES)]
              for _, _, lines, _, _ in chapters]
    total = sum(json_size(x) + 1 for bs in blocks for x in bs)
    json_budget = MAX_JSON_RESOURCES - len(books) - 2
    capacity = json_budget + MAX_STRING_RESOURCES
    chunk_bytes = max(args.chunk_kb * 1024, math.ceil(total / json_budget * 1.1))
    if chunk_bytes > args.chunk_kb * 1024 * 1.5:
        # JSON nie wystarczy na małe paczki: dokładamy zasoby napisowe
        chunk_bytes = max(args.chunk_kb * 1024, math.ceil(total / capacity * 1.1))
    chunks: list[list[str]] = [[]]
    size = 0
    position = []
    for bs in blocks:
        first = None
        for x in bs:
            if size + json_size(x) + 1 > chunk_bytes and chunks[-1]:
                chunks.append([])
                size = 0
            if first is None:
                first = (len(chunks) - 1, len(chunks[-1]))
            chunks[-1].append(x)
            size += json_size(x) + 1
        position.append(first)
    if len(chunks) > capacity:
        raise SystemExit(f"za dużo paczek ({len(chunks)}); zwiększ --chunk-kb")
    as_json = min(len(chunks), json_budget)

    out = target / "resources" / "data"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.json"):
        old.unlink()
    xml = ["<!-- Wygenerowane przez tools/build_data.py - nie edytuj ręcznie. -->", "<resources>"]

    def resource(rid: str, value) -> None:
        (out / f"{rid}.json").write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), "utf-8")
        xml.append(f'    <jsonData id="{rid}" filename="{rid}.json"/>')

    # Spis rozdziałów każdej księgi: płaska tablica napisów, bo zagnieżdżone tablice
    # zajmują na zegarku kilka razy więcej pamięci niż plik.
    for b in range(len(books)):
        rows = []
        for (book, _n, lines, head, first), pos in zip(chapters, position):
            if book == b:
                heading = fit_line(menu, first, MENU_W) if first else ""
                rows.append(f"{pos[0]};{pos[1]};{len(lines)};{head};{heading}")
        resource(f"b{b}", rows)
    for i, chunk in enumerate(chunks[:as_json]):
        resource(f"c{i}", chunk)
    if len(chunks) > as_json:
        # Paczki-napisy. Kompilator dopisuje ukośnik przed prostym cudzysłowem
        # w zasobie napisowym, więc zamieniamy go na drukarski.
        xml.append("    <strings>")
        for i, chunk in enumerate(chunks[as_json:]):
            body = BLOCK_SEP.join(chunk).replace('"', "”")
            body = body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            xml.append(f'    <string id="t{i}">{body}</string>')
        xml.append("    </strings>")
    xml.append("</resources>")
    (out / "data.xml").write_text("\n".join(xml) + "\n", "utf-8")

    chunk_ids = [f"Rez.JsonData.c{i}" for i in range(as_json)] + \
                [f"Rez.Strings.t{i}" for i in range(len(chunks) - as_json)]
    abbrs = [abbr for abbr, _, _ in books]
    large = Layout(fonts[LABEL_FONT]["widths"])

    def label(text: str) -> str:
        if large.width(text) > LABEL_W:
            raise SystemExit(f"nazwa w menu za długa ({large.width(text)} px): {text!r} - skróć ją w tools/ksiegi.py")
        return text

    names, counts = [], []
    for abbr, _, count in books:
        short = SHORT[abbr]
        names.append(label(short if isinstance(short, str) else short[0]))
        counts.append(chapters_label(count) if isinstance(short, str) else short[1])
    # grupa: [nazwa, podpis, pierwsza księga, ostatnia]; grupa z jedną księgą to ta księga
    groups = []
    for name, first, last, noun in GROUPS[args.testament]:
        if first == last:
            groups.append([names[first], counts[first], first, last])
        else:
            groups.append([label(name), plural(last - first + 1, noun), first, last])
    (target / "source").mkdir(parents=True, exist_ok=True)
    (target / "source" / "Data.mc").write_text(f"""// Wygenerowane przez tools/build_data.py - nie edytuj ręcznie.
import Toybox.Lang;

//! Skróty ksiąg i napisy podglądu (także dla podglądu na liście widżetów).
(:glance)
module Books {{
    const ABBR = {json.dumps(abbrs, ensure_ascii=False)};
    const CHAPTERS = {[count for _, _, count in books]};
    const GLANCE = {json.dumps(variant["glance"], ensure_ascii=False)};
    const SUMMARY = {json.dumps(variant["summary"], ensure_ascii=False)};
}}

//! Nazwy ksiąg, spisy rozdziałów, paczki tekstu i układ tekstu (tylko w pełnym widoku).
module Pages {{
    const TITLE = {json.dumps(variant["title"], ensure_ascii=False)};
    const NAMES = {json.dumps(names, ensure_ascii=False)};
    const COUNTS = {json.dumps(counts, ensure_ascii=False)};
    const GROUPS = {json.dumps(groups, ensure_ascii=False)};   // [nazwa, podpis, pierwsza księga, ostatnia]
    const RANGE = {RANGE};                // przedziały rozdziałów w menu ksiąg dłuższych niż RANGE_FROM
    const RANGE_FROM = {RANGE_FROM};
    const BOOKS = [{", ".join(f"Rez.JsonData.b{i}" for i in range(len(books)))}];
    const CHUNKS = [{", ".join(chunk_ids)}];
    // Liczba bloków w paczce: kod znaku minus 256. Napis zajmuje na zegarku dużo mniej
    // pamięci niż tablica liczb (ok. 13 B na liczbę).
    const CHUNK_BLOCKS = {json.dumps(''.join(chr(256 + len(c)) for c in chunks), ensure_ascii=False)};
    const BLOCK_SEP = {json.dumps(BLOCK_SEP, ensure_ascii=False)};             // bloki w paczce-napisie
    const BLOCK_LINES = {BLOCK_LINES};
    const LINE_H = {LINE_H};
    const TEXT_LEFT = {TEXT_LEFT};
    const TOP0 = {TOP0};                  // najmniejsze y pierwszego wiersza tekstu przed przewinięciem
    const HEADER_Y0 = {HEADER_Y0};              // y pierwszego wiersza nagłówka przed przewinięciem
    const HEADER_LEFT = {[left for left, _ in HEADER_SLOTS]};
    const HEADER_GAP = {HEADER_GAP};
    const END_Y = {END_Y};                // y ostatniego wiersza po przewinięciu do końca
    const STEP = {STEP_LINES * LINE_H};                 // przesunięcie na jedno naciśnięcie
    const BAR = {BAR};
    const INDENT = {INDENT};
}}
""", "utf-8")

    data = sum(f.stat().st_size for f in out.glob("*.json")) + (out / "data.xml").stat().st_size
    lines_total = sum(len(c[2]) for c in chapters)
    print(f"{variant['title']}: {len(chapters)} rozdziałów, {lines_total} wierszy, "
          f"{sum(len(b) for b in blocks)} bloków w {len(chunks)} paczkach po ≤{chunk_bytes // 1024} KB "
          f"({as_json} JSON, {len(chunks) - as_json} napisów), razem {data // 1024} KB danych")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--testament", choices=sorted(VARIANTS), required=True,
                    help="nt: Nowy Testament; pt, hi, md, pr: części Starego Testamentu")
    ap.add_argument("--cache", default=str(ROOT / "cache"))
    ap.add_argument("--chunk-kb", type=int, default=6, help="najmniejsza wielkość paczki tekstu w KB")
    build(ap.parse_args())


if __name__ == "__main__":
    main()
