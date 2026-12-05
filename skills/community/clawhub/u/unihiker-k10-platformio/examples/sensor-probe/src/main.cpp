#include "unihiker_k10.h"

UNIHIKER_K10 k10;
AHT20 aht20;

static void line(int n, const String &s) {
  k10.canvas->canvasText(s, 8, 8 + n * 26, 0x0000FF, Canvas::eCNAndENFont16, 0, false);
}

void setup() {
  k10.begin();
  k10.initScreen(2);
  k10.creatCanvas();
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last >= 600) {
    last = millis();
    k10.canvas->canvasClear();
    line(0, "T=" + String(aht20.getData(AHT20::eAHT20TempC), 1));
    line(1, "H=" + String(aht20.getData(AHT20::eAHT20HumiRH), 0));
    line(2, "L=" + String(k10.readALS()));
    line(3, "X=" + String(k10.getAccelerometerX()));
    line(4, "Y=" + String(k10.getAccelerometerY()));
    line(5, "Z=" + String(k10.getAccelerometerZ()));
    line(6, "LEFT=" + String(k10.isGesture(TiltLeft)));
    line(7, "RIGHT=" + String(k10.isGesture(TiltRight)));
    line(8, "SHAKE=" + String(k10.isGesture(Shake)));
    k10.canvas->updateCanvas();
  }
  delay(10);
}
