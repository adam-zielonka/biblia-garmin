import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Podgląd na liście widżetów: miejsce, w którym skończyło się czytanie.
//! Obszar podglądu sięga pod obramowanie okienka w prawym górnym rogu, więc
//! tekst jest krótki i stoi po lewej stronie.
(:glance)
class BibliaGlance extends WatchUi.GlanceView {

    function initialize() {
        GlanceView.initialize();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var position = Position.load();
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(0, 0, Graphics.FONT_XTINY, Books.GLANCE[0] as String, Graphics.TEXT_JUSTIFY_LEFT);
        dc.drawText(0, 17, Graphics.FONT_XTINY, Books.GLANCE[1] as String, Graphics.TEXT_JUSTIFY_LEFT);
        var text = position != null ? Position.label(position) + " · " + position[3] + "%" : Books.SUMMARY;
        dc.drawText(0, 36, Graphics.FONT_XTINY, text, Graphics.TEXT_JUSTIFY_LEFT);
    }
}
