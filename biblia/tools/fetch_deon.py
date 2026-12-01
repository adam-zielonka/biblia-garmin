#!/usr/bin/env python3
"""Pobiera rozdziały Biblii Tysiąclecia z biblia.deon.pl do cache/.

Strony są w ISO-8859-2; zapisujemy je w UTF-8. Już pobrane rozdziały są
pomijane, więc przerwane pobieranie można uruchomić ponownie.

Po ostatnim rozdziale każdej księgi sprawdza, że link „następny” prowadzi już do
innej księgi, czyli że liczba rozdziałów w tools/ksiegi.py się zgadza.

    python3 tools/fetch_deon.py --testament nt     # Nowy Testament
    python3 tools/fetch_deon.py --testament st     # Stary Testament
"""
import argparse
import html
import re
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ksiegi import TESTAMENTS, cache_name  # noqa: E402

URL = "https://biblia.deon.pl/otworz.php?skrot="
BY_ID = "https://biblia.deon.pl/rozdzial.php?id="
USER_AGENT = "Mozilla/5.0 (compatible; biblia-garmin/1.0)"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def get(url: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("iso-8859-2"), resp.geturl()


def label(page: str) -> str | None:
    """Rozdział, który pokazuje strona, np. "Rdz 27" (pogrubiony w nawigacji).
    Księgi z jednym rozdziałem nie mają go w nawigacji - wtedy None."""
    m = re.search(r"&nbsp;<b>([^<]+)</b>&nbsp;", page)
    return html.unescape(m.group(1)).strip() if m else None


def page_id(page: str, url: str = "") -> int | None:
    m = re.search(r"rozdzial\.php\?id=(\d+)", url) or re.search(r"rozdzial\.php\?id=(\d+)#", page)
    return int(m.group(1)) if m else None


def fetch(abbr: str, chapter: int, previous_id: int | None) -> str:
    """Strona rozdziału. Najpierw po skrócie (otworz.php). Ten adres czasem
    zwraca stronę bez tekstu (chwilowy błąd bazy danych serwera, a dla kilku
    rozdziałów stale), więc wtedy próbujemy numeru rozdziału: w obrębie księgi
    numery rosną o jeden. Strona musi pokazywać właściwy rozdział."""
    want = f"{abbr} {chapter}"
    query = urllib.parse.quote(want.encode("iso-8859-2"))
    for attempt in range(5):
        try:
            page, _ = get(URL + query)
            # księgi z jednym rozdziałem nie mają numeru rozdziału w nawigacji
            if '<div class="tresc">' in page and label(page) in (want, None):
                return page
            problem = "strona bez tekstu rozdziału"
        except Exception as exc:  # noqa: BLE001 - ponawiamy każdy błąd sieci
            problem = str(exc)
        if previous_id is not None:
            try:
                page, _ = get(f"{BY_ID}{previous_id + 1}")
                if '<div class="tresc">' in page and label(page) == want:
                    return page
            except Exception:  # noqa: BLE001
                pass
        print(f"  {want}: {problem}, ponawiam", file=sys.stderr)
        time.sleep(20 * (attempt + 1))
    raise SystemExit(f"{want}: nie udało się pobrać rozdziału")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--delay", type=float, default=1.5, help="przerwa między pobraniami w sekundach")
    ap.add_argument("--testament", choices=sorted(TESTAMENTS), required=True)
    ap.add_argument("--cache", default=str(ROOT / "cache"))
    args = ap.parse_args()
    cache = pathlib.Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    for abbr, _name, chapters in TESTAMENTS[args.testament]:
        previous_id = None
        for chapter in range(1, chapters + 1):
            path = cache / cache_name(abbr, chapter)
            if path.exists() and path.stat().st_size > 1000:
                page = path.read_text("utf-8")
            else:
                page = fetch(abbr, chapter, previous_id)
                path.write_text(page, "utf-8")
                print(f"{abbr} {chapter}", flush=True)
                time.sleep(args.delay)
            previous_id = page_id(page)
            if chapter == chapters:
                nxt = re.search(r'otworz\.php\?skrot=([^"]+)" class="rd" title="następny"', page)
                if nxt and html.unescape(nxt.group(1)) == f"{abbr} {chapter + 1}":
                    raise SystemExit(f"{abbr} ma więcej niż {chapters} rozdziałów - popraw tools/ksiegi.py")

if __name__ == "__main__":
    main()
