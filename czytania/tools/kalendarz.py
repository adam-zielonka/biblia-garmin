"""Nazwy dni roku liturgicznego według kalendarza Kościoła w Polsce.

Strona z czytaniami nie podaje nazwy dnia, więc liczymy ją sami: okresy i
tygodnie z daty Wielkanocy i pierwszej niedzieli Adwentu, do tego uroczystości
i święta (ogólne i polskie) z regułami przenoszenia. Wspomnień nie
uwzględniamy, z wyjątkiem kilku zależnych od Wielkanocy, które mają własne
czytania.
"""
import datetime as dt

D = dt.timedelta

WEEKDAYS = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
ORDINALS = ["Pierwszy", "Drugi", "Trzeci", "Czwarty", "Piąty", "Szósty", "Siódmy", "Ósmy"]

# Uroczystości o stałej dacie (miesiąc, dzień).
SOLEMNITIES = {
    (1, 1): "Świętej Bożej Rodzicielki Maryi",
    (1, 6): "Objawienie Pańskie",
    (3, 19): "Uroczystość św. Józefa, Oblubieńca NMP",
    (3, 25): "Zwiastowanie Pańskie",
    (4, 23): "Uroczystość św. Wojciecha, biskupa i męczennika",
    (5, 3): "Najświętszej Maryi Panny, Królowej Polski",
    (5, 8): "Uroczystość św. Stanisława, biskupa i męczennika",
    (6, 24): "Narodzenie św. Jana Chrzciciela",
    (6, 29): "Świętych Apostołów Piotra i Pawła",
    (8, 15): "Wniebowzięcie Najświętszej Maryi Panny",
    (8, 26): "Najświętszej Maryi Panny Częstochowskiej",
    (11, 1): "Wszystkich Świętych",
    (12, 8): "Niepokalane Poczęcie Najświętszej Maryi Panny",
    (12, 25): "Narodzenie Pańskie",
}

# Święta Pańskie: w okresie zwykłym zastępują niedzielę.
LORD_FEASTS = {
    (2, 2): "Ofiarowanie Pańskie",
    (8, 6): "Przemienienie Pańskie",
    (9, 14): "Podwyższenie Krzyża Świętego",
    (11, 9): "Rocznica poświęcenia Bazyliki Laterańskiej",
}

# Pozostałe święta: ustępują niedzielom, w Wielkim Tygodniu i oktawie Wielkanocy
# są pomijane.
FEASTS = {
    (1, 25): "Nawrócenie św. Pawła, Apostoła",
    (2, 14): "Święto św. Cyryla i Metodego, patronów Europy",
    (2, 22): "Katedry św. Piotra, Apostoła",
    (3, 4): "Święto św. Kazimierza, królewicza",
    (4, 25): "Święto św. Marka, Ewangelisty",
    (4, 29): "Święto św. Katarzyny Sieneńskiej, patronki Europy",
    (5, 6): "Święto Świętych Apostołów Filipa i Jakuba",
    (5, 14): "Święto św. Macieja, Apostoła",
    (5, 16): "Święto św. Andrzeja Boboli, patrona Polski",
    (5, 31): "Nawiedzenie Najświętszej Maryi Panny",
    (7, 3): "Święto św. Tomasza, Apostoła",
    (7, 11): "Święto św. Benedykta, patrona Europy",
    (7, 22): "Święto św. Marii Magdaleny",
    (7, 23): "Święto św. Brygidy, patronki Europy",
    (7, 25): "Święto św. Jakuba, Apostoła",
    (8, 9): "Święto św. Teresy Benedykty od Krzyża, patronki Europy",
    (8, 10): "Święto św. Wawrzyńca, diakona i męczennika",
    (8, 24): "Święto św. Bartłomieja, Apostoła",
    (9, 8): "Narodzenie Najświętszej Maryi Panny",
    (9, 18): "Święto św. Stanisława Kostki, patrona Polski",
    (9, 21): "Święto św. Mateusza, Apostoła i Ewangelisty",
    (9, 29): "Świętych Archaniołów Michała, Gabriela i Rafała",
    (10, 18): "Święto św. Łukasza, Ewangelisty",
    (10, 28): "Święto Świętych Apostołów Szymona i Judy Tadeusza",
    (11, 30): "Święto św. Andrzeja, Apostoła",
    (12, 26): "Święto św. Szczepana, pierwszego męczennika",
    (12, 27): "Święto św. Jana, Apostoła i Ewangelisty",
    (12, 28): "Święto Świętych Młodzianków, męczenników",
}

ALL_SOULS = (11, 2)


def roman(n: int) -> str:
    out = ""
    for value, sym in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out += sym
            n -= value
    return out


def easter(year: int) -> dt.date:
    """Data Wielkanocy (algorytm Meeusa/Jonesa/Butchera)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def advent1(year: int) -> dt.date:
    """Pierwsza niedziela Adwentu: czwarta niedziela przed 25 grudnia."""
    christmas = dt.date(year, 12, 25)
    last_sunday = christmas - D(days=christmas.isoweekday() % 7 or 7)
    return last_sunday - D(weeks=3)


def baptism(year: int) -> dt.date:
    """Chrzest Pański: niedziela po 6 stycznia."""
    epiphany = dt.date(year, 1, 6)
    return epiphany + D(days=6 - epiphany.weekday() or 7)


def holy_family(year: int) -> dt.date:
    """Niedziela w oktawie Narodzenia Pańskiego albo 30 grudnia."""
    for day in range(26, 32):
        d = dt.date(year, 12, day)
        if d.weekday() == 6:
            return d
    return dt.date(year, 12, 30)


def temporal(d: dt.date) -> tuple[str, str]:
    """Nazwa dnia z okresu liturgicznego i sam okres.

    Okres: "adwent", "narodzenie", "zwykly", "post", "triduum", "wielkanoc".
    """
    wd = WEEKDAYS[d.weekday()]
    sunday = d.weekday() == 6
    y = d.year
    e = easter(y)
    a1 = advent1(y)
    if d >= a1:
        if d < dt.date(y, 12, 25):
            week = (d - a1).days // 7 + 1
            if sunday:
                name = f"{roman(week)} Niedziela Adwentu" + (" (Gaudete)" if week == 3 else "")
            elif d.month == 12 and d.day >= 17:
                name = f"Adwent – {d.day} grudnia"     # od 17 grudnia czytania zależą od daty
            else:
                name = f"{wd} {roman(week)} tygodnia Adwentu"
            return name, "adwent"
        return christmas_time(d), "narodzenia"
    bap = baptism(y)
    if d <= bap:
        return christmas_time(d), "narodzenia"
    ash = e - D(days=46)
    if d < ash:
        week = (d - bap).days // 7 + 1
        return (f"{roman(week)} Niedziela zwykła" if sunday else f"{wd} {roman(week)} tygodnia zwykłego"), "zwykly"
    if d < e - D(days=42):
        return ("Środa Popielcowa" if d == ash else f"{wd} po Popielcu"), "post"
    if d < e - D(days=7):
        week = (d - (e - D(days=42))).days // 7 + 1
        if sunday:
            return f"{roman(week)} Niedziela Wielkiego Postu" + (" (Laetare)" if week == 4 else ""), "post"
        return f"{wd} {roman(week)} tygodnia Wielkiego Postu", "post"
    if d < e:
        names = ["Niedziela Palmowa Męki Pańskiej", "Wielki Poniedziałek", "Wielki Wtorek", "Wielka Środa",
                 "Wielki Czwartek", "Wielki Piątek Męki Pańskiej", "Wielka Sobota – Wigilia Paschalna"]
        return names[(d - (e - D(days=7))).days], "triduum" if d >= e - D(days=3) else "post"
    if d == e:
        return "Niedziela Zmartwychwstania Pańskiego", "wielkanoc"
    if d < e + D(days=7):
        return f"{wd} w oktawie Wielkanocy", "wielkanoc"
    if d == e + D(days=7):
        return "II Niedziela Wielkanocna, czyli Miłosierdzia Bożego", "wielkanoc"
    if d < e + D(days=49):
        if d == e + D(days=42):
            return "Wniebowstąpienie Pańskie", "wielkanoc"
        week = (d - e).days // 7 + 1
        return (f"{roman(week)} Niedziela Wielkanocna" if sunday
                else f"{wd} {roman(week)} tygodnia wielkanocnego"), "wielkanoc"
    if d == e + D(days=49):
        return "Niedziela Zesłania Ducha Świętego", "wielkanoc"
    week = 34 - (a1 - d - D(days=1)).days // 7
    if sunday and d == a1 - D(days=7):
        return "Jezusa Chrystusa, Króla Wszechświata", "zwykly"
    return (f"{roman(week)} Niedziela zwykła" if sunday else f"{wd} {roman(week)} tygodnia zwykłego"), "zwykly"


def christmas_time(d: dt.date) -> str:
    y = d.year
    wd = WEEKDAYS[d.weekday()]
    if d.month == 12:
        if d == holy_family(y):
            return "Święto Świętej Rodziny: Jezusa, Maryi i Józefa"
        if d.day == 25:
            return SOLEMNITIES[(12, 25)]
        if d.day in (26, 27, 28):
            return FEASTS[(12, d.day)]
        return f"{ORDINALS[d.day - 25]} dzień w oktawie Narodzenia Pańskiego"
    if d.day == 1:
        return SOLEMNITIES[(1, 1)]
    if d.day == 6:
        return SOLEMNITIES[(1, 6)]
    if d == baptism(y):
        return "Święto Chrztu Pańskiego"
    if d.weekday() == 6 and d.day < 6:
        return "II Niedziela po Narodzeniu Pańskim"
    return f"{wd} okresu Narodzenia Pańskiego" if d.day < 6 else f"{wd} po Objawieniu Pańskim"


def movable(d: dt.date) -> str | None:
    """Uroczystości i wspomnienia zależne od Wielkanocy (po Zesłaniu Ducha Świętego)."""
    e = easter(d.year)
    pentecost = e + D(days=49)
    names = {
        pentecost + D(days=1): "Najświętszej Maryi Panny, Matki Kościoła",
        pentecost + D(days=4): "Jezusa Chrystusa, Najwyższego i Wiecznego Kapłana",
        pentecost + D(days=7): "Najświętszej Trójcy",
        pentecost + D(days=11): "Najświętszego Ciała i Krwi Chrystusa",
        pentecost + D(days=19): "Najświętszego Serca Pana Jezusa",
        pentecost + D(days=20): "Niepokalanego Serca Najświętszej Maryi Panny",
    }
    return names.get(d)


def solemnity_keys(year: int) -> dict[dt.date, tuple[int, int]]:
    """Uroczystości o stałej dacie po przeniesieniach: dzień obchodu -> (miesiąc, dzień) z kalendarza."""
    e = easter(year)
    holy_week = (e - D(days=7), e + D(days=7))   # od Niedzieli Palmowej do II Niedzieli Wielkanocnej
    out: dict[dt.date, tuple[int, int]] = {}
    for (m, day) in SOLEMNITIES:
        if (m, day) in ((12, 25), (1, 1), (1, 6)):
            continue
        d = dt.date(year, m, day)
        moved = False
        if holy_week[0] <= d <= holy_week[1]:
            moved = True
            if (m, day) == (3, 19):
                d = e - D(days=8)            # sobota przed Niedzielą Palmową
            else:
                d = e + D(days=8)            # poniedziałek po II Niedzieli Wielkanocnej
        elif d.weekday() == 6:
            _, season = temporal(d)
            if season in ("adwent", "post", "wielkanoc"):
                moved = True
                d = d + D(days=1)
        # Przeniesiona uroczystość trafia na najbliższy dzień bez innej uroczystości
        # i bez święta (np. św. Wojciech nie na św. Marka, tylko dzień później).
        while d in out or (moved and ((d.month, d.day) in FEASTS or (d.month, d.day) in LORD_FEASTS)):
            d = d + D(days=1)
        out[d] = (m, day)
    return out


def solemnity_dates(year: int) -> dict[dt.date, str]:
    """Uroczystości o stałej dacie po przeniesieniach w danym roku."""
    return {d: SOLEMNITIES[md] for d, md in solemnity_keys(year).items()}


def day_name(d: dt.date) -> str:
    name, season = temporal(d)
    if season == "narodzenia" or season == "triduum":
        return name
    e = easter(d.year)
    if e - D(days=7) <= d <= e + D(days=7) or d == e + D(days=42) or d == e + D(days=49):
        return name                          # Wielki Tydzień, oktawa, Wniebowstąpienie, Zesłanie
    if d == e - D(days=46):
        return name                          # Środa Popielcowa
    special = movable(d)
    if special and not special.startswith("Niepokalanego"):
        return special
    solemn = solemnity_dates(d.year).get(d)
    if solemn:
        return solemn
    if special:
        return special
    sunday = d.weekday() == 6
    key = (d.month, d.day)
    if key == ALL_SOULS:
        return "Wspomnienie wszystkich wiernych zmarłych"
    if key in LORD_FEASTS and (not sunday or season == "zwykly"):
        return LORD_FEASTS[key]
    if key in FEASTS and not sunday:
        return FEASTS[key]
    return name
