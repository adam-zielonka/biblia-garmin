"""Księgi Biblii Tysiąclecia: skrót na biblia.deon.pl, pełna nazwa i liczba rozdziałów."""

OLD = [
    ("Rdz", "Księga Rodzaju", 50),
    ("Wj", "Księga Wyjścia", 40),
    ("Kpł", "Księga Kapłańska", 27),
    ("Lb", "Księga Liczb", 36),
    ("Pwt", "Księga Powtórzonego Prawa", 34),
    ("Joz", "Księga Jozuego", 24),
    ("Sdz", "Księga Sędziów", 21),
    ("Rt", "Księga Rut", 4),
    ("1 Sm", "1 Księga Samuela", 31),
    ("2 Sm", "2 Księga Samuela", 24),
    ("1 Krl", "1 Księga Królewska", 22),
    ("2 Krl", "2 Księga Królewska", 25),
    ("1 Krn", "1 Księga Kronik", 29),
    ("2 Krn", "2 Księga Kronik", 36),
    ("Ezd", "Księga Ezdrasza", 10),
    ("Ne", "Księga Nehemiasza", 13),
    ("Tb", "Księga Tobiasza", 14),
    ("Jdt", "Księga Judyty", 16),
    ("Est", "Księga Estery", 10),
    ("1 Mch", "1 Księga Machabejska", 16),
    ("2 Mch", "2 Księga Machabejska", 15),
    ("Hi", "Księga Hioba", 42),
    ("Ps", "Księga Psalmów", 150),
    ("Prz", "Księga Przysłów", 31),
    ("Koh", "Księga Koheleta", 12),
    ("Pnp", "Pieśń nad Pieśniami", 8),
    ("Mdr", "Księga Mądrości", 19),
    ("Syr", "Mądrość Syracha", 51),
    ("Iz", "Księga Izajasza", 66),
    ("Jr", "Księga Jeremiasza", 52),
    ("Lm", "Lamentacje", 5),
    ("Ba", "Księga Barucha", 6),
    ("Ez", "Księga Ezechiela", 48),
    ("Dn", "Księga Daniela", 14),
    ("Oz", "Księga Ozeasza", 14),
    ("Jl", "Księga Joela", 4),
    ("Am", "Księga Amosa", 9),
    ("Ab", "Księga Abdiasza", 1),
    ("Jon", "Księga Jonasza", 4),
    ("Mi", "Księga Micheasza", 7),
    ("Na", "Księga Nahuma", 3),
    ("Ha", "Księga Habakuka", 3),
    ("So", "Księga Sofoniasza", 3),
    ("Ag", "Księga Aggeusza", 2),
    ("Za", "Księga Zachariasza", 14),
    ("Ml", "Księga Malachiasza", 3),
]

NEW = [
    ("Mt", "Ewangelia wg św. Mateusza", 28),
    ("Mk", "Ewangelia wg św. Marka", 16),
    ("Łk", "Ewangelia wg św. Łukasza", 24),
    ("J", "Ewangelia wg św. Jana", 21),
    ("Dz", "Dzieje Apostolskie", 28),
    ("Rz", "List do Rzymian", 16),
    ("1 Kor", "1 List do Koryntian", 16),
    ("2 Kor", "2 List do Koryntian", 13),
    ("Ga", "List do Galatów", 6),
    ("Ef", "List do Efezjan", 6),
    ("Flp", "List do Filipian", 4),
    ("Kol", "List do Kolosan", 4),
    ("1 Tes", "1 List do Tesaloniczan", 5),
    ("2 Tes", "2 List do Tesaloniczan", 3),
    ("1 Tm", "1 List do Tymoteusza", 6),
    ("2 Tm", "2 List do Tymoteusza", 4),
    ("Tt", "List do Tytusa", 3),
    ("Flm", "List do Filemona", 1),
    ("Hbr", "List do Hebrajczyków", 13),
    ("Jk", "List św. Jakuba", 5),
    ("1 P", "1 List św. Piotra", 5),
    ("2 P", "2 List św. Piotra", 3),
    ("1 J", "1 List św. Jana", 5),
    ("2 J", "2 List św. Jana", 1),
    ("3 J", "3 List św. Jana", 1),
    ("Jud", "List św. Judy", 1),
    ("Ap", "Apokalipsa św. Jana", 22),
]


def cache_name(abbr: str, chapter: int, source: str = "deon") -> str:
    """Plik w cache/: strona z biblia.deon.pl albo (source="tb") z twojabiblia.pl."""
    suffix = ".tb.html" if source == "tb" else ".html"
    return f"{abbr.replace(' ', '_')}-{chapter}{suffix}"

# Stary Testament jest w czterech aplikacjach (grupy ksiąg): cały nie mieści się
# w 64 KB pamięci widżetu, bo każdy zasób z tekstem kosztuje stałą porcję pamięci.
# "st" służy tylko do pobierania całego Starego Testamentu naraz.
PARTS = {"pt": OLD[0:5], "hi": OLD[5:21], "md": OLD[21:28], "pr": OLD[28:46]}
TESTAMENTS = {"nt": NEW, "st": OLD, **PARTS}

# Krótkie nazwy do menu. Systemowe menu pokazuje zaznaczoną pozycję dużą
# pogrubioną czcionką tylko wtedy, gdy mieści się w jednym wierszu (ok. 138 px),
# a niezaznaczone pozycje mają tylko pierwszy wiersz. Dlatego nazwa ma jeden
# krótki wiersz (forma z „Księga …”, „List do …”, „Ewangelia wg …”); gdy nawet
# skrócona się nie mieści, druga część idzie do podpisu zamiast liczby rozdziałów.
SHORT = {
    # Nowy Testament
    "Mt": "Mateusza", "Mk": "Marka", "Łk": "Łukasza", "J": "Jana", "Dz": ("Dzieje", "Apostolskie"),
    "Rz": "Rzymian", "1 Kor": "1 Koryntian", "2 Kor": "2 Koryntian", "Ga": "Galatów", "Ef": "Efezjan",
    "Flp": "Filipian", "Kol": "Kolosan", "1 Tes": "1 Tesaloniczan", "2 Tes": "2 Tesaloniczan",
    "1 Tm": "1 Tymoteusza", "2 Tm": "2 Tymoteusza", "Tt": "Tytusa", "Flm": "Filemona", "Hbr": "Hebrajczyków",
    "Jk": "Jakuba", "1 P": "1 Piotra", "2 P": "2 Piotra", "1 J": "1 Jana", "2 J": "2 Jana", "3 J": "3 Jana",
    "Jud": "Judy", "Ap": "Apokalipsa",
    # Stary Testament
    "Rdz": "Rodzaju", "Wj": "Wyjścia", "Kpł": "Kapłańska", "Lb": "Liczb", "Pwt": ("Powtórzonego", "Prawa"),
    "Joz": "Jozuego", "Sdz": "Sędziów", "Rt": "Rut", "1 Sm": "1 Samuela", "2 Sm": "2 Samuela",
    "1 Krl": "1 Królewska", "2 Krl": "2 Królewska", "1 Krn": "1 Kronik", "2 Krn": "2 Kronik",
    "Ezd": "Ezdrasza", "Ne": "Nehemiasza", "Tb": "Tobiasza", "Jdt": "Judyty", "Est": "Estery",
    "1 Mch": "1 Machabejska", "2 Mch": "2 Machabejska", "Hi": "Hioba", "Ps": "Psalmy", "Prz": "Przysłów",
    "Koh": "Koheleta", "Pnp": ("Pieśń", "nad Pieśniami"), "Mdr": "Mądrości", "Syr": "Syracha",
    "Iz": "Izajasza", "Jr": "Jeremiasza", "Lm": "Lamentacje", "Ba": "Barucha", "Ez": "Ezechiela",
    "Dn": "Daniela", "Oz": "Ozeasza", "Jl": "Joela", "Am": "Amosa", "Ab": "Abdiasza", "Jon": "Jonasza",
    "Mi": "Micheasza", "Na": "Nahuma", "Ha": "Habakuka", "So": "Sofoniasza", "Ag": "Aggeusza",
    "Za": "Zachariasza", "Ml": "Malachiasza",
}

# Grupy ksiąg w menu: (nazwa, pierwsza księga, ostatnia, rzeczownik do podpisu).
# Grupa z jedną księgą to od razu ta księga.
# W częściach Starego Testamentu menu pokazuje od razu księgi (każda to osobna „grupa”).
GROUPS = {
    "nt": [("Ewangelie", 0, 3, "księga"), ("Dzieje Apostolskie", 4, 4, ""), ("Listy św. Pawła", 5, 18, "list"),
           ("Listy katolickie", 19, 25, "list"), ("Apokalipsa", 26, 26, "")],
    **{part: [("", b, b, "") for b in range(len(books))] for part, books in PARTS.items()},
}
