import Toybox.Lang;
import Toybox.WatchUi;

//! Menu dnia: nazwa dnia, czytania (albo Msze, gdy jest ich kilka)
//! i przejście do sąsiednich dni.
//!
//! Zestaw czytań po rozłożeniu: [sygnatury, grupy],
//! grupa: [nazwa Mszy albo "", czytania],
//! czytanie: [numer tytułu w Pages.TITLES, sygnatura, paczka, blok, liczba wierszy,
//!            liczba wierszy nagłówka].
module DayMenu {
    const INFO = -1;
    const NEXT_DAY = -2;
    const PREV_DAY = -3;
    const GROUP = 1000;            // identyfikator grupy: GROUP + numer
                                   // identyfikator czytania: grupa * 100 + numer

    //! Zestaw czytań dnia. W zasobie każdy zestaw jest jednym napisem
    //! (tools/build_data.py, encode_set), bo zagnieżdżone tablice JSON zajmują
    //! na zegarku za dużo pamięci. Rozkładamy tylko zestaw wybranego dnia.
    function loadSet(entry as Number) as Array {
        var s = entry / Data.NAME_BASE;
        var text = (WatchUi.loadResource(Pages.SETS[s / Pages.SETS_PER_PART] as ResourceId) as Array)
                   [s % Pages.SETS_PER_PART] as String;
        var parts = split(text, "#");
        var groups = [];
        for (var g = 1; g < parts.size(); g++) {
            var fields = split(parts[g] as String, "|");
            var items = [];
            for (var i = 1; i < fields.size(); i++) {
                var f = split(fields[i] as String, ";");
                var ref = f[5] as String;
                for (var k = 6; k < f.size(); k++) {
                    ref += ";" + f[k];               // średnik w samej sygnaturze
                }
                items.add([(f[0] as String).toNumber(), ref, (f[1] as String).toNumber(),
                           (f[2] as String).toNumber(), (f[3] as String).toNumber(),
                           (f[4] as String).toNumber()]);
            }
            groups.add([fields[0], items]);
        }
        return [parts[0], groups];
    }

    function split(text as String, sep as String) as Array<String> {
        var out = [] as Array<String>;
        var i = text.find(sep);
        while (i != null) {
            out.add(text.substring(0, i) as String);
            text = text.substring(i + 1, text.length()) as String;
            i = text.find(sep);
        }
        out.add(text);
        return out;
    }

    function create(ymd as Number) as [WatchUi.Views, WatchUi.InputDelegates] {
        var entry = Days.entry(ymd);
        var menu = new WatchUi.Menu2({:title => Days.label(ymd)});
        var day = null;
        if (entry == null) {
            menu.addItem(new WatchUi.MenuItem("Brak czytań", "Wgraj nowszą wersję", INFO, null));
        } else {
            day = loadSet(entry);
            menu.addItem(new WatchUi.MenuItem(dayName(entry), day[0] as String, INFO, null));
            var groups = day[1] as Array;
            if (groups.size() == 1) {
                addReadings(menu, (groups[0] as Array)[1] as Array, 0);
            } else {
                for (var g = 0; g < groups.size(); g++) {
                    var group = groups[g] as Array;
                    menu.addItem(new WatchUi.MenuItem(group[0] as String, gospel(group[1] as Array), GROUP + g, null));
                }
            }
        }
        menu.addItem(new WatchUi.MenuItem("Następny dzień", Days.label(Days.shift(ymd, 1)), NEXT_DAY, null));
        menu.addItem(new WatchUi.MenuItem("Poprzedni dzień", Days.label(Days.shift(ymd, -1)), PREV_DAY, null));
        return [menu, new DayMenuDelegate(ymd, day)];
    }

    //! Nazwa dnia do menu, złamana na wiersze.
    function dayName(entry as Number) as String {
        var n = entry % Data.NAME_BASE;
        var part = WatchUi.loadResource(Pages.NAMES[n / Pages.NAMES_PER_PART] as ResourceId) as Array;
        return part[n % Pages.NAMES_PER_PART] as String;
    }

    function title(item as Array) as String {
        return Pages.TITLES[item[0] as Number] as String;
    }

    function addReadings(menu as WatchUi.Menu2, items as Array, group as Number) as Void {
        for (var i = 0; i < items.size(); i++) {
            var item = items[i] as Array;
            var ref = item[1] as String;
            menu.addItem(new WatchUi.MenuItem(title(item), ref.length() > 0 ? ref : null, group * 100 + i, null));
        }
    }

    //! Sygnatura Ewangelii jako podpis grupy.
    function gospel(items as Array) as String? {
        for (var i = items.size() - 1; i >= 0; i--) {
            var item = items[i] as Array;
            if (title(item).find("Ewangelia") == 0) {
                return item[1] as String;
            }
        }
        return null;
    }
}

class DayMenuDelegate extends WatchUi.Menu2InputDelegate {
    private var _ymd as Number;
    private var _day as Array?;

    function initialize(ymd as Number, day as Array?) {
        Menu2InputDelegate.initialize();
        _ymd = ymd;
        _day = day;
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId() as Number;
        if (id == DayMenu.NEXT_DAY || id == DayMenu.PREV_DAY) {
            var other = DayMenu.create(Days.shift(_ymd, id == DayMenu.NEXT_DAY ? 1 : -1));
            WatchUi.switchToView(other[0], other[1], WatchUi.SLIDE_IMMEDIATE);
            return;
        }
        var day = _day;
        if (id == DayMenu.INFO || day == null) {
            return;
        }
        var groups = day[1] as Array;
        if (id >= DayMenu.GROUP) {
            var group = groups[id - DayMenu.GROUP] as Array;
            var sub = new WatchUi.Menu2({:title => group[0] as String});
            DayMenu.addReadings(sub, group[1] as Array, id - DayMenu.GROUP);
            WatchUi.pushView(sub, new DayMenuDelegate(_ymd, day), WatchUi.SLIDE_LEFT);
            return;
        }
        var view = new ReaderView((groups[id / 100] as Array)[1] as Array, id % 100);
        WatchUi.pushView(view, new ReaderDelegate(view), WatchUi.SLIDE_LEFT);
    }
}
