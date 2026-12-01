"""Odczyt rozdziałów Biblii Tysiąclecia zapisanych w cache/.

Główne źródło to biblia.deon.pl. Rozdziały, których ta strona nie oddaje
(błąd jej bazy danych), pochodzą z twojabiblia.pl (ten sam przekład) i mają w
cache/ rozszerzenie .tb.html.

Blok to ("heading", tytuł sekcji) albo ("para", akapit). Wiersze utworu
poetyckiego (psalmy, pieśni) są w akapicie rozdzielone znakiem nowego wiersza.
Numer wersetu zostaje w tekście, np. "3 Błogosławieni ubodzy w duchu…".
"""
import html
import re

HEADING = re.compile(r'<div class="?(tytul\d|miedzytytul\d)"?>(.*?)</div>', re.S)


def clean(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", "", fragment)
    text = html.unescape(text).replace(" ", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s+([;,.:!?»”)])", r"\1", text)      # spacja po usuniętym przypisie


def parse_chapter(page: str) -> list[tuple[str, str]]:
    """Rozdział ze strony biblia.deon.pl. Przypisy (<sup>) i duży numer rozdziału pomijamy."""
    start = page.find('<div class="tresc">')
    if start < 0:
        raise ValueError("strona bez tekstu rozdziału")
    end = page.find('<div class="bottom-navi">', start)
    body = page[start + len('<div class="tresc">'):end]
    body = body[:body.rfind("</div>")]            # za tekstem bywają linki, np. „PROLOG”
    body = re.sub(r"<sup>.*?</sup>", "", body, flags=re.S)
    body = re.sub(r'<div class="initial-letter">.*?</div>', "", body, flags=re.S)

    blocks: list[tuple[str, str]] = []
    pos = 0
    for m in HEADING.finditer(body):
        paragraphs(body[pos:m.start()], blocks)
        title = clean(m.group(2))
        if title:
            blocks.append(("heading", title))
        pos = m.end()
    paragraphs(body[pos:], blocks)
    return blocks


def paragraphs(fragment: str, blocks: list[tuple[str, str]]) -> None:
    """Wiersze kończą się znacznikiem <br>. Nowy akapit zaczyna wiersz z wcięciem
    w źródle strony; wiersz bez wcięcia to kolejny wiersz tego samego akapitu
    (tak zapisane są psalmy i inne utwory poetyckie)."""
    lines: list[str] = []

    def flush():
        if lines:
            blocks.append(("para", "\n".join(lines)))
            lines.clear()

    for part in re.split(r"<br\s*/?>", fragment):
        text = clean(part)
        if not text:
            flush()                               # pusty wiersz albo kilka <br> pod rząd
            continue
        if re.match(r"\r?\n[ \t]+\S", part):
            flush()
        lines.append(text)
    flush()


def parse_twojabiblia(page: str) -> list[tuple[str, str]]:
    """Rozdział ze strony twojabiblia.pl: każdy akapit i każdy wiersz psalmu to
    osobny <p data-chapter> z klasą opisującą jego rolę."""
    blocks: list[tuple[str, str]] = []
    lines: list[str] = []

    def flush():
        if lines:
            blocks.append(("para", "\n".join(lines)))
            lines.clear()

    for cls, inner in re.findall(r'<p data-chapter="\d+" class="([^"]*)">(.*?)</p>', page, re.S):
        inner = re.sub(r'<span class="footnote-trigger">.*?</span></span>', "", inner, flags=re.S)
        text = clean(inner)
        if not text or cls == "initial":         # sam numer rozdziału
            continue
        if cls == "initial_psalm":                # "PSALM 101 (100)" jak na biblia.deon.pl
            flush()
            blocks.append(("heading", re.sub(r"\s*\(\s*(\d+)\s*\)", r"(\1)", text)))
        elif "srodtytul" in cls or ("podtytul" in cls.lower() and not cls.endswith("2")):
            flush()
            blocks.append(("heading", text))
        elif "psalm" in cls.lower() or cls.endswith("podtytul2"):
            lines.append(text)                    # wiersz utworu poetyckiego
        else:
            flush()
            blocks.append(("para", text))
    flush()
    return blocks
