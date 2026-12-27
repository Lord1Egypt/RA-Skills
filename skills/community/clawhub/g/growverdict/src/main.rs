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

// growverdict — garden/rooftop layout from your plot + plant data (zero-crate Rust).
// Plant facts come from the spec; none are invented.
const DEMO: &str = r#"{"plot":{"width_m":8,"length_m":10,"north_deg":0,
 "obstacles":[{"x":6.8,"y":8.6,"w":1.2,"l":1.4}]},
 "beds":[{"name":"Tomato bed","x":0.4,"y":6.2,"w":3.4,"l":3.4},
         {"name":"Chilli bed","x":4.2,"y":6.2,"w":3.4,"l":3.4},
         {"name":"Lemon bed","x":0.4,"y":0.4,"w":7.2,"l":3.2}],
 "paths":[{"x":0,"y":4.0,"w":8,"l":1.8}],
 "plants":[{"name":"Tomato","bed":"Tomato bed","spacing_m":0.6,"canopy_m":0.55,"needs_sun":true,"water_l_day":1.5,"price":60},
           {"name":"Chilli","bed":"Chilli bed","spacing_m":0.45,"canopy_m":0.4,"needs_sun":true,"water_l_day":0.8,"price":40},
           {"name":"Lemon","bed":"Lemon bed","spacing_m":2.4,"canopy_m":1.8,"needs_sun":true,"water_l_day":4,"price":350,"height_m":2.2}],
 "soil_depth_m":0.3,"soil_price_per_m3":2500,"currency":"BDT","sun_elevation_deg":45,"sun_azimuth_deg":180}"#;

fn run(spec: &J, out_png: &str) -> Result<(String, i32), String> {
    let plot = spec.obj("plot");
    let pw = pos(plot.req("width_m")?, "plot.width_m")?;
    let pl = pos(plot.req("length_m")?, "plot.length_m")?;
    let north = plot.f("north_deg").unwrap_or(0.0);
    let obs = plot.arr("obstacles");
    let beds = spec.arr("beds"); let paths = spec.arr("paths"); let plants = spec.arr("plants");
    if beds.is_empty() { return Err("spec needs beds[{name,x,y,w,l}]".into()); }
    if plants.is_empty() { return Err("spec needs plants[{name,spacing_m,...}]".into()); }
    let mut warn: Vec<String> = Vec::new(); let mut fail: Vec<String> = Vec::new();
    for b in &beds {
        let (x, y, w, l) = (b.f("x").unwrap_or(0.0), b.f("y").unwrap_or(0.0),
            b.f("w").unwrap_or(0.0), b.f("l").unwrap_or(b.f("h").unwrap_or(0.0)));
        if w <= 0.0 || l <= 0.0 { return Err(format!("bed '{}' has non-positive size", b.s("name").unwrap_or("?"))); }
        if x < 0.0 || y < 0.0 || x + w > pw || y + l > pl {
            fail.push(format!("bed '{}' extends outside the plot", b.s("name").unwrap_or("?"))); }
    }
    // place plants: named bed, else beds in order
    #[derive(Clone)]
    struct Placed { x: f64, y: f64, canopy: f64, name: String, needs_sun: bool, height: f64 }
    let mut placed: Vec<Placed> = Vec::new();
    let mut counts: Vec<(String, i64, f64, f64)> = Vec::new(); // name,count,water,price_each
    let mut total_water = 0.0; let mut plant_cost = 0.0; let mut has_price = false;
    for (pi, p) in plants.iter().enumerate() {
        let name = p.s("name").unwrap_or("plant").to_string();
        let spacing = pos(p.req("spacing_m")?, "plants.spacing_m")?;
        let canopy = p.f("canopy_m").unwrap_or(spacing);
        let bed = match p.s("bed") {
            Some(bn) => beds.iter().find(|b| b.s("name") == Some(bn))
                .ok_or_else(|| format!("plant '{name}' refers to unknown bed '{bn}'"))?,
            None => &beds[pi % beds.len()],
        };
        let (bx, by, bw, bl) = (bed.f("x").unwrap_or(0.0), bed.f("y").unwrap_or(0.0),
            bed.f("w").unwrap_or(0.0), bed.f("l").unwrap_or(bed.f("h").unwrap_or(0.0)));
        if spacing > bw.max(bl) { warn.push(format!("'{name}' spacing {spacing}m is larger than its bed")); }
        let mut count = 0i64;
        let mut y = by + spacing / 2.0;
        while y <= by + bl - spacing / 2.0 + 1e-9 {
            let mut x = bx + spacing / 2.0;
            while x <= bx + bw - spacing / 2.0 + 1e-9 {
                let blocked = obs.iter().any(|o| {
                    let (ox, oy, ow, ol) = (o.f("x").unwrap_or(0.0), o.f("y").unwrap_or(0.0),
                        o.f("w").unwrap_or(0.0), o.f("l").unwrap_or(o.f("h").unwrap_or(0.0)));
                    x > ox - 0.1 && x < ox + ow + 0.1 && y > oy - 0.1 && y < oy + ol + 0.1 });
                let on_path = paths.iter().any(|o| overlap(x - 0.05, y - 0.05, 0.1, 0.1, o));
                if !blocked && !on_path {
                    placed.push(Placed { x, y, canopy, name: name.clone(),
                        needs_sun: p.b("needs_sun"), height: p.f("height_m").unwrap_or(0.0) });
                    count += 1;
                }
                x += spacing;
            }
            y += spacing;
        }
        if count == 0 { warn.push(format!("no '{name}' fits in its bed at {spacing}m spacing")); }
        if canopy > spacing * 1.15 { warn.push(format!("'{name}' canopy {canopy}m exceeds spacing {spacing}m: crowding likely")); }
        let water = p.f("water_l_day").unwrap_or(0.0) * count as f64;
        total_water += water;
        if let Some(price) = p.f("price") { has_price = true; plant_cost += price * count as f64; }
        counts.push((name, count, water, p.f("price").unwrap_or(0.0)));
    }
    // shadow check: tall plants cast shadow opposite sun azimuth, length h/tan(elev)
    let sun_elev = spec.f("sun_elevation_deg").unwrap_or(45.0);
    let sun_az = spec.f("sun_azimuth_deg").unwrap_or(180.0);
    let shadow_dir = (sun_az + 180.0 - north).to_radians(); // direction shadow falls, from north
    let mut shaded = 0;
    for t in placed.iter().filter(|p| p.height > 0.8) {
        let slen = t.height / sun_elev.max(5.0).to_radians().tan();
        for q in &placed {
            if q.name == t.name || !q.needs_sun { continue; }
            let (dx, dy) = (q.x - t.x, q.y - t.y);
            let along = dx * shadow_dir.sin() + dy * shadow_dir.cos();
            let across = (dx * shadow_dir.cos() - dy * shadow_dir.sin()).abs();
            if along > 0.0 && along < slen && across < t.canopy / 2.0 { shaded += 1; }
        }
    }
    if shaded > 0 { warn.push(format!("{shaded} sun-needing plant(s) sit in a tall plant's shadow at the given sun angle (simple model)")); }
    let soil_depth = spec.f("soil_depth_m").unwrap_or(0.0);
    let bed_area: f64 = beds.iter().map(|b| b.f("w").unwrap_or(0.0) * b.f("l").unwrap_or(b.f("h").unwrap_or(0.0))).sum();
    let soil_m3 = bed_area * soil_depth;
    let soil_cost = spec.f("soil_price_per_m3").map(|p| p * soil_m3);
    let est_cost = if has_price || soil_cost.is_some() { Some(plant_cost + soil_cost.unwrap_or(0.0)) } else { None };
    // ---- PNG ----
    let mut cv = Cv::new(1150, 860, WHITE);
    let total_plants: i64 = counts.iter().map(|c| c.1).sum();
    cv.title("GROWVERDICT - GARDEN LAYOUT", &format!("{} PLANTS  {:.1} L/DAY WATER  PLOT {}X{} M", total_plants, total_water, num(pw), num(pl)));
    let sc = (720.0 / pw).min(680.0 / pl);
    let (ox, oy) = (50.0, 95.0);
    let map_y = |y: f64| oy + (pl - y) * sc;
    cv.rect(ox, oy, pw * sc, pl * sc, (240, 253, 244));
    cv.frame(ox, oy, pw * sc, pl * sc, INK, 2.5);
    for p in &paths {
        let (x, y, w, l) = (p.f("x").unwrap_or(0.0), p.f("y").unwrap_or(0.0),
            p.f("w").unwrap_or(0.0), p.f("l").unwrap_or(p.f("h").unwrap_or(0.0)));
        cv.rect(ox + x * sc, map_y(y + l), w * sc, l * sc, (231, 229, 228));
        cv.text_c(ox + (x + w / 2.0) * sc, map_y(y + l / 2.0) - 7.0, "PATH", 1.8, GRAY);
    }
    for b in &beds {
        let (x, y, w, l) = (b.f("x").unwrap_or(0.0), b.f("y").unwrap_or(0.0),
            b.f("w").unwrap_or(0.0), b.f("l").unwrap_or(b.f("h").unwrap_or(0.0)));
        cv.rect(ox + x * sc, map_y(y + l), w * sc, l * sc, (220, 252, 231));
        cv.frame(ox + x * sc, map_y(y + l), w * sc, l * sc, TEAL, 2.0);
        cv.text(ox + x * sc + 6.0, map_y(y + l) + 6.0, &b.s("name").unwrap_or("BED").to_uppercase(), 1.7, TEAL);
    }
    for o in &obs {
        let (x, y, w, l) = (o.f("x").unwrap_or(0.0), o.f("y").unwrap_or(0.0),
            o.f("w").unwrap_or(0.0), o.f("l").unwrap_or(o.f("h").unwrap_or(0.0)));
        cv.rect(ox + x * sc, map_y(y + l), w * sc, l * sc, (203, 213, 225));
        cv.frame(ox + x * sc, map_y(y + l), w * sc, l * sc, GRAY, 1.5);
    }
    let cols = [GREEN, RED, GOLD, PURPLE, ORANGE, BLUE];
    let names: Vec<String> = counts.iter().map(|c| c.0.clone()).collect();
    // shadows first
    for t in placed.iter().filter(|p| p.height > 0.8) {
        let slen = t.height / sun_elev.max(5.0).to_radians().tan();
        let (ex, ey) = (t.x + slen * shadow_dir.sin(), t.y + slen * shadow_dir.cos());
        cv.line(ox + t.x * sc, map_y(t.y), ox + ex * sc, map_y(ey), (226, 232, 240), (t.canopy * sc * 0.30).max(3.0));
    }
    for p in &placed {
        let ci = names.iter().position(|n| n == &p.name).unwrap_or(0);
        cv.circle(ox + p.x * sc, map_y(p.y), (p.canopy / 2.0 * sc).max(3.0), cols[ci % cols.len()], false, 2.2);
        cv.circle(ox + p.x * sc, map_y(p.y), 3.0, cols[ci % cols.len()], true, 1.0);
    }
    // north arrow (rotated by north_deg)
    let na = north.to_radians();
    let (nx, ny) = (ox + pw * sc + 48.0, oy + 52.0);
    cv.line(nx - 26.0 * na.sin(), ny + 26.0 * na.cos(), nx + 26.0 * na.sin(), ny - 26.0 * na.cos(), INK, 2.5);
    cv.text_c(nx + 34.0 * na.sin(), ny - 34.0 * na.cos() - 8.0, "N", 2.6, INK);
    let mut ly = 120.0;
    for (i, (name, count, water, price)) in counts.iter().enumerate() {
        cv.circle(830.0, ly + 8.0, 8.0, cols[i % cols.len()], false, 2.5);
        cv.text(848.0, ly, &format!("{}: {}", name.to_uppercase(), count), 2.1, INK); ly += 28.0;
        cv.text(848.0, ly, &format!("WATER {:.1} L/DAY{}", water,
            if *price > 0.0 { format!("  PRICE {} EACH", num(*price)) } else { String::new() }), 1.7, GRAY); ly += 36.0;
    }
    cv.text(830.0, ly + 6.0, &format!("TOTAL WATER: {:.1} L/DAY", total_water), 2.0, INK); ly += 34.0;
    if soil_m3 > 0.0 { cv.text(830.0, ly + 6.0, &format!("SOIL: {:.2} M3", soil_m3), 2.0, INK); ly += 34.0; }
    if let Some(c) = est_cost { cv.text(830.0, ly + 6.0, &format!("EST COST: {:.0} {}", c, spec.s("currency").unwrap_or("")), 2.0, INK); }
    cv.footer("PLANT DATA FROM YOUR SPEC - SOIL/CLIMATE SUITABILITY NOT CHECKED");
    cv.save_png(out_png)?;
    let shop: Vec<String> = counts.iter().map(|(n, c, w, p)| format!(
        r#"{{"plant":"{}","count":{},"water_l_day":{},"price_each":{}}}"#, esc(n), c, num(*w), num(*p))).collect();
    let js = format!(r#"{{"tool":"growverdict","verdict":"{}","total_plants":{},"plant_counts":[{}],"total_water_l_day":{},"soil_m3":{},"est_cost":{},"failures":[{}],"warnings":[{}],"note":"Layout + counts from your spacing/plant data. Shadow is a simple single-angle model. Whether plants thrive depends on soil and climate, not checked."}}"#,
        if !fail.is_empty() { "FAIL" } else if !warn.is_empty() { "WARN" } else { "PASS" },
        total_plants, shop.join(","), num(total_water), num(soil_m3),
        est_cost.map(num).unwrap_or("null".into()), jstrs(&fail), jstrs(&warn));
    Ok((js, if fail.is_empty() { 0 } else { 1 }))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("growverdict — garden/rooftop layout + counts + water (zero-crate Rust)\n\nUSAGE:\n  growverdict plan spec.json --out layout.png\n  growverdict demo [--out layout.png]\n\nSpec: plot{{width_m,length_m,north_deg,obstacles[]}}, beds[{{name,x,y,w,l}}],\npaths[] optional, plants[{{name,bed,spacing_m,canopy_m,needs_sun,\nwater_l_day,price,height_m}}], soil_depth_m, soil_price_per_m3, currency,\nsun_elevation_deg, sun_azimuth_deg.");
        return;
    }
    if a[0] == "--version" { println!("growverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("layout.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "plan" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: growverdict plan spec.json --out layout.png | growverdict demo"); };
    match run(&spec, &out) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
