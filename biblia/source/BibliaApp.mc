import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

//! Nowy albo Stary Testament (Biblia Tysiąclecia) do czytania na zegarku.
//! Tekst jest zapisany w samej aplikacji, więc zegarek nie potrzebuje
//! połączenia z telefonem. Wariant (księgi, napisy) wybiera plik jungle.
(:glance)
class BibliaApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        return BookMenu.create();
    }

    function getGlanceView() as [WatchUi.GlanceView] or [WatchUi.GlanceView, WatchUi.GlanceViewDelegate] or Null {
        return [new BibliaGlance()];
    }
}
