import Toybox.Lang;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

//! Daty zapisane jako liczby RRRRMMDD i dostęp do spisu dni.
//!
//! Spis roku (Data.YEARS) ma dla każdego dnia liczbę zestaw * NAME_BASE + nazwa:
//! numer zestawu czytań (Pages.SETS) i numer nazwy dnia (Data.NAMES).
(:glance)
module Days {
    const WEEKDAYS = ["Nd", "Pn", "Wt", "Śr", "Cz", "Pt", "So"];
    const MONTHS = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"];
    const BEFORE_MONTH = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];

    function today() as Number {
        var t = Gregorian.info(Time.now(), Time.FORMAT_SHORT);
        return (t.year as Number) * 10000 + (t.month as Number) * 100 + (t.day as Number);
    }

    //! Południe danego dnia w UTC: dodawanie dób nie trafia wtedy na zmianę czasu.
    function noon(ymd as Number) as Time.Moment {
        return Gregorian.moment({:year => ymd / 10000, :month => (ymd / 100) % 100, :day => ymd % 100,
                                 :hour => 12, :minute => 0, :second => 0});
    }

    function shift(ymd as Number, days as Number) as Number {
        var m = noon(ymd).add(new Time.Duration(days * Gregorian.SECONDS_PER_DAY));
        var t = Gregorian.utcInfo(m, Time.FORMAT_SHORT);
        return (t.year as Number) * 10000 + (t.month as Number) * 100 + (t.day as Number);
    }

    //! Np. "Wt 1 gru".
    function label(ymd as Number) as String {
        var t = Gregorian.utcInfo(noon(ymd), Time.FORMAT_SHORT);
        return WEEKDAYS[(t.day_of_week as Number) - 1] + " " + (ymd % 100) + " " + MONTHS[(ymd / 100) % 100 - 1];
    }

    function inRange(ymd as Number) as Boolean {
        return ymd >= Data.FIRST_DAY && ymd <= Data.LAST_DAY;
    }

    //! Wpis dnia ze spisu roku albo null, gdy dnia nie ma w danych.
    function entry(ymd as Number) as Number? {
        if (!inRange(ymd)) {
            return null;
        }
        var y = ymd / 10000;
        var m = (ymd / 100) % 100;
        var day = (BEFORE_MONTH[m - 1] as Number) + ymd % 100 - 1;
        if (m > 2 && ((y % 4 == 0 && y % 100 != 0) || y % 400 == 0)) {
            day += 1;
        }
        var days = WatchUi.loadResource(Data.YEARS[y - Data.FIRST_YEAR] as ResourceId) as Array;
        var value = days[day] as Number;
        return value < 0 ? null : value;
    }

    //! Nazwa dnia do podglądu (krótka, złamana na dwa wiersze) albo null,
    //! gdy dnia nie ma w danych.
    function name(ymd as Number) as String? {
        var e = entry(ymd);
        if (e == null) {
            return null;
        }
        var n = e % Data.NAME_BASE;
        var part = WatchUi.loadResource(Data.GLANCE_NAMES[n / Data.GLANCE_NAMES_PER_PART] as ResourceId) as Array;
        return part[n % Data.GLANCE_NAMES_PER_PART] as String;
    }
}
