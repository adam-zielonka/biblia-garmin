#!/usr/bin/env python3
"""Pobiera strony z czytaniami mszalnymi z liturgia.wiara.pl do katalogu cache/.

Dla każdego dnia pobiera pierwszą stronę, a z jej spisu treści dobiera kolejne
strony z tekstami (np. kolejne Msze w Boże Narodzenie albo czytania Wigilii
Paschalnej). Pomija nagrania wideo i stary lekcjonarz. Już pobrane strony nie
są pobierane ponownie.

    python3 tools/fetch_wiara.py --start 2026-12-01 --days 365
"""
import argparse
import datetime as dt
import html
import pathlib
import re
import sys
import time
import urllib.request

BASE = "https://liturgia.wiara.pl/kalendarz/67b53.Czytania-mszalne/"
USER_AGENT = "Mozilla/5.0 (compatible; czytania-garmin/1.0)"
SKIP = re.compile(r"wideo|odsłuch|starego lekcjonarza", re.I)
ROOT = pathlib.Path(__file__).resolve().parent.parent


def page_path(cache: pathlib.Path, day: dt.date, page: int) -> pathlib.Path:
    return cache / f"{day.isoformat()}-{page}.html"


def fetch(url: str, path: pathlib.Path, delay: float) -> str:
    if path.exists() and path.stat().st_size > 1000:
        return path.read_text("utf-8")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read().decode("utf-8")
            break
        except Exception as exc:  # noqa: BLE001 - ponawiamy każdy błąd sieci
            if attempt == 3:
                raise
            print(f"  błąd {exc}, ponawiam", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    path.write_text(data, "utf-8")
    time.sleep(delay)
    return data


def text_pages(first_page: str, day: dt.date) -> list[int]:
    """Numery stron ze spisu treści, które zawierają teksty czytań."""
    index = re.search(r'<div class="content_index">(.*?)</div>', first_page, re.S)
    if not index:
        return [1]
    pages = []
    for page, label in re.findall(
        r'<a href="[^"]*/%s/(\d+)#Par\d+">(.*?)</a>' % day.isoformat(), index.group(1)
    ):
        label = html.unescape(re.sub(r"<[^>]+>", "", label))
        if not SKIP.search(label) and int(page) not in pages:
            pages.append(int(page))
    return pages or [1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default=dt.date.today().isoformat(), help="pierwszy dzień (RRRR-MM-DD)")
    ap.add_argument("--days", type=int, default=365, help="liczba dni")
    ap.add_argument("--delay", type=float, default=1.0, help="przerwa między pobraniami w sekundach")
    ap.add_argument("--cache", default=str(ROOT / "cache"))
    args = ap.parse_args()

    cache = pathlib.Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    start = dt.date.fromisoformat(args.start)
    for n in range(args.days):
        day = start + dt.timedelta(days=n)
        first = fetch(BASE + day.isoformat(), page_path(cache, day, 1), args.delay)
        pages = text_pages(first, day)
        for page in pages:
            if page != 1:
                fetch(f"{BASE}{day.isoformat()}/{page}", page_path(cache, day, page), args.delay)
        print(f"{day.isoformat()}: strony {pages}", flush=True)


if __name__ == "__main__":
    main()
