import Toybox.Lang;
import Toybox.WatchUi;

//! Menu ksiąg i rozdziałów.
//!
//! Na górze "Kontynuuj" (jeśli coś już czytano), potem grupy ksiąg (Ewangelie,
//! Listy św. Pawła…, Pięcioksiąg, Prorockie…); grupa z jedną księgą to od razu
//! ta księga. Nazwy ksiąg są krótkie (jeden wiersz), żeby systemowe menu
//! pokazywało je jednakowo. Po wybraniu księgi lista rozdziałów z pierwszym
//! tytułem sekcji jako podpisem.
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
        for (var g = 0; g < Pages.GROUPS.size(); g++) {
            var group = Pages.GROUPS[g] as Array;      // [nazwa, podpis, pierwsza księga, ostatnia]
            var first = group[2] as Number;
            var id = first == (group[3] as Number) ? first : GROUP + g;
            menu.addItem(new WatchUi.MenuItem(group[0] as String, group[1] as String, id, null));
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
        addBooks(menu, group[2] as Number, group[3] as Number);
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
        if ((Books.CHAPTERS[book] as Number) == 1) {
            openReader(book, 1, 0);
        } else {
            var view = bookMenu(book);
            WatchUi.pushView(view[0], view[1], WatchUi.SLIDE_LEFT);
        }
    }

    function bookMenu(book as Number) as [WatchUi.Menu2, ChapterMenuDelegate] {
        var count = Books.CHAPTERS[book] as Number;
        if (count <= Pages.RANGE_FROM) {
            return chapterMenu(book, 1, count);
        }
        var menu = new WatchUi.Menu2({:title => Books.ABBR[book] as String});
        for (var first = 1; first <= count; first += Pages.RANGE) {
            var last = first + Pages.RANGE - 1 < count ? first + Pages.RANGE - 1 : count;
            menu.addItem(new WatchUi.MenuItem((book == psalms() ? "Psalmy " : "Rozdziały ") + first + "–" + last,
                                              null, RANGE + first, null));
        }
        return [menu, new ChapterMenuDelegate(book)];
    }

    function chapterMenu(book as Number, first as Number, last as Number) as [WatchUi.Menu2, ChapterMenuDelegate] {
        var rows = chapters(book);
        var menu = new WatchUi.Menu2({:title => Books.ABBR[book] as String});
        var word = book == psalms() ? "Psalm " : "Rozdział ";
        for (var n = first; n <= last; n++) {
            var h = heading(rows[n - 1]);
            menu.addItem(new WatchUi.MenuItem(word + n, h.length() > 0 ? h : null, n, null));
        }
        return [menu, new ChapterMenuDelegate(book)];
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
            var view = BookMenu.chapterMenu(_book, first, last);
            WatchUi.pushView(view[0], view[1], WatchUi.SLIDE_LEFT);
        } else {
            BookMenu.openReader(_book, id, 0);
        }
    }
}
