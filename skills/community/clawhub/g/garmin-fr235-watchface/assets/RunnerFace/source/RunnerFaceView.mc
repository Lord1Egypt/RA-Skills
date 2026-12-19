using Toybox.Application;
using Toybox.Graphics;
using Toybox.System;
using Toybox.Time;
using Toybox.WatchUi;
using Toybox.Math;

// RUN235 - analog watch face for Forerunner 235 (CIQ 1.4)
// Design A-final: spade hands (slim at pivot, wide skewed tip). White SOLID hour hand,
// orange skeleton (slotted) minute hand. Two-tier ticks, three-layer arbor,
// calendar + battery ratio. No steps, no heart.

class RunnerFaceView extends WatchUi.WatchFace {

    function initialize() {
        WatchFace.initialize();
    }

    function pad(n) {
        if (n < 10) {
            return "0" + n.toString();
        }
        return n.toString();
    }

    // Rotate a point around the center. angle 0 = 12 o'clock, grows clockwise.
    function rot(cx, cy, px, py, c, s) {
        var rx = (cx + px * c - py * s).toNumber();
        var ry = (cy + px * s + py * c).toNumber();
        return [rx, ry];
    }

    // Spade hand: slim at the pivot, widening toward the tip, angled (skewed)
    // flat end, with a short counterweight tail. Both hands use this shape;
    // only size and color differ. skew>0 tilts the tip edge for a shovel look.
    function spadeHand(cx, cy, angle, length, tail, wTip, wNeck, tw, skew) {
        var c = Math.cos(angle);
        var s = Math.sin(angle);
        var wt = wTip / 2.0;
        var wn = wNeck / 2.0;
        var t = tw / 2.0;
        var neckY = -length * 0.18;
        var base = tail * 0.40;
        var tipR = -length + skew;
        return [
            rot(cx, cy, -wt, -length, c, s),
            rot(cx, cy, wt, tipR, c, s),
            rot(cx, cy, wn, neckY, c, s),
            rot(cx, cy, t, base, c, s),
            rot(cx, cy, t, tail, c, s),
            rot(cx, cy, -t, tail, c, s),
            rot(cx, cy, -t, base, c, s),
            rot(cx, cy, -wn, neckY, c, s)
        ];
    }

    // Central slot drawn in black to fake the skeleton (hollow) look.
    function slotPoly(cx, cy, angle, length, tail, sw) {
        var c = Math.cos(angle);
        var s = Math.sin(angle);
        var hw = sw / 2.0;
        var top = -length * 0.80;
        var bot = tail * 0.30;
        return [
            rot(cx, cy, -hw, top, c, s),
            rot(cx, cy, hw, top, c, s),
            rot(cx, cy, hw, bot, c, s),
            rot(cx, cy, -hw, bot, c, s)
        ];
    }

    // A bold radial tick as a thin quad (CIQ 1.4 drawLine has no width control).
    function tick(cx, cy, angle, r1, r2, width) {
        var c = Math.cos(angle);
        var s = Math.sin(angle);
        var hw = width / 2.0;
        return [
            rot(cx, cy, -hw, -r1, c, s),
            rot(cx, cy, hw, -r1, c, s),
            rot(cx, cy, hw, -r2, c, s),
            rot(cx, cy, -hw, -r2, c, s)
        ];
    }

    function onShow() {
        WatchUi.requestUpdate();
    }

    function onUpdate(dc) {
        var w = dc.getWidth();
        var h = dc.getHeight();
        var cx = w / 2;
        var cy = h / 2;

        // Black background
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_BLACK);
        dc.clear();

        // Outer ring: 60 fine minute ticks (1 px)
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < 60; i++) {
            var a = i * Math.PI / 30.0;
            var x1 = (cx + 80 * Math.sin(a)).toNumber();
            var y1 = (cy - 80 * Math.cos(a)).toNumber();
            var x2 = (cx + 86 * Math.sin(a)).toNumber();
            var y2 = (cy - 86 * Math.cos(a)).toNumber();
            dc.drawLine(x1, y1, x2, y2);
        }

        // Inner ring: 12 bold hour ticks (3 px)
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        for (var i = 0; i < 12; i++) {
            var a = i * Math.PI / 6.0;
            dc.fillPolygon(tick(cx, cy, a, 70, 80, 3));
        }

        // Divider line above the info block
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawLine(cx - 34, 108, cx + 34, 108);

        // Time hands
        var clock = System.getClockTime();
        var hourAngle = ((clock.hour % 12) * 60 + clock.min) / 720.0 * Math.PI * 2;
        var minuteAngle = clock.min / 60.0 * Math.PI * 2;

        // Minute hand: orange, long, spade shape (slim at pivot, wide skewed
        // tip), skeleton slot kept. spadeHand(cx,cy,angle,len,tail,wTip,wNeck,tailW,skew)
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon(spadeHand(cx, cy, minuteAngle, 64, 13, 10, 3.5, 8, 5));
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon(slotPoly(cx, cy, minuteAngle, 64, 13, 2.2));

        // Hour hand: white, short, spade shape, SOLID (no slot overlay)
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.fillPolygon(spadeHand(cx, cy, hourAngle, 44, 10, 11, 4, 9, 5));

        // Three-layer center arbor
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, 7);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, 4);
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillCircle(cx, cy, 2);

        // Calendar: English weekday abbreviation and YYYY-MM-DD.
        // FORMAT_SHORT day_of_week is a number 1..7 (1=Sun ... 7=Sat) and is
        // language-independent, unlike the localized string from FORMAT_LONG.
        var short = Time.Gregorian.info(Time.now(), Time.FORMAT_SHORT);
        var dowText = "SUN";
        if (short.day_of_week == 2) {
            dowText = "MON";
        } else if (short.day_of_week == 3) {
            dowText = "TUE";
        } else if (short.day_of_week == 4) {
            dowText = "WED";
        } else if (short.day_of_week == 5) {
            dowText = "THU";
        } else if (short.day_of_week == 6) {
            dowText = "FRI";
        } else if (short.day_of_week == 7) {
            dowText = "SAT";
        }
        var dateText = short.year.toString() + "-" + pad(short.month) + "-" + pad(short.day);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 112, Graphics.FONT_TINY, dowText, Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 127, Graphics.FONT_TINY, dateText, Graphics.TEXT_JUSTIFY_CENTER);

        // Battery ratio: percentage (no "BAT") and a bar
        var battery = System.getSystemStats().battery;
        var pct = battery.toNumber();
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(cx, 143, Graphics.FONT_TINY, pct.toString() + "%", Graphics.TEXT_JUSTIFY_CENTER);
        var barW = 66;
        var barH = 5;
        var barX = cx - barW / 2;
        var barY = 160;
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(barX, barY, barW, barH);
        dc.setColor(Graphics.COLOR_ORANGE, Graphics.COLOR_TRANSPARENT);
        dc.fillRectangle(barX, barY, barW * pct / 100, barH);
    }

    function onHide() {
    }

    function onExitSleep() {
        WatchUi.requestUpdate();
    }

    function onEnterSleep() {
    }
}
