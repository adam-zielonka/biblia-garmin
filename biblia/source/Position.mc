import Toybox.Application;
import Toybox.Lang;

//! Miejsce, w którym skończyło się czytanie: [księga, rozdział, przewinięcie, procent].
(:glance)
module Position {
    const KEY = "pozycja";

    function load() as Array? {
        var value = Application.Storage.getValue(KEY);
        return value instanceof Array && (value as Array).size() == 4 ? value as Array : null;
    }

    function save(book as Number, chapter as Number, scroll as Number, percent as Number) as Void {
        Application.Storage.setValue(KEY, [book, chapter, scroll, percent]);
    }

    //! Np. "Mt 5".
    function label(position as Array) as String {
        return (Books.ABBR[position[0] as Number] as String) + " " + position[1];
    }
}
