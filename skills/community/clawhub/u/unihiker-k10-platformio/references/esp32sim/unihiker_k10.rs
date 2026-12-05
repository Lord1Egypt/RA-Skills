//! UNIHIKER K10 (DFRobot UNIHIKER, ESP32-S3, 8 MB PSRAM, 16 MB flash):
//!   - 2.8" 240×320 TFT, TFT_eSPI `ILI9341_DRIVER` over SPI: SCLK 12, MOSI 21, CS 14, DC 13
//!   - buttons, backlight and amp enable behind an I2C GPIO expander (XL9535QF24 at 0x20,
//!     PCA9555/TCA9555-compatible register map) —
//!     `digital_read()` in the K10 library addresses the expander, never a pad
//!   - AHT20 (0x38), LTR303ALS (0x29) and SC7A20H (0x19) are modelled at register level;
//!     their readings come from K10_SIM_* environment variables so the CLI can inject them.
use std::sync::{Arc, Mutex};

use esp_periph::i2c::I2cDevice;
use esp_soc::board::BoardModel;
use esp_soc::devices::{Aht20, DcsPanel, AHT20_ADDRESS};

#[allow(dead_code)]
const PIN_TFT_SCLK: u8 = 12;
#[allow(dead_code)]
const PIN_TFT_MOSI: u8 = 21;
#[allow(dead_code)]
const PIN_TFT_CS: u8 = 14;
const PIN_TFT_DC: u8 = 13;
/// Pads a script's `press btnA` / `press btnB` acts on. The K10 has no pad to press, so the
/// board watches these two lines and moves the expander's input bits instead.
const PIN_BTN_A: u8 = 5;
const PIN_BTN_B: u8 = 11;
const EXPANDER_ADDR: u8 = 0x20;
const LTR303_ADDR: u8 = 0x29;
const SC7A20H_ADDR: u8 = 0x19;

/// Keys as the K10 library's `digital_read()` sees them: eP5_KeyA = enum 12 (port 1 bit 4),
/// eP11_KeyB = enum 2 (port 0 bit 2). Keeping the two bits apart makes `press btnA` and
/// `press btnB` independent; the old model cleared both ports for either button.
const KEYA_PORT: usize = 1;
const KEYA_BIT: u8 = 4;
const KEYB_PORT: usize = 0;
const KEYB_BIT: u8 = 2;

fn env_u32(name: &str, default: u32) -> u32 {
    std::env::var(name).ok().and_then(|v| v.trim().parse().ok()).unwrap_or(default)
}

fn env_f32(name: &str, default: f32) -> f32 {
    std::env::var(name).ok().and_then(|v| v.trim().parse().ok()).unwrap_or(default)
}

/// Shared sensor state: `i2c_devices()` is called again after every reset, so the injected
/// values live on the board rather than inside a disposable I2C device.
#[derive(Clone, Copy)]
struct Reading {
    lux: u32,
    temp: f32,
    humidity: f32,
    accel: [i16; 3],
    gesture: u8,
}

#[derive(Clone)]
pub struct Sensors(Arc<Mutex<Reading>>);

impl Sensors {
    fn new() -> Self {
        let mut r = Reading {
            lux: env_u32("K10_SIM_LIGHT", 500),
            temp: env_f32("K10_SIM_TEMP", 25.0),
            humidity: env_f32("K10_SIM_HUMIDITY", 50.0),
            accel: [0, 0, 1024],
            gesture: 0,
        };
        // The gesture bits are the ones UNIHIKER_K10::isGesture() checks in SC7A20H reg 0x35.
        let tilt = std::env::var("K10_SIM_TILT").unwrap_or_default();
        let (g, a) = match tilt.trim().to_ascii_lowercase().as_str() {
            "left" | "tiltleft" => (0x41, [-1024, 0, 0]),
            "right" | "tiltright" => (0x42, [1024, 0, 0]),
            "forward" | "tiltforward" => (0x44, [0, -1024, 0]),
            "back" | "tiltback" => (0x48, [0, 1024, 0]),
            "screen-up" | "up" => (0x60, [0, 0, 1024]),
            "screen-down" | "down" => (0x50, [0, 0, -1024]),
            _ => (0, r.accel),
        };
        r.gesture = g;
        r.accel = a;
        if let Ok(v) = std::env::var("K10_SIM_ACCEL") {
            let parts: Vec<Option<i16>> = v.split(',').map(|p| p.trim().parse().ok()).collect();
            if parts.len() == 3 && parts.iter().all(Option::is_some) {
                r.accel = [parts[0].unwrap(), parts[1].unwrap(), parts[2].unwrap()];
            }
        }
        // A shake is a single pulse; the library treats any non-zero, unmatched 0x35 as Shake.
        let shake = std::env::var("K10_SIM_SHAKE").unwrap_or_default();
        if matches!(shake.trim().to_ascii_lowercase().as_str(), "1" | "true" | "yes" | "on") {
            r.gesture = 0x01;
        }
        Self(Arc::new(Mutex::new(r)))
    }
}

/// Shared expander input state: the two 8-bit ports, all ones = nothing pressed.
#[derive(Clone)]
pub struct Expander(Arc<Mutex<[u8; 2]>>);

impl Expander {
    fn new() -> Self { Expander(Arc::new(Mutex::new([0xff, 0xff]))) }
    fn press(&self, pad: u8, down: bool) {
        let mut p = self.0.lock().expect("expander mutex");
        let (port, bit) = if pad == PIN_BTN_A {
            (KEYA_PORT, KEYA_BIT)
        } else if pad == PIN_BTN_B {
            (KEYB_PORT, KEYB_BIT)
        } else {
            return;
        };
        p[port] = if down { p[port] & !(1 << bit) } else { p[port] | (1 << bit) };
    }
}

struct K10Expander { state: Expander, regs: [u8; 8], ptr: u8, first: bool }

impl I2cDevice for K10Expander {
    fn start(&mut self, read: bool) -> bool { if !read { self.first = true; } true }
    fn write(&mut self, b: u8) -> bool {
        if self.first { self.ptr = b; self.first = false; } else { self.regs[self.ptr as usize & 7] = b; self.ptr = self.ptr.wrapping_add(1); }
        true
    }
    fn read(&mut self) -> u8 {
        let ports = *self.state.0.lock().expect("expander mutex");
        let v = match self.ptr & 7 { 0 => ports[0], 1 => ports[1], i => self.regs[i as usize] };
        self.ptr = self.ptr.wrapping_add(1);
        v
    }
}

/// LTR-303ALS-01: the K10 library writes 0x80=0x01 and 0x85=0x03, then reads four bytes from
/// 0x88 (CH1 low/high, CH0 low/high). It derives lux as 1.7743*CH0 + 1.1059*CH1 on the
/// first branch, which is the only branch reached when CH1 is zero. Feeding all light into
/// CH0 therefore makes `readALS()` report the injected lux.
fn light_counts(lux: u32) -> (u16, u16) {
    if lux == 0 {
        (0, 1) // avoid the library's integer 0/0 when no light is injected
    } else {
        (((lux as f32 / 1.7743).round() as u32).clamp(1, 65535) as u16, 0)
    }
}

struct Ltr303 { state: Sensors, regs: [u8; 0x90], ptr: u8, first: bool }

impl Ltr303 {
    fn new(state: Sensors) -> Self {
        let mut regs = [0u8; 0x90];
        regs[0x80] = 0x01;
        regs[0x85] = 0x03;
        regs[0x8c] = 0x08; // new data ready
        Self { state, regs, ptr: 0, first: true }
    }
}

impl I2cDevice for Ltr303 {
    fn start(&mut self, read: bool) -> bool { if !read { self.first = true; } true }
    fn write(&mut self, b: u8) -> bool {
        // This part's registers live at 0x80..0x8f, so the high bit is part of the address
        // here (unlike the SC7A20's 0x80 auto-increment flag). Do not strip it.
        if self.first {
            self.ptr = b;
            self.first = false;
        } else {
            let p = self.ptr as usize;
            if p < self.regs.len() { self.regs[p] = b; }
            self.ptr = self.ptr.wrapping_add(1);
        }
        true
    }
    fn read(&mut self) -> u8 {
        let r = self.state.0.lock().expect("sensor mutex");
        let (ch0, ch1) = light_counts(r.lux);
        self.regs[0x88] = ch1 as u8;
        self.regs[0x89] = (ch1 >> 8) as u8;
        self.regs[0x8a] = ch0 as u8;
        self.regs[0x8b] = (ch0 >> 8) as u8;
        let v = self.regs.get(self.ptr as usize).copied().unwrap_or(0);
        self.ptr = self.ptr.wrapping_add(1);
        v
    }
}

/// SC7A20H: init uses read-modify-write on 0x21/0x24/0x25, and the 100 ms task checks
/// status 0x27 low nibble == 0x0f before reading 0xa8 (auto-increment from 0x28) for six
/// bytes. Each axis is a left-aligned 12-bit signed count, exactly as the library decodes it.
struct Sc7a20 { state: Sensors, regs: [u8; 0x40], ptr: u8, first: bool }

impl Sc7a20 {
    fn new(state: Sensors) -> Self {
        let mut regs = [0u8; 0x40];
        regs[0x27] = 0x0f; // data ready, matching the library's gate
        regs[0x20] = 0x27; // ODR 10 Hz, all axes on, as initSC7A20H() leaves it
        Self { state, regs, ptr: 0, first: true }
    }
}

impl I2cDevice for Sc7a20 {
    fn start(&mut self, read: bool) -> bool { if !read { self.first = true; } true }
    fn write(&mut self, b: u8) -> bool {
        if self.first {
            self.ptr = b & 0x7f;
            self.first = false;
        } else {
            let p = (self.ptr & 0x7f) as usize;
            if p < self.regs.len() { self.regs[p] = b; }
            self.ptr = self.ptr.wrapping_add(1);
        }
        true
    }
    fn read(&mut self) -> u8 {
        let r = self.state.0.lock().expect("sensor mutex");
        for (i, &v) in r.accel.iter().enumerate() {
            let raw = ((v as u16) << 4) & 0xfff0;
            self.regs[0x28 + i * 2] = raw as u8;
            self.regs[0x29 + i * 2] = (raw >> 8) as u8;
        }
        self.regs[0x35] = r.gesture;
        let v = self.regs.get((self.ptr & 0x7f) as usize).copied().unwrap_or(0);
        self.ptr = self.ptr.wrapping_add(1);
        v
    }
}

/// What the glass shows: the controller's RAM undone from MADCTL, so the app's own
/// coordinates come back (portrait 240×320, or 320×240 when MV is set).
pub fn frame(p: &DcsPanel) -> Vec<u16> {
    let mv = p.madctl & 0x20 != 0;
    let (w, h) = if mv { (p.rows, p.cols) } else { (p.cols, p.rows) };
    let mut out = vec![0u16; w * h];
    for pr in 0..p.rows {
        for pc in 0..p.cols {
            let mut c = pc;
            let mut r = pr;
            if p.madctl & 0x40 != 0 { c = p.cols - 1 - c; }
            if p.madctl & 0x80 != 0 { r = p.rows - 1 - r; }
            let (x, y) = if mv { (r, c) } else { (c, r) };
            let mut px = p.gram[pr * p.cols + pc];
            if p.inverted { px = !px; }
            out[y * w + x] = px;
        }
    }
    out
}

pub struct UnihikerK10 {
    pub tft: DcsPanel,
    pub expander: Expander,
    pub sensors: Sensors,
    gpio_events: u64,
}

impl Default for UnihikerK10 { fn default() -> Self { Self::new() } }

impl UnihikerK10 {
    pub fn new() -> Self {
        UnihikerK10 {
            tft: DcsPanel::new(240, 320),
            expander: Expander::new(),
            sensors: Sensors::new(),
            gpio_events: 0,
        }
    }
}

impl BoardModel for UnihikerK10 {
    fn name(&self) -> &'static str { "unihiker-k10" }

    fn gpio_changes(&mut self, changes: &[(u8, bool)]) {
        for &(pin, level) in changes {
            self.gpio_events += 1;
            if pin == PIN_TFT_DC { self.tft.dc = level; }
            if pin == PIN_BTN_A || pin == PIN_BTN_B { self.expander.press(pin, !level); }
        }
    }

    fn gpio_events(&self) -> u64 { self.gpio_events }

    /// Hardware SPI to the panel: the SoC delivers the bytes, DC comes from the pins.
    fn spi_tx(&mut self, _host: u8, data: &[u8]) {
        for &b in data { self.tft.byte(b); }
    }

    fn i2c_devices(&mut self) -> Vec<(u8, u8, Box<dyn I2cDevice>)> {
        let mut dev = K10Expander {
            state: self.expander.clone(),
            regs: [0; 8],
            ptr: 0,
            first: true,
        };
        dev.regs[6] = 0xff; // every pin an input, as after the driver's init
        dev.regs[7] = 0xff;

        let r = *self.sensors.0.lock().expect("sensor mutex");
        let mut aht = Aht20::new();
        aht.set_reading(r.temp, r.humidity);

        vec![
            (0, EXPANDER_ADDR, Box::new(dev) as Box<dyn I2cDevice>),
            (0, LTR303_ADDR, Box::new(Ltr303::new(self.sensors.clone())) as Box<dyn I2cDevice>),
            (0, AHT20_ADDRESS, Box::new(aht) as Box<dyn I2cDevice>),
            (0, SC7A20H_ADDR, Box::new(Sc7a20::new(self.sensors.clone())) as Box<dyn I2cDevice>),
        ]
    }

    fn display(&self) -> Option<(u32, u32, Vec<u16>, u64)> {
        let mv = self.tft.madctl & 0x20 != 0;
        let (w, h) = if mv { (320, 240) } else { (240, 320) };
        Some((w, h, frame(&self.tft), self.tft.pixels_written))
    }
    fn display_version(&self) -> u64 { self.tft.pixels_written }
    fn display_quiet_push(&self) -> bool { true }
    fn display_frames(&self) -> u64 { self.tft.frames }
    fn gram(&self) -> Option<(Vec<u16>, usize, usize)> { Some((self.tft.gram.clone(), self.tft.cols, self.tft.rows)) }

    fn named_pin(&self, name: &str) -> Option<u8> {
        match name { "btnA" | "a" => Some(PIN_BTN_A), "btnB" | "b" => Some(PIN_BTN_B), _ => None }
    }

    /// The expander's inputs idle high: without this an undriven pad reads low and the firmware
    /// sees both buttons held down from the first instruction.
    fn input_levels(&self) -> Vec<(u8, bool)> {
        vec![(PIN_BTN_A, true), (PIN_BTN_B, true)]
    }

    /// `press btnA 200` in a script drives pad 5: move only KeyA's expander input bit.
    fn gpio_input(&mut self, pin: u8, level: bool) {
        if pin == PIN_BTN_A || pin == PIN_BTN_B { self.expander.press(pin, !level); }
    }

    fn report(&self) -> String {
        let t = &self.tft;
        let r = *self.sensors.0.lock().expect("sensor mutex");
        format!("[emu] k10 tft: {} RAMWR, {} pixels, madctl={:#x} colmod={:#x} inverted={} on={} bbox={:?} top colours {:x?}; gpio events {}; light={} lux temp={:.1}C humidity={:.0}%RH accel=({},{},{}) gesture={:#04x}",
                t.frames, t.pixels_written, t.madctl, t.colmod, t.inverted, t.on, t.bbox(), t.histogram(5), self.gpio_events,
                r.lux, r.temp, r.humidity, r.accel[0], r.accel[1], r.accel[2], r.gesture)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn reading(lux: u32, gesture: u8, accel: [i16; 3]) -> Sensors {
        Sensors(Arc::new(Mutex::new(Reading {
            lux,
            temp: 25.0,
            humidity: 50.0,
            accel,
            gesture,
        })))
    }

    #[test]
    fn ltr303_returns_the_injected_lux_in_ch0() {
        let mut d = Ltr303::new(reading(500, 0, [0, 0, 1024]));
        d.start(false);
        d.write(0x88);
        d.start(true);
        let b: Vec<u8> = (0..4).map(|_| d.read()).collect();
        let ch1 = (b[1] as u16) << 8 | b[0] as u16;
        let ch0 = (b[3] as u16) << 8 | b[2] as u16;
        assert_eq!((ch0, ch1), (282, 0)); // 282 * 1.7743 = 500.35 -> readALS() 500
    }

    #[test]
    fn sc7a20_reports_status_axes_and_gesture() {
        let mut d = Sc7a20::new(reading(500, 0x41, [-1024, 0, 0]));
        d.start(false);
        d.write(0x27);
        d.start(true);
        assert_eq!(d.read(), 0x0f);
        d.start(false);
        d.write(0xa8); // auto-increment | OUT_X_L
        d.start(true);
        let b: Vec<u8> = (0..6).map(|_| d.read()).collect();
        let x = (((b[1] as u16) << 8 | b[0] as u16) >> 4) as i16;
        assert_eq!(x.wrapping_sub(4096), -1024);
        d.start(false);
        d.write(0x35);
        d.start(true);
        assert_eq!(d.read(), 0x41);
    }

    #[test]
    fn buttons_are_independent() {
        let e = Expander::new();
        e.press(PIN_BTN_A, true);
        assert_eq!(*e.0.lock().unwrap(), [0xff, 0xef]); // KeyA = port1 bit4
        e.press(PIN_BTN_B, true);
        assert_eq!(*e.0.lock().unwrap(), [0xfb, 0xef]); // KeyB = port0 bit2
        e.press(PIN_BTN_A, false);
        assert_eq!(*e.0.lock().unwrap(), [0xfb, 0xff]);
    }
}
