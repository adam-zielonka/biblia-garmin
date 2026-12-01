import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

//! Podgląd na liście widżetów: nazwa dzisiejszego dnia liturgicznego.
(:glance)
class CzytaniaGlance extends WatchUi.GlanceView {

    function initialize() {
        GlanceView.initialize();
    }

    //! Nazwy w zasobie są już złamane na dwa wiersze i skrócone (tools/build_data.py),
    //! bo obszar podglądu sięga pod obramowanie okienka w prawym górnym rogu.
    function onUpdate(dc as Graphics.Dc) as Void {
        var name = Days.name(Days.today());
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(0, 0, Graphics.FONT_XTINY, "CZYTANIA", Graphics.TEXT_JUSTIFY_LEFT);
        dc.drawText(0, 17, Graphics.FONT_XTINY, name != null ? name : "Brak czytań\nna dziś",
                    Graphics.TEXT_JUSTIFY_LEFT);
    }
}
