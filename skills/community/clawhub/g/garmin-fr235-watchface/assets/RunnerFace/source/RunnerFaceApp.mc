using Toybox.Application;
using Toybox.WatchUi;

class RunnerFaceApp extends Application.AppBase {

    function initialize() {
        AppBase.initialize();
    }

    function onStart(state) {
    }

    function onStop(state) {
    }

    function getInitialView() {
        return [ new RunnerFaceView() ];
    }
}

function getApp() {
    return Application.getApp();
}
