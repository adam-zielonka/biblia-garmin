"""Odczyt czytań mszalnych z zapisanych stron liturgia.wiara.pl (cache/)."""
import dataclasses
import datetime as dt
import html
import pathlib
import re

SKIP = re.compile(r"wideo|odsłuch|starego lekcjonarza", re.I)
MASS_LABEL = re.compile(r"lekcjonarza z \d{4} roku\s*[-–]\s*(.+)", re.I)
P_TAG = re.compile(r"<p(?:\s+class=\"([^\"]*)\")?[^>]*>(.*?)</p>", re.S)
PAR_ANCHOR = re.compile(r'<a name="Par(\d+)">', re.I)
VERSE_TITLES = re.compile(r"PSALM|ŚPIEW|SEKWENCJA|AKLAMACJA", re.I)


@dataclasses.dataclass
class Para:
    text: str            # wiersze rozdzielone "\n"
    style: str = ""      # "" zwykły, "em" motto czytania, "r" refren / aklamacja


@dataclasses.dataclass
class Reading:
    title: str           # np. "Pierwsze czytanie"
    ref: str = ""        # np. "Iz 11, 1-10"
    verse: bool = False  # psalm albo śpiew: zachowujemy podział na wersy i strofy
    paras: list[Para] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class Mass:
    label: str           # "" albo np. "Msza w nocy"
    readings: list[Reading] = dataclasses.field(default_factory=list)


@dataclasses.dataclass
class Day:
    date: dt.date
    summary: str         # np. "Iz 11,1-10 · Ps 72 · Łk 10,21-24"
    masses: list[Mass]


def clean(fragment: str) -> str:
    """Tekst z fragmentu HTML: <br> to nowy wiersz, reszta znaczników znika."""
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    text = html.unescape(fragment).replace(" ", " ").replace("​", "")
    lines = [re.sub(r"[ \t\r]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def title_case(raw: str) -> str:
    """"ŚPIEW PRZED EWANGELIĄ" -> "Śpiew przed Ewangelią"."""
    t = raw.strip().lstrip(".,:;-– ").lower()
    t = t[:1].upper() + t[1:]
    t = re.sub(r"\bewangeli", "Ewangeli", t)
    t = re.sub(r"\bsłowa\b", "Słowa", t)
    t = re.sub(r"\blatach ([abc]) i ([abc])\b", lambda m: f"latach {m.group(1).upper()} i {m.group(2).upper()}", t)
    return re.sub(r"\broku ([abc])\b", lambda m: "roku " + m.group(1).upper(), t)


def style_of(segment: str, text: str) -> str:
    """Styl akapitu: "r" refren lub aklamacja, "em" motto czytania, "" zwykły."""
    bare = re.sub(r"\s+", " ", segment).strip()
    if re.match(r"(Refren|Aklamacja)\b", text):
        return "r"
    if re.fullmatch(r"(<(em|i)>\s*)?<(strong|b)>.*</(strong|b)>(\s*</(em|i)>)?", bare, re.S):
        return "r"
    if re.fullmatch(r"<(em|i)>.*</(em|i)>", bare, re.S):
        return "em"
    return ""


def page_body(page: str) -> str:
    start = page.find('<div class="txt__rich-area">', page.find('<div class="info txt">'))
    if start < 0:
        return ""
    end = page.find('<div class="pgr">', start)
    if end < 0:
        end = page.find("</div>\n\n\t\t", start)
    return page[start:end if end > 0 else None]


def summary_of(page: str) -> str:
    m = re.search(r'<div class="info txt">\s*<p class="block-title">(.*?)</p>', page, re.S)
    if not m:
        return ""
    parts = [p.strip() for p in html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split(" ") if p.strip()]
    return " · ".join(parts)


ELEMENT = re.compile(r"<(p|h\d)((?:\s[^>]*)?)>(.*?)</\1>", re.S)
CLASS = re.compile(r'class="([^"]*)"')
SEGMENT_SPLIT = re.compile(r"<br\s*/?>\s*<br\s*/?>", re.I)
# Starsze formaty: "<p><strong>PIERWSZE CZYTANIE</strong><br/>Dz 4, 32-37</p>" bez klas,
# czasem kilka czytań w jednym <p> rozdzielonych podwójnym <br>.
INLINE_TITLE = re.compile(r"\s*<(?:strong|b)>([^<]+)</(?:strong|b)>\s*(?:<br\s*/?>(.*))?$", re.S)
READING_WORD = re.compile(r"\b(CZYTANIE|PSALM|ŚPIEW|EWANGELIA|SEKWENCJA|AKLAMACJA)\b", re.I)
UPPER_TITLE = re.compile(r"^[\dA-ZĄĆĘŁŃÓŚŹŻ ()]+$")
REFERENCE = re.compile(r"(Por\.\s*)?(\d\s?)?[A-ZŁŚŻ][a-ząćęłńóśźż]{0,3}\s?\d[\d\s,.;:\-–abcdi()R]*")
OLD_MASS_LABEL = re.compile(r"Czytania Mszy\s+(.+)", re.I)
GENERIC_SECTION = re.compile(r"^(Liturgia Słowa (wg|według) lekcjonarza|Teksty czytań|Czytania mszalne$"
                             r"|Liturgia Słowa w wersji|Liturgia męki)", re.I)
RENAMED_SECTIONS = {
    "czytania mszalne z dnia": "Msza w dzień",
    "czytania mszalne wigilii": "Msza Wigilii",
    "liturgia słowa": "Msza",
}


def group_label(section: str) -> str:
    """Nazwa grupy czytań z nagłówka sekcji: "Msza w nocy", "Procesja z palmami" albo ""."""
    section = section.split("\n")[0].strip()      # dalsze wiersze to uwagi, np. o porze Mszy
    m = MASS_LABEL.search(section)
    if m:
        return m.group(1).strip()
    m = OLD_MASS_LABEL.search(section)
    if m:
        return "Msza " + m.group(1).strip()
    if section.lower() in RENAMED_SECTIONS:
        return RENAMED_SECTIONS[section.lower()]
    if GENERIC_SECTION.search(section):
        return ""
    return title_case(section)


def is_reading_title(text: str, block: bool) -> bool:
    """Tytuł czytania: w klasie block-title wystarczy słowo kluczowe, poza nią wersaliki."""
    text = text.replace("\n", " ").strip()
    if not READING_WORD.search(text):
        return text.lower().startswith("albo") and block
    return block or bool(UPPER_TITLE.match(text))


def parse_day(cache: pathlib.Path, day: dt.date) -> Day | None:
    pages = sorted(cache.glob(f"{day.isoformat()}-*.html"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    if not pages:
        return None
    masses: list[Mass] = [Mass("")]
    seen: set[int] = set()
    for path in pages:
        parse_page(page_body(path.read_text("utf-8")), masses, seen)
    masses = [m for m in masses if m.readings]
    if not masses:
        return None
    return Day(day, summary_of(pages[0].read_text("utf-8")), masses)


def parse_page(body: str, masses: list[Mass], seen: set[int]) -> None:
    """Przechodzi po akapitach i nagłówkach strony w kolejności.

    Kotwica ParN otwiera sekcję ze spisu treści. Może stać w osobnym nagłówku
    (wtedy to zwykle nazwa Mszy) albo w tytule czytania (Wigilia Paschalna).
    Sekcje z nagraniami i starym lekcjonarzem pomijamy. Treść przed pierwszą
    kotwicą też czytamy, bo niektóre strony nie mają spisu treści.
    """
    active = True
    reading: Reading | None = None
    for _tag, attrs, inner in ELEMENT.findall(body):
        cls = " ".join(CLASS.findall(attrs))
        block = "block-title" in cls
        anchor = PAR_ANCHOR.search(inner)
        text = clean(inner)
        if anchor:
            num = int(anchor.group(1))
            active = num not in seen and not SKIP.search(text)
            seen.add(num)
            reading = None
            if not active or (block and is_reading_title(text, True)):
                pass
            else:
                label = group_label(text)
                if label and masses[-1].label != label:
                    masses.append(Mass(label))
                continue
        if not active or not text:
            continue
        if block:
            reading = new_reading(masses[-1], text)
            continue
        if "bible-verse" in cls and reading is not None and not reading.ref:
            reading.ref = text.replace("\n", " ")
            continue
        for segment in SEGMENT_SPLIT.split(inner):
            seg_text = clean(segment)
            if not seg_text:
                continue
            inline = INLINE_TITLE.match(segment)
            if inline and is_reading_title(clean(inline.group(1)), False):
                reading = new_reading(masses[-1], clean(inline.group(1)))
                if inline.group(2) and clean(inline.group(2)):
                    reading.ref = clean(inline.group(2)).replace("\n", " ")
                continue
            if reading is None:
                continue
            if not reading.ref and not reading.paras and REFERENCE.fullmatch(seg_text):
                reading.ref = seg_text      # sygnatura bez klasy bible-verse
                continue
            para = Para(seg_text, style_of(segment, seg_text))
            if reading.verse:
                # gwiazdka oznacza półwiersz przy śpiewie - na zegarku tylko przeszkadza
                para.text = "\n".join(re.sub(r"\s*\*$", "", line) for line in para.text.split("\n"))
            reading.paras.append(para)


def new_reading(mass: Mass, raw_title: str) -> Reading:
    title = title_case(raw_title.replace("\n", " "))
    if title.lower().startswith("albo") and mass.readings:
        title = mass.readings[-1].title.split(" (albo)")[0] + " (albo)"
    reading = Reading(title, verse=bool(VERSE_TITLES.search(title)))
    mass.readings.append(reading)
    return reading

