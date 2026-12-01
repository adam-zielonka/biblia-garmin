import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

//! Czytania mszalne na każdy dzień. Teksty są zapisane w aplikacji, więc
//! zegarek nie potrzebuje połączenia z telefonem.
(:glance)
class CzytaniaApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() as [WatchUi.Views] or [WatchUi.Views, WatchUi.InputDelegates] {
        return DayMenu.create(Days.today());
    }

    function getGlanceView() as [WatchUi.GlanceView] or [WatchUi.GlanceView, WatchUi.GlanceViewDelegate] or Null {
        return [new CzytaniaGlance()];
    }
}
