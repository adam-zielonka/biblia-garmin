import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Tekst czytania przewijany wiersz po wierszu.
//!
//! Wiersze są złamane już przy budowaniu (tools/build_data.py). Pierwsze
//! wiersze to nagłówek (tytuł i sygnatura): na początku stoi on u góry ekranu,
//! złamany na krótsze wiersze, które mieszczą się obok okienka. Tekst pod nim
//! ma pełną szerokość ekranu. U góry część wiersza chowa się pod obramowaniem
//! okienka, a na dole w ściętych rogach, ale każde naciśnięcie przesuwa tekst
//! o trzy wiersze, więc każdy wiersz przechodzi przez środek ekranu, gdzie
//! widać go w całości. Znak na początku wiersza wybiera styl: "^" tytuł
//! (biały na czarnym pasku, który łączy się z czarnym kołem okienka),
//! "@" refren (kreska z lewej), "~" wcięcie.
//!
//! Tekst jest zapisany w blokach po Pages.BLOCK_LINES wierszy, a bloki w
//! paczkach (zasobach JSON). W pamięci trzymamy tylko kilka bloków.
class ReaderView extends WatchUi.View {
    private const FG = Graphics.COLOR_BLACK;
    private const BG = Graphics.COLOR_WHITE;
    private const FONT = Graphics.FONT_TINY;
    private const SCREEN_W = 163;
    private const SCREEN_H = 156;

    private var _items as Array;     // czytania z jednej grupy
    private var _item as Number;
    private var _scroll as Number = 0;
    private var _blocks as Dictionary = {};   // numer bloku w czytaniu -> wiersze
    //! FONT_TINY z poprawionymi polskimi znakami (common/tools/make_font.py).
    private var _font as Graphics.FontType = WatchUi.loadResource(Rez.Fonts.Tekst) as WatchUi.FontResource;

    function initialize(items as Array, item as Number) {
        View.initialize();
        _items = items;
        _item = item;
    }

    private function lineCount() as Number {
        return (_items[_item] as Array)[4] as Number;
    }

    private function headerCount() as Number {
        return (_items[_item] as Array)[5] as Number;
    }

    //! y pierwszego wiersza tekstu pod nagłówkiem, przed przewinięciem.
    private function bodyTop() as Number {
        var top = Pages.HEADER_Y0 + headerCount() * Pages.LINE_H + Pages.HEADER_GAP;
        return top > Pages.TOP0 ? top : Pages.TOP0;
    }

    //! y wiersza i przed przewinięciem.
    private function lineY(i as Number) as Number {
        var h = headerCount();
        return i < h ? Pages.HEADER_Y0 + i * Pages.LINE_H : bodyTop() + (i - h) * Pages.LINE_H;
    }

    private function maxScroll() as Number {
        var end = lineY(lineCount() - 1) - Pages.END_Y;
        return end > 0 ? end : 0;
    }

    private function openItem(item as Number, atEnd as Boolean) as Void {
        _item = item;
        _blocks = {};
        _scroll = atEnd ? maxScroll() : 0;
    }

    function next() as Void {
        var max = maxScroll();
        if (_scroll < max) {
            _scroll = _scroll + Pages.STEP < max ? _scroll + Pages.STEP : max;
        } else if (_item + 1 < _items.size()) {
            openItem(_item + 1, false);
        } else {
            return;
        }
        WatchUi.requestUpdate();
    }

    function previous() as Void {
        if (_scroll > 0) {
            _scroll = _scroll > Pages.STEP ? _scroll - Pages.STEP : 0;
        } else if (_item > 0) {
            openItem(_item - 1, true);
        } else {
            return;
        }
        WatchUi.requestUpdate();
    }

    //! Wiersz czytania; blok wczytujemy z paczki przy pierwszym użyciu.
    private function line(i as Number) as String {
        var b = i / Pages.BLOCK_LINES;
        var lines = _blocks[b] as Array?;
        if (lines == null) {
            // Zostają tylko bloki sąsiadujące z nowym. Zwalniamy resztę przed
            // wczytaniem paczki, bo na zegarku zabrakło kiedyś na nią pamięci.
            var keys = _blocks.keys();
            for (var k = 0; k < keys.size(); k++) {
                var other = keys[k] as Number;
                if (other < b - 1 || other > b + 1) {
                    _blocks.remove(other);
                }
            }
            keys = null;
            lines = loadBlock(b);
            _blocks[b] = lines;
        }
        var j = i % Pages.BLOCK_LINES;
        return j < lines.size() ? lines[j] as String : "";
    }

    //! Liczba bloków w paczce c. Pages.CHUNK_BLOCKS to napis: kod znaku c minus 256.
    private function chunkBlocks(c as Number) as Number {
        return (Pages.CHUNK_BLOCKS.substring(c, c + 1) as String).toCharArray()[0].toNumber() - 256;
    }

    //! Czytanie może zaczynać się w jednej paczce, a kończyć w następnej.
    private function loadBlock(b as Number) as Array {
        var item = _items[_item] as Array;
        var c = item[2] as Number;
        var k = (item[3] as Number) + b;
        while (k >= chunkBlocks(c)) {
            k -= chunkBlocks(c);
            c += 1;
        }
        var text = (WatchUi.loadResource(Pages.CHUNKS[c] as ResourceId) as Array)[k] as String;
        var lines = [] as Array<String>;
        while (true) {
            var nl = text.find("\n");
            if (nl == null) {
                lines.add(text);
                break;
            }
            lines.add(text.substring(0, nl) as String);
            text = text.substring(nl + 1, text.length()) as String;
        }
        return lines;
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        dc.setColor(FG, BG);
        dc.clear();
        var n = lineCount();
        var h = headerCount();
        for (var i = 0; i < h && i < n; i++) {
            var y = lineY(i) - _scroll;
            if (y > -Pages.LINE_H && y < SCREEN_H) {
                drawLine(dc, y, i, line(i));
            }
        }
        var first = h + (_scroll - bodyTop()) / Pages.LINE_H - 1;
        if (first < h) {
            first = h;
        }
        for (var i = first; i < n; i++) {
            var y = lineY(i) - _scroll;
            if (y >= SCREEN_H) {
                break;
            }
            if (y > -Pages.LINE_H) {
                drawLine(dc, y, i, line(i));
            }
        }
        drawStatus(dc);
    }

    //! Okienko w prawym górnym rogu: numer czytania i postęp przewijania na
    //! czarnym kole. Koło ma rozmiar okienka (x 108..162, y 0..55), więc poza
    //! okienkiem nic nie wystaje, a przewijany tekst nie wchodzi pod napisy.
    private function drawStatus(dc as Graphics.Dc) as Void {
        dc.setColor(FG, FG);
        dc.fillCircle(135, 27, 28);
        dc.setColor(BG, Graphics.COLOR_TRANSPARENT);
        var max = maxScroll();
        var percent = max > 0 ? _scroll * 100 / max : 100;
        dc.drawText(135, 18, FONT, (_item + 1) + "/" + _items.size(),
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
        dc.drawText(135, 36, FONT, percent + "%",
                    Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    //! Wiersz i czytania narysowany na wysokości y. Wiersze nagłówka zaczynają się
    //! w Pages.HEADER_LEFT, bo u góry lewy róg ekranu jest ścięty.
    private function drawLine(dc as Graphics.Dc, y as Number, i as Number, text as String) as Void {
        if (text.length() == 0) {
            return;
        }
        var header = i < headerCount() && i < Pages.HEADER_LEFT.size();
        var left = header ? Pages.HEADER_LEFT[i] as Number : Pages.TEXT_LEFT;
        var x = left;
        var first = text.substring(0, 1) as String;
        var title = first.equals("^");
        var mark = first.equals("@");
        if (title || mark) {
            text = text.substring(1, text.length()) as String;
            first = text.substring(0, 1) as String;
        }
        if (first.equals("~")) {
            text = text.substring(1, text.length()) as String;
            x += Pages.INDENT;
        }
        if (title) {
            // Pasek przez całą szerokość: w ściętym rogu nie zostaje biały trójkąt,
            // a pod obramowaniem pasek łączy się z kołem okienka. Pasek pierwszego
            // wiersza sięga też w górę do krawędzi ekranu (przed przewinięciem).
            var top = i == 0 ? y + 3 - (Pages.HEADER_Y0 + 3) : y + 3;
            dc.setColor(FG, BG);
            dc.fillRectangle(0, top, SCREEN_W, y + 3 + Pages.LINE_H - top);
            dc.setColor(BG, Graphics.COLOR_TRANSPARENT);
        } else {
            dc.setColor(FG, Graphics.COLOR_TRANSPARENT);
        }
        if (mark) {
            dc.fillRectangle(left, y + 3, 2, Pages.LINE_H);   // kolejne wiersze łączą się w jedną kreskę
            x += Pages.BAR;
        }
        dc.drawText(x, y, _font, text, Graphics.TEXT_JUSTIFY_LEFT);
    }
}

class ReaderDelegate extends WatchUi.BehaviorDelegate {
    private var _view as ReaderView;

    function initialize(view as ReaderView) {
        BehaviorDelegate.initialize();
        _view = view;
    }

    function onNextPage() as Boolean {
        _view.next();
        return true;
    }

    function onPreviousPage() as Boolean {
        _view.previous();
        return true;
    }

    function onSelect() as Boolean {
        _view.next();
        return true;
    }
}
