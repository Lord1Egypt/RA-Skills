#![allow(dead_code)]
// Shared zero-crate core: minimal JSON, PNG encoder (stored DEFLATE),
// RGB canvas, stroke font. Included verbatim into each verdict tool.
use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::process::exit;

// ---------- JSON ----------
#[derive(Clone, Debug)]
enum J { Null, Bool(bool), Num(f64), Str(String), Arr(Vec<J>), Obj(BTreeMap<String, J>) }
struct P<'a> { b: &'a [u8], i: usize }
impl<'a> P<'a> {
    fn ws(&mut self) { while self.i < self.b.len() && (self.b[self.i] as char).is_whitespace() { self.i += 1; } }
    fn val(&mut self) -> Result<J, String> {
        self.ws();
        if self.i >= self.b.len() { return Err("unexpected end of JSON".into()); }
        match self.b[self.i] as char {
            '{' => { self.i += 1; let mut m = BTreeMap::new(); self.ws();
                if self.i < self.b.len() && self.b[self.i] == b'}' { self.i += 1; return Ok(J::Obj(m)); }
                loop { let k = match self.val()? { J::Str(s) => s, _ => return Err("object key must be string".into()) };
                    self.ws(); if self.i >= self.b.len() || self.b[self.i] != b':' { return Err("expected ':' in object".into()); }
                    self.i += 1; let v = self.val()?; m.insert(k, v); self.ws();
                    if self.i < self.b.len() && self.b[self.i] == b',' { self.i += 1; continue; }
                    if self.i < self.b.len() && self.b[self.i] == b'}' { self.i += 1; break; }
                    return Err("expected ',' or '}' in object".into()); }
                Ok(J::Obj(m)) }
            '[' => { self.i += 1; let mut a = Vec::new(); self.ws();
                if self.i < self.b.len() && self.b[self.i] == b']' { self.i += 1; return Ok(J::Arr(a)); }
                loop { a.push(self.val()?); self.ws();
                    if self.i < self.b.len() && self.b[self.i] == b',' { self.i += 1; continue; }
                    if self.i < self.b.len() && self.b[self.i] == b']' { self.i += 1; break; }
                    return Err("expected ',' or ']' in array".into()); }
                Ok(J::Arr(a)) }
            '"' => Ok(J::Str(self.string()?)),
            't' => { self.lit("true")?; Ok(J::Bool(true)) }
            'f' => { self.lit("false")?; Ok(J::Bool(false)) }
            'n' => { self.lit("null")?; Ok(J::Null) }
            _ => self.number(),
        }
    }
    fn lit(&mut self, s: &str) -> Result<(), String> {
        if self.b[self.i..].starts_with(s.as_bytes()) { self.i += s.len(); Ok(()) } else { Err(format!("bad literal, expected {s}")) }
    }
    fn number(&mut self) -> Result<J, String> {
        let st = self.i;
        while self.i < self.b.len() && matches!(self.b[self.i], b'0'..=b'9' | b'-' | b'+' | b'.' | b'e' | b'E') { self.i += 1; }
        if st == self.i { return Err(format!("unexpected character '{}' in JSON", self.b[self.i] as char)); }
        std::str::from_utf8(&self.b[st..self.i]).unwrap().parse::<f64>().map(J::Num).map_err(|_| "bad number in JSON".to_string())
    }
    fn string(&mut self) -> Result<String, String> {
        self.i += 1; let mut s = String::new();
        loop {
            if self.i >= self.b.len() { return Err("unterminated string".into()); }
            let c = self.b[self.i]; self.i += 1;
            match c {
                b'"' => break,
                b'\\' => { if self.i >= self.b.len() { return Err("bad escape".into()); }
                    let e = self.b[self.i]; self.i += 1;
                    match e { b'n' => s.push('\n'), b't' => s.push('\t'), b'r' => s.push('\r'),
                        b'u' => { if self.i + 4 > self.b.len() { return Err("bad \\u escape".into()); }
                            let h = std::str::from_utf8(&self.b[self.i..self.i + 4]).unwrap_or("0");
                            let mut cp = u32::from_str_radix(h, 16).unwrap_or(0xFFFD); self.i += 4;
                            if (0xD800..0xDC00).contains(&cp) && self.b[self.i..].starts_with(b"\\u") {
                                let h2 = std::str::from_utf8(&self.b[self.i + 2..self.i + 6]).unwrap_or("0");
                                let lo = u32::from_str_radix(h2, 16).unwrap_or(0);
                                if (0xDC00..0xE000).contains(&lo) { cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00); self.i += 6; } }
                            s.push(char::from_u32(cp).unwrap_or('\u{FFFD}')); }
                        _ => s.push(e as char), } }
                _ => { // copy full UTF-8 char
                    let mut buf = vec![c];
                    while self.i < self.b.len() && (self.b[self.i] & 0xC0) == 0x80 { buf.push(self.b[self.i]); self.i += 1; }
                    s.push_str(&String::from_utf8_lossy(&buf)); }
            }
        }
        Ok(s)
    }
}
fn parse_json(s: &str) -> Result<J, String> {
    let mut p = P { b: s.as_bytes(), i: 0 };
    let v = p.val()?; p.ws();
    if p.i != p.b.len() { return Err("trailing characters after JSON".into()); }
    Ok(v)
}
impl J {
    fn get(&self, k: &str) -> Option<&J> { if let J::Obj(m) = self { m.get(k) } else { None } }
    fn f(&self, k: &str) -> Option<f64> { match self.get(k) { Some(J::Num(n)) => Some(*n), _ => None } }
    fn req(&self, k: &str) -> Result<f64, String> { self.f(k).ok_or_else(|| format!("missing or non-numeric field '{k}'")) }
    fn s(&self, k: &str) -> Option<&str> { match self.get(k) { Some(J::Str(s)) => Some(s), _ => None } }
    fn b(&self, k: &str) -> bool { matches!(self.get(k), Some(J::Bool(true))) }
    fn arr(&self, k: &str) -> Vec<J> { match self.get(k) { Some(J::Arr(a)) => a.clone(), _ => Vec::new() } }
    fn obj(&self, k: &str) -> J { self.get(k).cloned().unwrap_or(J::Obj(BTreeMap::new())) }
}
fn esc(s: &str) -> String {
    let mut o = String::new();
    for c in s.chars() { match c { '"' => o.push_str("\\\""), '\\' => o.push_str("\\\\"),
        '\n' => o.push_str("\\n"), c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)), c => o.push(c) } }
    o
}
fn num(x: f64) -> String {
    if !x.is_finite() { return "null".into(); }
    if x == x.trunc() && x.abs() < 1e15 { format!("{}", x as i64) } else { format!("{:.4}", x).trim_end_matches('0').trim_end_matches('.').to_string() }
}
fn jstrs(v: &[String]) -> String { v.iter().map(|s| format!("\"{}\"", esc(s))).collect::<Vec<_>>().join(",") }

// ---------- Canvas + PNG ----------
type Rgb = (u8, u8, u8);
const WHITE: Rgb = (255, 255, 255); const INK: Rgb = (30, 34, 48);
const BLUE: Rgb = (37, 99, 235); const TEAL: Rgb = (13, 148, 136);
const ORANGE: Rgb = (234, 88, 12); const RED: Rgb = (220, 38, 38);
const GREEN: Rgb = (22, 163, 74); const GRAY: Rgb = (148, 163, 184);
const LGRAY: Rgb = (226, 232, 240); const PURPLE: Rgb = (124, 58, 237);
const GOLD: Rgb = (217, 164, 32); const NAVY: Rgb = (15, 23, 42);
struct Cv { w: usize, h: usize, px: Vec<u8> }
impl Cv {
    fn new(w: usize, h: usize, bg: Rgb) -> Cv { let mut px = vec![0u8; w * h * 3];
        for i in 0..w * h { px[i * 3] = bg.0; px[i * 3 + 1] = bg.1; px[i * 3 + 2] = bg.2; } Cv { w, h, px } }
    fn set(&mut self, x: i32, y: i32, c: Rgb) {
        if x >= 0 && y >= 0 && (x as usize) < self.w && (y as usize) < self.h {
            let i = (y as usize * self.w + x as usize) * 3;
            self.px[i] = c.0; self.px[i + 1] = c.1; self.px[i + 2] = c.2; } }
    fn rect(&mut self, x: f64, y: f64, w: f64, h: f64, c: Rgb) {
        for yy in y as i32..(y + h) as i32 { for xx in x as i32..(x + w) as i32 { self.set(xx, yy, c); } } }
    fn frame(&mut self, x: f64, y: f64, w: f64, h: f64, c: Rgb, t: f64) {
        self.line(x, y, x + w, y, c, t); self.line(x + w, y, x + w, y + h, c, t);
        self.line(x + w, y + h, x, y + h, c, t); self.line(x, y + h, x, y, c, t); }
    fn line(&mut self, x0: f64, y0: f64, x1: f64, y1: f64, c: Rgb, t: f64) {
        let d = ((x1 - x0).powi(2) + (y1 - y0).powi(2)).sqrt().max(1.0);
        let steps = (d * 2.0) as i32 + 1; let r = (t / 2.0).ceil() as i32;
        for s in 0..=steps { let f = s as f64 / steps as f64;
            let (cx, cy) = ((x0 + (x1 - x0) * f) as i32, (y0 + (y1 - y0) * f) as i32);
            for dy in -r..=r { for dx in -r..=r { if dx * dx + dy * dy <= r * r + 1 { self.set(cx + dx, cy + dy, c); } } } } }
    fn circle(&mut self, cx: f64, cy: f64, r: f64, c: Rgb, fill: bool, t: f64) {
        if fill { for y in (cy - r) as i32..=(cy + r) as i32 { for x in (cx - r) as i32..=(cx + r) as i32 {
            if ((x as f64 - cx).powi(2) + (y as f64 - cy).powi(2)).sqrt() <= r { self.set(x, y, c); } } } }
        else { let n = ((r * 6.3) as i32).max(24);
            for i in 0..n { let a = i as f64 / n as f64 * std::f64::consts::TAU;
                let a2 = (i + 1) as f64 / n as f64 * std::f64::consts::TAU;
                self.line(cx + r * a.cos(), cy + r * a.sin(), cx + r * a2.cos(), cy + r * a2.sin(), c, t); } } }
    fn poly(&mut self, pts: &[(f64, f64)], c: Rgb, t: f64, close: bool) {
        for w in pts.windows(2) { self.line(w[0].0, w[0].1, w[1].0, w[1].1, c, t); }
        if close && pts.len() > 2 { self.line(pts[pts.len() - 1].0, pts[pts.len() - 1].1, pts[0].0, pts[0].1, c, t); } }
    fn text(&mut self, x: f64, y: f64, s: &str, scale: f64, c: Rgb) {
        let mut cx = x;
        for ch in s.chars() {
            for stroke in glyph(ch) {
                let pts: Vec<(f64, f64)> = stroke.iter().map(|&(gx, gy)| (cx + gx * scale, y + gy * scale)).collect();
                self.poly(&pts, c, (scale * 0.42).max(1.1), false);
            }
            cx += 5.2 * scale;
        }
    }
    fn text_w(s: &str, scale: f64) -> f64 { s.chars().count() as f64 * 5.2 * scale }
    fn text_c(&mut self, cx: f64, y: f64, s: &str, scale: f64, c: Rgb) { self.text(cx - Self::text_w(s, scale) / 2.0, y, s, scale, c); }
    fn title(&mut self, s: &str, sub: &str) {
        self.rect(0.0, 0.0, self.w as f64, 64.0, NAVY);
        self.text(24.0, 14.0, s, 3.4, WHITE);
        if !sub.is_empty() { self.text(24.0, 42.0, sub, 1.9, (191, 219, 254)); }
    }
    fn footer(&mut self, s: &str) { let y = self.h as f64 - 26.0; self.text(24.0, y, s, 1.8, (100, 116, 139)); }
    fn save_png(&self, path: &str) -> Result<(), String> {
        // raw scanlines with filter 0, zlib stored blocks
        let mut raw = Vec::with_capacity((self.w * 3 + 1) * self.h);
        for y in 0..self.h { raw.push(0u8); raw.extend_from_slice(&self.px[y * self.w * 3..(y + 1) * self.w * 3]); }
        let mut z = vec![0x78u8, 0x9C];
        z.extend_from_slice(&deflate(&raw));
        z.extend_from_slice(&adler(&raw).to_be_bytes());
        let mut png = vec![137u8, 80, 78, 71, 13, 10, 26, 10];
        let mut ihdr = Vec::new();
        ihdr.extend_from_slice(&(self.w as u32).to_be_bytes()); ihdr.extend_from_slice(&(self.h as u32).to_be_bytes());
        ihdr.extend_from_slice(&[8, 2, 0, 0, 0]);
        chunk(&mut png, b"IHDR", &ihdr); chunk(&mut png, b"IDAT", &z); chunk(&mut png, b"IEND", &[]);
        fs::write(path, png).map_err(|e| format!("cannot write {path}: {e}"))
    }
}
fn chunk(out: &mut Vec<u8>, name: &[u8; 4], data: &[u8]) {
    out.extend_from_slice(&(data.len() as u32).to_be_bytes()); out.extend_from_slice(name); out.extend_from_slice(data);
    let mut crc_data = name.to_vec(); crc_data.extend_from_slice(data);
    out.extend_from_slice(&crc32(&crc_data).to_be_bytes());
}
fn crc32(data: &[u8]) -> u32 {
    let mut crc = 0xFFFF_FFFFu32;
    for &b in data { crc ^= b as u32;
        for _ in 0..8 { crc = if crc & 1 != 0 { (crc >> 1) ^ 0xEDB8_8320 } else { crc >> 1 }; } }
    !crc
}
fn adler(data: &[u8]) -> u32 {
    let (mut a, mut b) = (1u32, 0u32);
    for &x in data { a = (a + x as u32) % 65521; b = (b + a) % 65521; }
    (b << 16) | a
}
// Stroke glyphs on a 4x6 grid (x right, y down). Uppercase only; lowercase maps up.
fn glyph(c: char) -> Vec<Vec<(f64, f64)>> {
    let s: &str = match c.to_ascii_uppercase() {
        'A' => "0,6 2,0 4,6;1,4 3,4", 'B' => "0,0 0,6;0,0 3,0 4,1.5 3,3 0,3;3,3 4,4.5 3,6 0,6",
        'C' => "4,1 2,0 0,1.5 0,4.5 2,6 4,5", 'D' => "0,0 0,6;0,0 2.5,0 4,2 4,4 2.5,6 0,6",
        'E' => "4,0 0,0 0,6 4,6;0,3 3,3", 'F' => "4,0 0,0 0,6;0,3 3,3",
        'G' => "4,1 2,0 0,1.5 0,4.5 2,6 4,5 4,3.5 2.5,3.5", 'H' => "0,0 0,6;4,0 4,6;0,3 4,3",
        'I' => "2,0 2,6;0.5,0 3.5,0;0.5,6 3.5,6", 'J' => "4,0 4,5 3,6 1,6 0,5",
        'K' => "0,0 0,6;4,0 0.5,3.2;1.2,2.6 4,6", 'L' => "0,0 0,6 4,6",
        'M' => "0,6 0,0 2,3 4,0 4,6", 'N' => "0,6 0,0 4,6 4,0",
        'O' => "2,0 4,1.2 4,4.8 2,6 0,4.8 0,1.2 2,0", 'P' => "0,6 0,0 3,0 4,1.5 3,3 0,3",
        'Q' => "2,0 4,1.2 4,4.8 2,6 0,4.8 0,1.2 2,0;2.6,4.2 4.2,6.2",
        'R' => "0,6 0,0 3,0 4,1.5 3,3 0,3;2,3 4,6", 'S' => "4,1 2,0 0,1 0,2.5 4,3.5 4,5 2,6 0,5",
        'T' => "0,0 4,0;2,0 2,6", 'U' => "0,0 0,4.8 2,6 4,4.8 4,0",
        'V' => "0,0 2,6 4,0", 'W' => "0,0 1,6 2,2.5 3,6 4,0",
        'X' => "0,0 4,6;0,6 4,0", 'Y' => "0,0 2,3 4,0;2,3 2,6",
        'Z' => "0,0 4,0 0,6 4,6",
        '0' => "2,0 4,1.2 4,4.8 2,6 0,4.8 0,1.2 2,0;0.6,5 3.4,1",
        '1' => "1,1.2 2.4,0 2.4,6;0.8,6 3.6,6",
        '2' => "0,1.2 2,0 4,1.2 0,6 4,6", '3' => "0,1 2,0 4,1.2 2.6,3 4,4.8 2,6 0,5",
        '4' => "3,6 3,0 0,4 4,4", '5' => "4,0 0,0 0,2.8 3,2.8 4,4.2 3,6 0,5.6",
        '6' => "4,1 1.5,0 0,2.5 0,5 2,6 4,5 4,3.5 2,2.8 0,3.5",
        '7' => "0,0 4,0 1.8,6", '8' => "2,0 4,1 2,3 0,1 2,0;2,3 4,4.5 2,6 0,4.5 2,3",
        '9' => "0,5 2.5,6 4,3.5 4,1 2,0 0,1 0,2.5 2,3.2 4,2.5",
        '.' => "2,5.8 2.1,6", ',' => "2.2,5.2 1.8,6.2", ':' => "2,1.8 2.1,2;2,4.6 2.1,4.8",
        ';' => "2,1.8 2.1,2;2.2,4.6 1.8,6.2", '-' => "0.5,3 3.5,3", '+' => "2,1.2 2,4.8;0.4,3 3.6,3",
        '/' => "4,0 0,6", '\\' => "0,0 4,6", '(' => "3,0 1.5,1.5 1.5,4.5 3,6",
        ')' => "1,0 2.5,1.5 2.5,4.5 1,6", '%' => "0,6 4,0;0.8,0 1.8,0 1.8,1.6 0.8,1.6 0.8,0;2.2,4.4 3.2,4.4 3.2,6 2.2,6 2.2,4.4",
        '=' => "0.5,2.2 3.5,2.2;0.5,3.8 3.5,3.8", '<' => "3.5,1 0.5,3 3.5,5", '>' => "0.5,1 3.5,3 0.5,5",
        '\'' => "2,0 1.8,1.4", '"' => "1.2,0 1,1.4;2.8,0 2.6,1.4", '!' => "2,0 2,4.2;2,5.6 2.1,5.9",
        '?' => "0.5,1.2 2,0 3.8,1.2 2,3 2,4;2,5.6 2.1,5.9", '*' => "2,0.8 2,5.2;0.4,1.8 3.6,4.2;3.6,1.8 0.4,4.2",
        '#' => "1.2,0 0.8,6;3.2,0 2.8,6;0,2.2 4,2.2;0,4 4,4", '_' => "0,6.2 4,6.2",
        '[' => "3,0 1,0 1,6 3,6", ']' => "1,0 3,0 3,6 1,6",
        '&' => "4,6 1,3 0.5,1.5 2,0 3,1 0,4 0.5,6 2.5,6 4,4.5",
        '@' => "3.6,4.6 3.6,2 2,1 0.6,2 0.6,4.6 2,5.8 3.8,5.2 4,3",
        '|' => "2,0 2,6", '~' => "0,3.5 1.3,2.4 2.7,3.8 4,2.7", '^' => "0.6,3 2,1 3.4,3",
        '$' => "4,1.2 2,0 0,1.2 4,4.2 2,6 0,4.8;2,0 2,6.2",
        _ => "",
    };
    if s.is_empty() { return Vec::new(); }
    s.split(';').map(|stroke| stroke.split_whitespace().filter_map(|pt| {
        let mut it = pt.split(','); Some((it.next()?.parse().ok()?, it.next()?.parse().ok()?))
    }).collect()).collect()
}

// ---------- CLI helpers ----------
fn die(msg: &str) -> ! { eprintln!("error: {msg}"); exit(2); }
fn args() -> Vec<String> { env::args().skip(1).collect() }
fn opt(a: &[String], name: &str) -> Option<String> {
    a.windows(2).find(|w| w[0] == name).map(|w| w[1].clone())
}
fn read_spec(path: &str) -> J {
    let txt = fs::read_to_string(path).unwrap_or_else(|e| die(&format!("cannot read {path}: {e}")));
    parse_json(&txt).unwrap_or_else(|e| die(&format!("invalid JSON in {path}: {e}")))
}
fn pos(v: f64, name: &str) -> Result<f64, String> {
    if v.is_finite() && v > 0.0 { Ok(v) } else { Err(format!("'{name}' must be a positive number, got {v}")) }
}
fn nonneg(v: f64, name: &str) -> Result<f64, String> {
    if v.is_finite() && v >= 0.0 { Ok(v) } else { Err(format!("'{name}' must be >= 0, got {v}")) }
}
fn overlap(x: f64, y: f64, w: f64, h: f64, o: &J) -> bool {
    let (ox, oy, ow, oh) = (o.f("x").unwrap_or(0.0), o.f("y").unwrap_or(0.0),
        o.f("w").unwrap_or(o.f("width").unwrap_or(0.0)), o.f("l").unwrap_or(o.f("h").unwrap_or(o.f("length").unwrap_or(0.0))));
    x < ox + ow && x + w > ox && y < oy + oh && y + h > oy
}

// DEFLATE (RFC 1951) fixed-Huffman with greedy LZ77 — no crates.
struct Bits { out: Vec<u8>, acc: u32, n: u32 }
impl Bits {
    fn put(&mut self, code: u32, len: u32) { // LSB-first (extra bits / block header)
        self.acc |= code << self.n; self.n += len;
        while self.n >= 8 { self.out.push((self.acc & 0xFF) as u8); self.acc >>= 8; self.n -= 8; } }
    fn huff(&mut self, code: u32, len: u32) { // Huffman codes are packed MSB-first
        let rev = code.reverse_bits() >> (32 - len); self.put(rev, len); }
    fn finish(mut self) -> Vec<u8> { if self.n > 0 { self.out.push((self.acc & 0xFF) as u8); } self.out }
}
fn lit_code(b: &mut Bits, sym: u32) {
    match sym { 0..=143 => b.huff(0x30 + sym, 8), 144..=255 => b.huff(0x190 + sym - 144, 9),
        256..=279 => b.huff(sym - 256, 7), _ => b.huff(0xC0 + sym - 280, 8) }
}
fn deflate(data: &[u8]) -> Vec<u8> {
    const LEN_BASE: [usize; 29] = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
    const LEN_EXT: [u32; 29] = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
    const DIST_BASE: [usize; 30] = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
    const DIST_EXT: [u32; 30] = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
    let mut b = Bits { out: Vec::new(), acc: 0, n: 0 };
    b.put(1, 1); b.put(1, 2); // final block, fixed Huffman
    let mut table = vec![-1i64; 1 << 15];
    let hash = |d: &[u8], i: usize| -> usize {
        (((d[i] as usize) << 10) ^ ((d[i + 1] as usize) << 5) ^ d[i + 2] as usize) & 0x7FFF };
    let mut i = 0usize;
    while i < data.len() {
        let mut best_len = 0usize; let mut best_dist = 0usize;
        if i + 3 <= data.len() {
            let cand = table[hash(data, i)];
            if cand >= 0 { let c = cand as usize;
                if i - c <= 32768 { let maxl = (data.len() - i).min(258); let mut l = 0;
                    while l < maxl && data[c + l] == data[i + l] { l += 1; }
                    if l >= 3 { best_len = l; best_dist = i - c; } } }
        }
        if best_len >= 3 {
            let mut li = 28; while LEN_BASE[li] > best_len { li -= 1; }
            lit_code(&mut b, 257 + li as u32);
            if LEN_EXT[li] > 0 { b.put((best_len - LEN_BASE[li]) as u32, LEN_EXT[li]); }
            let mut di = 29; while DIST_BASE[di] > best_dist { di -= 1; }
            b.huff(di as u32, 5);
            if DIST_EXT[di] > 0 { b.put((best_dist - DIST_BASE[di]) as u32, DIST_EXT[di]); }
            for k in 0..best_len { if i + k + 3 <= data.len() { let h = hash(data, i + k); table[h] = (i + k) as i64; } }
            i += best_len;
        } else {
            lit_code(&mut b, data[i] as u32);
            if i + 3 <= data.len() { let h = hash(data, i); table[h] = i as i64; }
            i += 1;
        }
    }
    lit_code(&mut b, 256);
    b.finish()
}

// cncverdict — sign/shape toolpaths to GRBL G-code + safety verdict (zero-crate Rust).
// Generates files only; never drives a machine. Air-cut first.
const DEMO: &str = r#"{"job":"sign","text":"NAZMUL WORKSHOP","font_height_mm":40,
 "board":{"width_mm":600,"height_mm":150,"thickness_mm":12},
 "machine":{"work_width_mm":800,"work_height_mm":800},"bit_diameter_mm":3.175,
 "cut_depth_mm":2,"depth_per_pass_mm":1,"feed_mm_min":800,"plunge_mm_min":200,"safe_z_mm":5,
 "shapes":[{"type":"frame","margin_mm":10}]}"#;

type Path = Vec<(f64, f64)>;
fn text_paths(text: &str, height: f64, board_w: f64, board_h: f64) -> Result<(Vec<Path>, f64), String> {
    // stroke font glyphs are on a 4x6 grid; scale so cap height = height mm
    let sc = height / 6.0;
    let text_w = text.chars().count() as f64 * 5.2 * sc - 1.2 * sc;
    let x0 = (board_w - text_w) / 2.0; let ytop = (board_h + height) / 2.0;
    let mut paths = Vec::new(); let mut cx = x0;
    for ch in text.chars() {
        if ch != ' ' {
            let strokes = glyph(ch);
            if strokes.is_empty() { return Err(format!("character '{ch}' not in stroke font (A-Z 0-9 basic punctuation)")); }
            for st in strokes {
                paths.push(st.iter().map(|&(gx, gy)| (cx + gx * sc, ytop - gy * sc)).collect::<Path>());
            }
        }
        cx += 5.2 * sc;
    }
    Ok((paths, text_w))
}
fn shape_paths(spec: &J, bw: f64, bh: f64, bit_r: f64) -> Result<Vec<(Path, bool)>, String> {
    // returns (path, closed)
    let mut out = Vec::new();
    for sh in spec.arr("shapes") {
        let t = sh.s("type").unwrap_or("");
        match t {
            "rectangle" | "frame" => {
                let m = sh.f("margin_mm").unwrap_or(10.0);
                let (x, y, w, h) = if t == "frame" { (m, m, bw - 2.0 * m, bh - 2.0 * m) }
                    else { (sh.f("x_mm").unwrap_or(m), sh.f("y_mm").unwrap_or(m),
                            sh.req("width_mm")?, sh.req("height_mm")?) };
                // offset outward by bit radius so the cut edge lands on size
                let (x, y, w, h) = (x - bit_r, y - bit_r, w + 2.0 * bit_r, h + 2.0 * bit_r);
                out.push((vec![(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], true));
            }
            "circle" => {
                let (cx, cy) = (sh.f("cx_mm").unwrap_or(bw / 2.0), sh.f("cy_mm").unwrap_or(bh / 2.0));
                let r = pos(sh.req("radius_mm")?, "radius_mm")? + bit_r;
                let pts: Path = (0..=72).map(|i| { let a = i as f64 / 72.0 * std::f64::consts::TAU;
                    (cx + r * a.cos(), cy + r * a.sin()) }).collect();
                out.push((pts, true));
            }
            "star" => {
                let (cx, cy) = (sh.f("cx_mm").unwrap_or(bw / 2.0), sh.f("cy_mm").unwrap_or(bh / 2.0));
                let r = pos(sh.req("radius_mm")?, "radius_mm")?;
                let inner = sh.f("inner_ratio").unwrap_or(0.45);
                let pts: Path = (0..=10).map(|i| { let a = std::f64::consts::FRAC_PI_2 + i as f64 / 10.0 * std::f64::consts::TAU;
                    let rr = if i % 2 == 0 { r } else { r * inner };
                    (cx + rr * a.cos(), cy + rr * a.sin()) }).collect();
                out.push((pts, true));
            }
            "holes" => {
                let (cols, rows) = (sh.f("cols").unwrap_or(2.0) as i64, sh.f("rows").unwrap_or(2.0) as i64);
                let (dx, dy) = (sh.f("dx_mm").unwrap_or(50.0), sh.f("dy_mm").unwrap_or(50.0));
                let (x0, y0) = (sh.f("x_mm").unwrap_or(25.0), sh.f("y_mm").unwrap_or(25.0));
                if cols < 1 || rows < 1 || cols > 50 || rows > 50 { return Err("holes cols/rows must be 1..50".into()); }
                for r in 0..rows { for c in 0..cols {
                    let (hx, hy) = (x0 + c as f64 * dx, y0 + r as f64 * dy);
                    out.push((vec![(hx, hy)], false)); // drill point
                } }
            }
            _ => return Err(format!("shape type '{t}' not supported; use rectangle|frame|circle|star|holes")),
        }
    }
    Ok(out)
}
fn path_len(paths: &[Path]) -> f64 {
    paths.iter().flat_map(|p| p.windows(2)).map(|w| ((w[1].0 - w[0].0).powi(2) + (w[1].1 - w[0].1).powi(2)).sqrt()).sum()
}
fn run(spec: &J, out_gcode: &str, preview: &str) -> Result<(String, i32), String> {
    let board = spec.obj("board"); let machine = spec.obj("machine");
    let bw = pos(board.req("width_mm")?, "board.width_mm")?;
    let bh = pos(board.req("height_mm")?, "board.height_mm")?;
    let thick = pos(board.req("thickness_mm")?, "board.thickness_mm")?;
    let mw = machine.f("work_width_mm").unwrap_or(bw);
    let mh = machine.f("work_height_mm").unwrap_or(bh);
    let bit = pos(spec.req("bit_diameter_mm")?, "bit_diameter_mm")?;
    let depth = pos(spec.req("cut_depth_mm")?, "cut_depth_mm")?;
    let dpp = pos(spec.req("depth_per_pass_mm")?, "depth_per_pass_mm")?;
    let feed = pos(spec.req("feed_mm_min")?, "feed_mm_min")?;
    let plunge = pos(spec.f("plunge_mm_min").unwrap_or(200.0), "plunge_mm_min")?;
    let safe_z = spec.f("safe_z_mm").unwrap_or(5.0);
    let job = spec.s("job").unwrap_or("sign");
    let mut warn: Vec<String> = Vec::new(); let mut fail: Vec<String> = Vec::new();
    let mut paths: Vec<Path> = Vec::new();
    if job == "sign" {
        let text = spec.s("text").ok_or("missing field 'text' for sign job")?;
        if text.trim().is_empty() { return Err("text is empty".into()); }
        let fh = pos(spec.f("font_height_mm").unwrap_or(40.0), "font_height_mm")?;
        let (tp, tw) = text_paths(text, fh, bw, bh)?;
        if tw > bw - 10.0 { fail.push(format!("text width {tw:.0}mm does not fit board width {bw:.0}mm")); }
        if fh > bh - 10.0 { fail.push(format!("font height {fh:.0}mm does not fit board height {bh:.0}mm")); }
        if bit > fh / 6.0 { warn.push(format!("bit {bit}mm is large vs letter stroke scale {:.1}mm; detail will blur", fh / 6.0)); }
        paths.extend(tp);
    } else if job != "shape" { return Err(format!("job '{job}' not supported; use sign|shape")); }
    let shapes = shape_paths(spec, bw, bh, bit / 2.0)?;
    for (p, _) in &shapes { paths.push(p.clone()); }
    if paths.is_empty() { return Err("nothing to cut: give text (sign) or shapes[]".into()); }
    // bounds verdict
    for p in &paths { for &(x, y) in p {
        if x < 0.0 || y < 0.0 || x > bw || y > bh { fail.push(format!("toolpath point ({x:.1},{y:.1}) outside board {bw:.0}x{bh:.0}mm")); break; }
        if x > mw || y > mh { fail.push(format!("toolpath point ({x:.1},{y:.1}) outside machine work area {mw:.0}x{mh:.0}mm")); break; }
    } }
    if depth > thick { fail.push(format!("cut depth {depth}mm exceeds material thickness {thick}mm")); }
    if feed > 5000.0 { warn.push(format!("feed {feed} mm/min is very high; verify for your material/bit")); }
    if dpp > bit { warn.push(format!("depth per pass {dpp}mm exceeds bit diameter {bit}mm")); }
    let passes = (depth / dpp).ceil() as i64;
    let plen = path_len(&paths);
    let rapid: f64 = paths.windows(2).map(|w| {
        let (a, b) = (w[0].last().unwrap(), w[1].first().unwrap());
        ((b.0 - a.0).powi(2) + (b.1 - a.1).powi(2)).sqrt() }).sum();
    let minutes = plen * passes as f64 / feed + rapid / 3000.0
        + paths.len() as f64 * passes as f64 * (safe_z + depth) / plunge;
    // ---- G-code (GRBL) ----
    let mut g = String::new();
    g += &format!("(cncverdict job: {} | board {:.0}x{:.0}x{:.0}mm | bit {}mm | depth {}mm in {} pass(es))\n", job, bw, bh, thick, num(bit), num(depth), passes);
    g += "(SAFETY: air-cut first (no material), check work zero, feed/speed are your responsibility)\n";
    g += "G21 (mm)\nG90 (absolute)\nG17\n";
    g += &format!("G0 Z{}\nM3 S12000\n", num(safe_z));
    for pass in 1..=passes {
        let z = -(depth.min(dpp * pass as f64));
        g += &format!("(pass {pass} of {passes}, Z {z:.2})\n");
        for p in &paths {
            if p.is_empty() { continue; }
            g += &format!("G0 X{:.2} Y{:.2}\nG1 Z{:.2} F{}\n", p[0].0, p[0].1, z, num(plunge));
            if p.len() == 1 { g += &format!("G0 Z{}\n", num(safe_z)); continue; } // drill
            for &(x, y) in &p[1..] { g += &format!("G1 X{:.2} Y{:.2} F{}\n", x, y, num(feed)); }
            g += &format!("G0 Z{}\n", num(safe_z));
        }
    }
    g += "M5\nG0 X0 Y0\nM2\n";
    // Safety: a FAIL verdict must never leave runnable G-code behind.
    if fail.is_empty() {
        fs::write(out_gcode, &g).map_err(|e| format!("cannot write {out_gcode}: {e}"))?;
    } else {
        let _ = fs::remove_file(out_gcode);
    }
    // ---- preview PNG ----
    let mut cv = Cv::new(1200, 760, WHITE);
    let verdict = if !fail.is_empty() { "FAIL" } else if !warn.is_empty() { "WARN" } else { "PASS" };
    cv.title("CNCVERDICT - TOOLPATH PREVIEW", &format!("VERDICT {}  {:.0} MM PATH  {} PASS(ES)  EST {:.1} MIN", verdict, plen, passes, minutes));
    let sc = (1120.0 / bw).min(560.0 / bh);
    let (ox, oy) = (40.0, 100.0);
    cv.rect(ox, oy, bw * sc, bh * sc, (254, 243, 199));
    cv.frame(ox, oy, bw * sc, bh * sc, INK, 2.5);
    for p in &paths {
        if p.len() == 1 { cv.circle(ox + p[0].0 * sc, oy + (bh - p[0].1) * sc, (bit / 2.0 * sc).max(3.0), RED, true, 1.0); continue; }
        let pts: Vec<(f64, f64)> = p.iter().map(|&(x, y)| (ox + x * sc, oy + (bh - y) * sc)).collect();
        cv.poly(&pts, BLUE, (bit * sc).clamp(1.5, 7.0), false);
    }
    cv.text(40.0, oy + bh * sc + 18.0, &format!("BOARD {}X{}X{} MM   BIT {} MM   DEPTH {} MM   FEED {} MM/MIN",
        num(bw), num(bh), num(thick), num(bit), num(depth), num(feed)), 2.0, INK);
    if let Some(f) = fail.first() { cv.text(40.0, oy + bh * sc + 46.0, &format!("FAIL: {}", f.to_uppercase()), 1.9, RED); }
    cv.footer("AIR-CUT FIRST - FEED/SPEED FOR YOUR MATERIAL ARE YOUR RESPONSIBILITY");
    cv.save_png(preview)?;
    let js = format!(r#"{{"tool":"cncverdict","verdict":"{}","est_minutes":{},"path_length_mm":{},"rapid_mm":{},"passes":{},"paths":{},"gcode_lines":{},"failures":[{}],"warnings":[{}],"note":"File generation + checks only; the machine is never driven. Air-cut before cutting material."}}"#,
        verdict, num(minutes), num(plen), num(rapid), passes, paths.len(), if fail.is_empty() { g.lines().count() } else { 0 }, jstrs(&fail), jstrs(&warn));
    Ok((js, if fail.is_empty() { 0 } else { 1 }))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("cncverdict — sign/shape toolpaths to GRBL G-code + safety verdict (zero-crate Rust)\n\nUSAGE:\n  cncverdict make spec.json --out job.gcode --preview preview.png\n  cncverdict demo [--out job.gcode] [--preview preview.png]\n\nSpec: job sign|shape, text, font_height_mm, board{{width_mm,height_mm,\nthickness_mm}}, machine{{work_width_mm,work_height_mm}}, bit_diameter_mm,\ncut_depth_mm, depth_per_pass_mm, feed_mm_min, plunge_mm_min, safe_z_mm,\nshapes[] (rectangle|frame|circle|star|holes). Exit 1 on FAIL verdict.");
        return;
    }
    if a[0] == "--version" { println!("cncverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("job.gcode".into());
    let preview = opt(&a, "--preview").unwrap_or("preview.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "make" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: cncverdict make spec.json --out job.gcode --preview preview.png | cncverdict demo"); };
    match run(&spec, &out, &preview) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
