"""Odczyt rozdziałów Biblii Tysiąclecia zapisanych z biblia.deon.pl (cache/)."""
import html
import re

HEADING = re.compile(r'<div class="?(tytul\d|miedzytytul\d)"?>(.*?)</div>', re.S)


def clean(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", "", fragment)
    text = html.unescape(text).replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def parse_chapter(page: str) -> list[tuple[str, str]]:
    """Bloki rozdziału: ("heading", tytuł sekcji) albo ("para", akapit z numerami wersetów).

    Przypisy (<sup>) i duży numer rozdziału na początku pomijamy. Numer wersetu
    zostaje w tekście, np. "3 Błogosławieni ubodzy w duchu…".
    """
    start = page.find('<div class="tresc">')
    if start < 0:
        raise ValueError("strona bez tekstu rozdziału")
    end = page.find('<div class="bottom-navi">', start)
    body = page[start + len('<div class="tresc">'):end]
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
    """Akapity kończą się znacznikiem <br>; kilka <br> pod rząd to wciąż jeden odstęp."""
    for part in re.split(r"<br\s*/?>", fragment):
        text = clean(part)
        if text:
            blocks.append(("para", text))
