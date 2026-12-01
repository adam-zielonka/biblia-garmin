#!/usr/bin/env python3
"""Pobiera rozdziały Biblii Tysiąclecia z biblia.deon.pl do cache/.

Rozdziały, których biblia.deon.pl nie oddaje (stały błąd jej bazy danych, np.
Ps 101), bierze z twojabiblia.pl - to ten sam przekład - i zapisuje jako
<skrót>-<rozdział>.tb.html.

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
TWOJABIBLIA = "https://twojabiblia.pl/czytaj/{abbr}/{chapter}/"
USER_AGENT = "Mozilla/5.0 (compatible; biblia-garmin/1.0)"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def get(url: str, encoding: str = "iso-8859-2") -> tuple[str, str]:
    """Strona i adres po przekierowaniu. biblia.deon.pl jest w ISO-8859-2."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode(encoding), resp.geturl()


def label(page: str) -> str | None:
    """Rozdział, który pokazuje strona, np. "Rdz 27" (pogrubiony w nawigacji).
    Księgi z jednym rozdziałem nie mają go w nawigacji - wtedy None."""
    # przed numerem jest link „poprzedni” i &nbsp;, a w pierwszym rozdziale samo „««”
    m = re.search(r"(?:&nbsp;|&laquo; )<b>([^<]+)</b>&nbsp;", page)
    return html.unescape(m.group(1)).strip() if m else None


def page_id(page: str, url: str = "") -> int | None:
    m = re.search(r"rozdzial\.php\?id=(\d+)", url) or re.search(r"rozdzial\.php\?id=(\d+)#", page)
    return int(m.group(1)) if m else None


def fetch(abbr: str, chapter: int, count: int, previous_id: int | None) -> str | None:
    """Strona rozdziału. Najpierw po skrócie (otworz.php). Ten adres czasem
    zwraca stronę bez tekstu (chwilowy błąd bazy danych serwera, a dla kilku
    rozdziałów stale), więc wtedy próbujemy numeru rozdziału (rozdzial.php?id=).
    Numery rosną o jeden w obrębie księgi: bierzemy numer poprzedniego
    rozdziału plus jeden, a dla pierwszego rozdziału księgi numer drugiego
    minus jeden. Strona musi pokazywać właściwy rozdział. Gdy wszystko zawiedzie,
    zwraca None (rozdział trafia na listę brakujących)."""
    want = f"{abbr} {chapter}"

    def by_abbr(name: str) -> tuple[str | None, int | None]:
        page, url = get(URL + urllib.parse.quote(name.encode("iso-8859-2")))
        # księgi z jednym rozdziałem nie mają numeru rozdziału w nawigacji
        if '<div class="tresc">' in page and label(page) in (name, None):
            return page, page_id(page, url)
        return None, None

    for attempt in range(5):
        try:
            page, _ = by_abbr(want)
            if page:
                return page
            problem = "strona bez tekstu rozdziału"
            candidates = [previous_id + 1] if previous_id is not None else []
            if chapter < count:
                _, next_id = by_abbr(f"{abbr} {chapter + 1}")
                if next_id is not None:
                    candidates.append(next_id - 1)
            for cid in dict.fromkeys(candidates):
                page, _ = get(f"{BY_ID}{cid}")
                if '<div class="tresc">' in page and label(page) == want:
                    return page
        except Exception as exc:  # noqa: BLE001 - ponawiamy każdy błąd sieci
            problem = str(exc)
        print(f"  {want}: {problem}, ponawiam", file=sys.stderr)
        time.sleep(20 * (attempt + 1))
    return None


def fetch_twojabiblia(abbr: str, chapter: int) -> str | None:
    """Rozdział z twojabiblia.pl; skrót bez spacji, np. 1Kor, Kpł."""
    url = TWOJABIBLIA.format(abbr=urllib.parse.quote(abbr.replace(" ", "")), chapter=chapter)
    try:
        page, _ = get(url, "utf-8")
    except Exception as exc:  # noqa: BLE001
        print(f"  {abbr} {chapter} z twojabiblia.pl: {exc}", file=sys.stderr)
        return None
    return page if 'data-chapter="' in page else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--delay", type=float, default=1.5, help="przerwa między pobraniami w sekundach")
    ap.add_argument("--testament", choices=sorted(TESTAMENTS), required=True)
    ap.add_argument("--cache", default=str(ROOT / "cache"))
    args = ap.parse_args()
    cache = pathlib.Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    missing = []
    for abbr, _name, chapters in TESTAMENTS[args.testament]:
        previous_id = None
        for chapter in range(1, chapters + 1):
            path = cache / cache_name(abbr, chapter)
            backup = cache / cache_name(abbr, chapter, "tb")
            if backup.exists() and not path.exists():
                previous_id = None
                continue
            if path.exists() and path.stat().st_size > 1000:
                page = path.read_text("utf-8")
            else:
                page = fetch(abbr, chapter, chapters, previous_id)
                if page is None:
                    previous_id = None
                    other = fetch_twojabiblia(abbr, chapter)
                    if other:
                        backup.write_text(other, "utf-8")
                        print(f"{abbr} {chapter}: z twojabiblia.pl", flush=True)
                    else:
                        missing.append(f"{abbr} {chapter}")
                        print(f"{abbr} {chapter}: nie udało się pobrać, pomijam", flush=True)
                    continue
                path.write_text(page, "utf-8")
                print(f"{abbr} {chapter}", flush=True)
                time.sleep(args.delay)
            previous_id = page_id(page)
            if chapter == chapters:
                nxt = re.search(r'otworz\.php\?skrot=([^"]+)" class="rd" title="następny"', page)
                if nxt and html.unescape(nxt.group(1)) == f"{abbr} {chapter + 1}":
                    raise SystemExit(f"{abbr} ma więcej niż {chapters} rozdziałów - popraw tools/ksiegi.py")
    if missing:
        raise SystemExit(f"nie pobrano {len(missing)} rozdziałów: {', '.join(missing)} - uruchom ponownie później")


if __name__ == "__main__":
    main()
