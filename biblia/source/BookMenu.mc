import Toybox.Lang;
import Toybox.WatchUi;

//! Menu ksiąg i rozdziałów.
//!
//! Na górze "Kontynuuj" (jeśli coś już czytano). Potem księgi albo, gdy wariant
//! je ma (Stary Testament), grupy ksiąg: Pięcioksiąg, księgi historyczne itd.
//! Po wybraniu księgi lista rozdziałów z pierwszym tytułem sekcji jako podpisem.
//! Księgi dłuższe niż Pages.RANGE_FROM rozdziałów (np. Psalmy) mają najpierw
//! przedziały po Pages.RANGE: długie menu zajmowałoby za dużo pamięci.
module BookMenu {
    const CONTINUE = -1;
    const GROUP = 1000;            // identyfikator grupy ksiąg: GROUP + numer
    const RANGE = 10000;           // identyfikator przedziału rozdziałów: RANGE + pierwszy rozdział

    function create() as [WatchUi.Views, WatchUi.InputDelegates] {
        var menu = new WatchUi.Menu2({:title => Pages.TITLE});
        var position = Position.load();
        if (position != null) {
            menu.addItem(new WatchUi.MenuItem("Kontynuuj", Position.label(position) + " · " + position[3] + "%",
                                              CONTINUE, null));
        }
        if (Pages.GROUPS.size() > 0) {
            for (var g = 0; g < Pages.GROUPS.size(); g++) {
                var group = Pages.GROUPS[g] as Array;
                menu.addItem(new WatchUi.MenuItem(group[0] as String, Pages.GROUP_COUNTS[g] as String, GROUP + g, null));
            }
        } else {
            addBooks(menu, 0, Pages.NAMES.size() - 1);
        }
        return [menu, new BookMenuDelegate()];
    }

    function addBooks(menu as WatchUi.Menu2, first as Number, last as Number) as Void {
        for (var b = first; b <= last; b++) {
            menu.addItem(new WatchUi.MenuItem(Pages.NAMES[b] as String, Pages.COUNTS[b] as String, b, null));
        }
    }

    function openGroup(g as Number) as Void {
        var group = Pages.GROUPS[g] as Array;
        var menu = new WatchUi.Menu2({:title => group[0] as String});
        addBooks(menu, group[1] as Number, group[2] as Number);
        WatchUi.pushView(menu, new BookMenuDelegate(), WatchUi.SLIDE_LEFT);
    }

    //! Spis rozdziałów księgi: napisy "paczka;blok;wiersze;wiersze nagłówka;pierwszy tytuł".
    function chapters(book as Number) as Array<String> {
        return WatchUi.loadResource(Pages.BOOKS[book] as ResourceId) as Array<String>;
    }

    //! Tekst po czwartym średniku: pierwszy tytuł sekcji rozdziału.
    function heading(row as String) as String {
        for (var k = 0; k < 4; k++) {
            row = row.substring((row.find(";") as Number) + 1, row.length()) as String;
        }
        return row;
    }

    //! Rozdziały księgi albo, dla długich ksiąg, przedziały rozdziałów.
    function openBook(book as Number) as Void {
        var count = Books.CHAPTERS[book] as Number;
        if (count == 1) {
            openReader(book, 1, 0);
        } else if (count <= Pages.RANGE_FROM) {
            openChapters(book, 1, count);
        } else {
            var menu = new WatchUi.Menu2({:title => Books.ABBR[book] as String});
            for (var first = 1; first <= count; first += Pages.RANGE) {
                var last = first + Pages.RANGE - 1 < count ? first + Pages.RANGE - 1 : count;
                menu.addItem(new WatchUi.MenuItem((book == psalms() ? "Psalmy " : "Rozdziały ") + first + "–" + last,
                                                  null, RANGE + first, null));
            }
            WatchUi.pushView(menu, new ChapterMenuDelegate(book), WatchUi.SLIDE_LEFT);
        }
    }

    function openChapters(book as Number, first as Number, last as Number) as Void {
        var rows = chapters(book);
        var menu = new WatchUi.Menu2({:title => Books.ABBR[book] as String});
        var word = book == psalms() ? "Psalm " : "Rozdział ";
        for (var n = first; n <= last; n++) {
            var h = heading(rows[n - 1]);
            menu.addItem(new WatchUi.MenuItem(word + n, h.length() > 0 ? h : null, n, null));
        }
        WatchUi.pushView(menu, new ChapterMenuDelegate(book), WatchUi.SLIDE_LEFT);
    }

    //! Numer Księgi Psalmów w tym wariancie albo -1.
    function psalms() as Number {
        for (var b = 0; b < Books.ABBR.size(); b++) {
            if ((Books.ABBR[b] as String).equals("Ps")) {
                return b;
            }
        }
        return -1;
    }

    function openReader(book as Number, chapter as Number, scroll as Number) as Void {
        var view = new ReaderView(book, chapter, scroll);
        WatchUi.pushView(view, new ReaderDelegate(view), WatchUi.SLIDE_LEFT);
    }
}

class BookMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId() as Number;
        if (id == BookMenu.CONTINUE) {
            var position = Position.load();
            if (position != null) {
                BookMenu.openReader(position[0] as Number, position[1] as Number, position[2] as Number);
            }
        } else if (id >= BookMenu.GROUP) {
            BookMenu.openGroup(id - BookMenu.GROUP);
        } else {
            BookMenu.openBook(id);
        }
    }
}

class ChapterMenuDelegate extends WatchUi.Menu2InputDelegate {
    private var _book as Number;

    function initialize(book as Number) {
        Menu2InputDelegate.initialize();
        _book = book;
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId() as Number;
        if (id >= BookMenu.RANGE) {
            var first = id - BookMenu.RANGE;
            var count = Books.CHAPTERS[_book] as Number;
            var last = first + Pages.RANGE - 1 < count ? first + Pages.RANGE - 1 : count;
            BookMenu.openChapters(_book, first, last);
        } else {
            BookMenu.openReader(_book, id, 0);
        }
    }
}
