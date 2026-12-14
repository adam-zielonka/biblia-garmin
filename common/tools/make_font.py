#!/usr/bin/env python3
"""Buduje czcionkę tekstu czytników: poprawioną kopię systemowej FONT_TINY.

Systemowa czcionka FONT_TINY zegarka Instinct 2S (Roboto 15 px) ma źle
narysowane niektóre znaki. Małe „a” jest o piksel wyższe od pozostałych
liter. Litery z kreską lub ogonkiem (ą, ę, ć, ń, ó, ś, ź, ż, a także à, é,
ö…) mają zbędny piksel nad literą i przesunięty, pogrubiony kształt. Wielkie
Ć, Ń, Ó, Ś, Ź, Ż są krzywe, a «, „, · i • zlewają się w plamę.

Piksele wszystkich znaków zgrano z symulatora Connect IQ do
fonts/instinct2s-tiny.json. Tamtejsze litery są dokładnie takie jak na
zegarku. Ten skrypt poprawia wadliwe znaki i zapisuje czcionkę w formacie
BMFont, który przyjmuje kompilator Connect IQ:

  ../resources/fonts/tekst.fnt, ../resources/fonts/tekst.png

Poprawione litery składamy z dobrych liter tej samej czcionki (a, e, c, n…)
i dorysowanej kreski, kropki albo ogonka. « jest lustrzanym odbiciem », „ to
dwa przecinki. Szerokość każdego znaku zostaje taka jak w FONT_TINY, więc
tekst łamany przy budowaniu według tools/fonts/instinct2s.json mieści się
w wierszach tak samo. Kompilator zapisuje czcionkę w 1 bicie na piksel.

    python3 common/tools/make_font.py
"""
import json
import pathlib
import struct
import zlib

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "fonts/instinct2s-tiny.json"   # znak -> {"w": szerokość, "rows": {y: piksele od x = -1}}
OUT = HERE.parent / "resources/fonts"
NAME = "tekst"
LINE_HEIGHT, BASE = 19, 16                     # wysokość FONT_TINY; linia bazowa to wiersz 16
# Connect IQ rysuje znak czcionki z pliku o piksel niżej, niż wskazuje yoffset
# (zmierzone w symulatorze), więc zapisujemy yoffset o 1 mniejszy.
Y_SHIFT = -1

# Wiersze liter względem punktu rysowania: małe litery y = 9..16, wielkie 6..16,
# ogonki i dolne wydłużenia 17..19. Kreski i kropki nad małymi literami stoją
# w wierszach 6..7, nad wielkimi w 3..4 (zawsze z jednym pustym wierszem przerwy).
ACUTE = {(3, 6), (4, 6), (2, 7), (3, 7)}                    # nad literą szerokości 6 (x = 0..5)
GRAVE = {(1, 6), (2, 6), (2, 7), (3, 7)}
CIRCUMFLEX = {(2, 6), (3, 6), (1, 7), (4, 7)}
DIAERESIS = {(0, 6), (1, 6), (0, 7), (1, 7), (4, 6), (5, 6), (4, 7), (5, 7)}
DOT = {(2, 6), (3, 6), (2, 7), (3, 7)}
OGONEK_A = {(3, 17), (4, 17), (3, 18), (4, 18), (3, 19), (4, 19), (5, 19)}
OGONEK_E = {(2, 17), (3, 17), (2, 18), (3, 18), (3, 19), (4, 19)}
CEDILLA = {(2, 17), (3, 17), (2, 18), (3, 18), (2, 19), (3, 19)}
ACUTE_CAP = {(4, 3), (5, 3), (3, 4), (4, 4)}                # nad wielką literą szerokości 7 (x = 0..6)
DOT_CAP = {(2, 3), (3, 3), (2, 4), (3, 4)}


def load() -> dict[str, dict]:
    glyphs = {}
    for ch, g in json.loads(SOURCE.read_text("utf-8")).items():
        pix = {(x - 1, int(y)) for y, row in g["rows"].items() for x, p in enumerate(row) if p == "#"}
        glyphs[ch] = {"w": g["w"], "pix": pix}
    return glyphs


def shift(pix: set, dx: int = 0, dy: int = 0) -> set:
    return {(x + dx, y + dy) for x, y in pix}


def fix(g: dict[str, dict]) -> None:
    """Poprawia wadliwe znaki w miejscu."""
    def compose(ch: str, base: str, mark: set) -> None:
        # Litera z kreską bywa o piksel szersza od litery bez niej (ń 8 px, n 7 px):
        # wtedy litera i kreska przesuwają się o piksel w prawo, jak w czcionce.
        dx = g[ch]["w"] - g[base]["w"]
        assert dx in (0, 1), ch
        g[ch]["pix"] = shift(g[base]["pix"] | mark, dx)

    # „a” ma 9 wierszy (8..16), pozostałe małe litery 8 (9..16): bez wiersza 10
    # („##..##” pod daszkiem) ma wysokość i kształt jak e, o, c.
    a = g["a"]["pix"]
    g["a"]["pix"] = {(x, y) for x, y in a if y >= 11} | {(x, y + 1) for x, y in a if y in (8, 9)}

    compose("ą", "a", OGONEK_A)
    compose("à", "a", GRAVE)
    compose("á", "a", ACUTE)
    compose("ä", "a", DIAERESIS)
    compose("ę", "e", OGONEK_E)
    compose("è", "e", GRAVE)
    compose("é", "e", ACUTE)
    compose("ë", "e", DIAERESIS)
    compose("ć", "c", ACUTE)
    compose("ç", "c", CEDILLA)
    compose("ń", "n", ACUTE)
    compose("ó", "o", ACUTE)
    compose("ô", "o", CIRCUMFLEX)
    compose("ö", "o", DIAERESIS)
    compose("ś", "s", ACUTE)
    compose("ź", "z", ACUTE)
    compose("ż", "z", DOT)
    compose("ú", "u", ACUTE)
    compose("ü", "u", DIAERESIS)

    compose("Ć", "C", ACUTE_CAP)
    compose("É", "E", shift(ACUTE_CAP, -1))         # E ma 6 px szerokości
    compose("Ń", "N", ACUTE_CAP)
    compose("Ś", "S", ACUTE_CAP)
    compose("Ź", "Z", ACUTE_CAP)
    compose("Ż", "Z", DOT_CAP)
    # Ó jest o piksel węższe od O: O bez środkowej kolumny (x = 4), z kreską.
    o = g["O"]["pix"]
    g["Ó"]["pix"] = {(x if x < 4 else x - 1, y) for x, y in o if x != 4} | ACUTE_CAP

    # « jako lustrzane odbicie » (» zajmuje x = 1..6) w x = 0..5: odstęp zostaje
    # z prawej, bo po « stoi litera, a przed nim spacja.
    g["«"]["pix"] = {(6 - x, y) for x, y in g["»"]["pix"]}
    # „ to dwa przecinki (przecinek: x = 1..2, y = 15..19) w szerokości 6 px.
    comma = shift(g[","]["pix"], -1)
    g["„"]["pix"] = comma | shift(comma, 3)
    g["·"]["pix"] = {(1, 11), (2, 11), (1, 12), (2, 12)}
    g["•"]["pix"] = {(2, 10), (3, 10), (1, 11), (2, 11), (3, 11), (4, 11),
                     (1, 12), (2, 12), (3, 12), (4, 12), (2, 13), (3, 13)}


def png(width: int, height: int, rows: list[bytes]) -> bytes:
    """Obraz RGBA bez zewnętrznych bibliotek."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\0" + r for r in rows)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def write(g: dict[str, dict]) -> None:
    """Atlas znaków (białe piksele na przezroczystym tle) i opis .fnt."""
    sheet_w, x, y, row_h = 256, 0, 0, 0
    places = {}
    for ch in sorted(g, key=ord):
        pix = g[ch]["pix"]
        if not pix:
            places[ch] = (0, 0, 0, 0, 0, 0)
            continue
        x0, x1 = min(p[0] for p in pix), max(p[0] for p in pix)
        y0, y1 = min(p[1] for p in pix), max(p[1] for p in pix)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if x + w > sheet_w:
            x, y, row_h = 0, y + row_h + 1, 0
        places[ch] = (x, y, w, h, x0, y0)
        x, row_h = x + w + 1, max(row_h, h)
    sheet_h = y + row_h
    image = [bytearray(sheet_w * 4) for _ in range(sheet_h)]
    for ch, (px, py, w, h, x0, y0) in places.items():
        for gx, gy in g[ch]["pix"]:
            image[py + gy - y0][(px + gx - x0) * 4:(px + gx - x0) * 4 + 4] = b"\xff\xff\xff\xff"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{NAME}.png").write_bytes(png(sheet_w, sheet_h, [bytes(r) for r in image]))
    lines = [
        f'info face="{NAME}" size=15 bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 '
        'padding=0,0,0,0 spacing=1,1 outline=0',
        f"common lineHeight={LINE_HEIGHT} base={BASE} scaleW={sheet_w} scaleH={sheet_h} pages=1 packed=0 "
        "alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4",
        f'page id=0 file="{NAME}.png"',
        f"chars count={len(places)}",
    ]
    for ch, (px, py, w, h, x0, y0) in sorted(places.items(), key=lambda kv: ord(kv[0])):
        lines.append(f"char id={ord(ch)} x={px} y={py} width={w} height={h} xoffset={x0} yoffset={y0 + Y_SHIFT} "
                     f"xadvance={g[ch]['w']} page=0 chnl=15")
    (OUT / f"{NAME}.fnt").write_text("\n".join(lines) + "\n", "utf-8")
    print(f"{len(places)} znaków, atlas {sheet_w}×{sheet_h} px -> {OUT}")


def main() -> None:
    glyphs = load()
    fix(glyphs)
    write(glyphs)


if __name__ == "__main__":
    main()
