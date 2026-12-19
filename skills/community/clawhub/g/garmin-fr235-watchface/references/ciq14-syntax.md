# Monkey C / CIQ 1.4 syntax notes (learned the hard way)

FR235 is API level 1.4. The compiler accepts old-style Monkey C syntax only.
Modern docs and high-API examples use constructs that FAIL to compile here.

## Confirmed working

- Resources: `manifest.xml` (`iq:manifest version="3"`, `minApiLevel="1.4.0"`,
  `<iq:product id="fr235"/>`, `type="watchface"`), `monkey.jungle` with a single
  line `project.manifest = manifest.xml`, strings/drawables XML in `resources/`.
- Imports at top: `using Toybox.Graphics; using Toybox.System; using Toybox.Time;`
  `using Toybox.WatchUi; using Toybox.ActivityMonitor;` (Math via `using Toybox.Math;`
  is available for `Math.cos/sin/PI`).
- Date: `Time.Gregorian.info(Time.now(), Time.FORMAT_SHORT)` → fields
  `info.year`, `info.month`, `info.day`. `FORMAT_SHORT` → `info.day_of_week`
  is a Number 1..7 (1=Sun, 7=Sat). Map it to "SUN".."SAT" yourself for a
  language-independent English weekday. Do NOT use `FORMAT_LONG.day_of_week`
  for English — in zh locale it returns a localized string such as "周三".
- Colors: `Graphics.COLOR_BLACK/WHITE/ORANGE/LT_GRAY/DK_GRAY/TRANSPARENT/RED`.
- Battery: `System.getSystemStats().battery` (Float) → `.toNumber()` for %.
- Drawing: `dc.fillRectangle`, `dc.drawLine`, `dc.fillPolygon`, `dc.drawText`,
  `dc.fillCircle`. Fonts: `FONT_LARGE/MEDIUM/SMALL/TINY`.
- Text alignment: `Graphics.TEXT_JUSTIFY_CENTER/LEFT/RIGHT`.
- Watch face class extends `WatchUi.WatchFace`; App extends `Application.AppBase`
  with `getInitialView()` returning `[ new MyView() ]`.
- Lifecycle hooks: `onShow`, `onUpdate(dc)`, `onHide`, `onExitSleep`,
  `onEnterSleep`. Call `WatchUi.requestUpdate()` in onShow/onExitSleep.

## Confirmed failures and fixes

- `info.mon` → use `info.month`.
- Weekday showed "周三" (Chinese) when read from `FORMAT_LONG.day_of_week`
  string and sliced — switch to `FORMAT_SHORT.day_of_week` Number and map to
  English "SUN".."SAT" yourself.
- `Graphics.COLOR_LIGHT_GRAY` → use `Graphics.COLOR_LT_GRAY`.
- `new Array[4]` → `Cannot resolve type 'Array'`. Build fixed-size arrays with
  literals instead: `var pts = [[x1,y1],[x2,y2],...]`; fill via literal math,
  not a typed `new Array[n]` allocation.
- The SDK's `samples/Analog/AnalogView.mc` uses modern type annotations
  (`as Dc`, `as Void`, `private var`, `import Toybox.*`, `BufferedBitmap`,
  `onPartialUpdate`) — do NOT copy it wholesale into a CIQ 1.4 project. Use it
  only as a math reference (hand-polygon rotation) and rewrite in old syntax.
- `dc.getX()/getY()` used as local var names collided in one draft; prefer
  descriptive names (`w`, `h`, `cx`) to avoid shadowing confusion.

## Analog hand math (working pattern)

Angle 0 = 12 o'clock, clockwise positive, in radians:
- hourAngle   = ((hour % 12) * 60 + min) / 720.0 * Math.PI * 2
- minuteAngle = min / 60.0 * Math.PI * 2

Rotate a point by (cos, sin), then center it:
- rx = cx + x*cos - y*sin ; ry = cy + x*sin + y*cos ; use `.toNumber()`.

Final hand shape is a "spade": slim at the pivot, widening toward the tip,
with an angled (skewed) flat end and a short counterweight tail. Define 8
vertices in unrotated space (y negative = toward tip):
- tip-left  (-wTip/2, -length)
- tip-right ( wTip/2, -length + skew)   ; skew>0 tilts the tip into a shovel edge
- neck-right( wNeck/2, -length*0.18)   ; narrow waist near the pivot
- tail base (±tailW/2,  tail*0.40), tail end (±tailW/2, tail)
Fill with `dc.fillPolygon(pts)`. Final sizes: minute len64 tail13 wTip10 wNeck3.5
tailW8 skew5; hour len44 tail10 wTip11 wNeck4 tailW9 skew5.

Skeleton (hollow) look on the minute hand: after filling orange, overlay a
BLACK 4-point slot quad (`slotPoly`: x=±sw/2, from y=-length*0.80 to
y=tail*0.30, sw≈2.2). There is no real cutout in CIQ 1.4 — the black overlay
fakes it. Hour hand is solid white (no overlay).

## Layout that fits FR235 (215x180)

Center is (107,90), screen is a semi-round 215x180. Final design:
- Two tick tiers: 60 fine 1px minute ticks at radius 80→86 (DK_GRAY), plus
  12 bold 3px hour ticks at radius 70→80 (LT_GRAY). No 12/3/9 number labels.
- Divider line at y=108 (cx-34 → cx+34).
- Information stack below center: English weekday ~y112, date ~y127,
  battery "NN%" (no "BAT" text) ~y143, battery bar ~y160 (width 66, height 5).
  Keep text FONT_TINY so it stays in the flat bottom band of the semi-round screen.
- Three-layer center arbor: orange r7, white r4, orange r2.
