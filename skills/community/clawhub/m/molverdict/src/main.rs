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

// molverdict — SMILES to structure picture + formula/mass (zero-crate Rust).
// Atomic weights: standard atomic weights (CIAAW 2021 abridged values).
const DEMO: &str = r#"{"molecules":[{"name":"Aspirin","smiles":"CC(=O)Oc1ccccc1C(=O)O"},
 {"name":"Caffeine","smiles":"Cn1cnc2c1c(=O)n(C)c(=O)n2C"},
 {"name":"Glucose","smiles":"OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O"},
 {"name":"Benzene","smiles":"c1ccccc1"}],"style":"color"}"#;

fn atomic(sym: &str) -> Option<(f64, i64)> { // (weight, typical valence)
    Some(match sym {
        "H" => (1.008, 1), "B" => (10.81, 3), "C" => (12.011, 4), "N" => (14.007, 3),
        "O" => (15.999, 2), "F" => (18.998, 1), "Na" => (22.990, 1), "Mg" => (24.305, 2),
        "Al" => (26.982, 3), "Si" => (28.085, 4), "P" => (30.974, 5), "S" => (32.06, 6),
        "Cl" => (35.45, 1), "K" => (39.098, 1), "Ca" => (40.078, 2), "Fe" => (55.845, 3),
        "Zn" => (65.38, 2), "Br" => (79.904, 1), "I" => (126.90, 1), "Se" => (78.971, 2),
        _ => return None,
    })
}
#[derive(Clone)]
struct Atom { sym: String, aromatic: bool, charge: i64, h_explicit: Option<i64> }
struct Mol { atoms: Vec<Atom>, bonds: Vec<(usize, usize, i64, bool)> } // a,b,order,aromatic
fn parse_smiles(s: &str) -> Result<Mol, String> {
    let ch: Vec<char> = s.chars().collect();
    let mut mol = Mol { atoms: Vec::new(), bonds: Vec::new() };
    let mut stack: Vec<usize> = Vec::new();
    let mut rings: std::collections::BTreeMap<char, (usize, Option<i64>)> = Default::default();
    let mut cur: Option<usize> = None;
    let mut pending: Option<i64> = None; // bond order
    let mut i = 0;
    let bond_order = |pending: Option<i64>, a_ar: bool, b_ar: bool| -> (i64, bool) {
        match pending { Some(o) => (o, false), None if a_ar && b_ar => (1, true), None => (1, false) }
    };
    while i < ch.len() {
        let c = ch[i];
        match c {
            '(' => { stack.push(cur.ok_or("branch '(' with no atom before it")?); i += 1; }
            ')' => { cur = Some(stack.pop().ok_or("unbalanced ')' in SMILES")?); pending = None; i += 1; }
            '-' | '=' | '#' | ':' | '~' => { pending = Some(match c { '=' => 2, '#' => 3, _ => 1 }); i += 1; }
            '/' | '\\' => { i += 1; } // stereo bond direction: accepted, not drawn
            '.' => { cur = None; pending = None; i += 1; }
            '1'..='9' | '%' => {
                let digit = if c == '%' { if i + 2 >= ch.len() { return Err("bad % ring closure".into()); }
                    let d = ch[i + 1]; i += 2; d } else { i += 1; c };
                let here = cur.ok_or("ring digit with no atom before it")?;
                if let Some((other, open_pending)) = rings.remove(&digit) {
                    let (o, ar) = bond_order(pending.or(open_pending),
                        mol.atoms[here].aromatic, mol.atoms[other].aromatic);
                    mol.bonds.push((here, other, o, ar));
                } else { rings.insert(digit, (here, pending)); }
                pending = None;
            }
            '[' => {
                let end = ch[i..].iter().position(|&x| x == ']').map(|p| i + p)
                    .ok_or("unterminated '[' in SMILES")?;
                let inside: String = ch[i + 1..end].iter().collect();
                // strip isotope digits, stereo @, H count, charge
                let mut j = 0; let ic: Vec<char> = inside.chars().collect();
                while j < ic.len() && ic[j].is_ascii_digit() { j += 1; }
                if j >= ic.len() { return Err(format!("bad bracket atom [{inside}]")); }
                let aromatic = ic[j].is_ascii_lowercase();
                let mut sym = ic[j].to_ascii_uppercase().to_string(); j += 1;
                if j < ic.len() && ic[j].is_ascii_lowercase() && !aromatic { sym.push(ic[j]); j += 1; }
                let rest: String = ic[j..].iter().collect();
                let h_explicit = if let Some(p) = rest.find('H') {
                    let d: String = rest[p + 1..].chars().take_while(|c| c.is_ascii_digit()).collect();
                    Some(if d.is_empty() { 1 } else { d.parse().unwrap_or(1) })
                } else { Some(0) };
                let charge = if rest.contains('+') { 1 } else if rest.contains('-') { -1 } else { 0 };
                if atomic(&sym).is_none() { return Err(format!("unsupported element '{sym}'")); }
                mol.atoms.push(Atom { sym, aromatic, charge, h_explicit });
                let idx = mol.atoms.len() - 1;
                if let Some(prev) = cur { let (o, ar) = bond_order(pending, mol.atoms[prev].aromatic, aromatic);
                    mol.bonds.push((prev, idx, o, ar)); }
                cur = Some(idx); pending = None; i = end + 1;
            }
            _ if c.is_ascii_alphabetic() => {
                let aromatic = c.is_ascii_lowercase();
                let mut sym = c.to_ascii_uppercase().to_string();
                if !aromatic && i + 1 < ch.len() && ch[i + 1].is_ascii_lowercase() {
                    let two = format!("{}{}", c, ch[i + 1]);
                    if atomic(&two).is_some() { sym = two; i += 1; }
                }
                if atomic(&sym).is_none() { return Err(format!("unsupported element '{sym}' in SMILES")); }
                mol.atoms.push(Atom { sym, aromatic, charge: 0, h_explicit: None });
                let idx = mol.atoms.len() - 1;
                if let Some(prev) = cur { let (o, ar) = bond_order(pending, mol.atoms[prev].aromatic, aromatic);
                    mol.bonds.push((prev, idx, o, ar)); }
                cur = Some(idx); pending = None; i += 1;
            }
            _ => return Err(format!("unexpected character '{c}' in SMILES")),
        }
    }
    if !stack.is_empty() { return Err("unbalanced '(' in SMILES".into()); }
    if !rings.is_empty() { return Err("unclosed ring digit in SMILES".into()); }
    if mol.atoms.is_empty() { return Err("empty SMILES".into()); }
    Ok(mol)
}
fn analyze(mol: &Mol) -> (String, f64, Vec<String>, i64, i64) {
    let n = mol.atoms.len();
    let mut order_sum = vec![0i64; n]; let mut degree = vec![0i64; n];
    for &(a, b, o, ar) in &mol.bonds {
        let eff = if ar { 1 } else { o };
        order_sum[a] += eff; order_sum[b] += eff; degree[a] += 1; degree[b] += 1;
    }
    let mut counts: std::collections::BTreeMap<String, i64> = Default::default();
    let mut mass = 0.0; let mut warn = Vec::new();
    for (i, at) in mol.atoms.iter().enumerate() {
        *counts.entry(at.sym.clone()).or_default() += 1;
        mass += atomic(&at.sym).unwrap().0;
        // implicit hydrogens (simple valence model)
        let valence = match at.sym.as_str() {
            "C" => 4, "N" => if at.charge > 0 { 4 } else { 3 }, "O" => if at.charge < 0 { 1 } else { 2 },
            "S" => if order_sum[i] > 2 { 6 } else { 2 }, "P" => 5, "B" => 3,
            "F" | "Cl" | "Br" | "I" | "H" => 1, _ => atomic(&at.sym).unwrap().1,
        };
        let used = if at.aromatic { degree[i] + if at.sym == "C" { 1 } else { 0 } } else { order_sum[i] };
        let h = match at.h_explicit { Some(h) => h,
            None if at.aromatic => if at.sym == "C" && degree[i] == 2 { 1 } else { 0 },
            None => (valence - used).max(0) };
        if at.h_explicit.is_none() && used > valence {
            warn.push(format!("atom {} ({}) has bond order sum {} exceeding valence {}", i + 1, at.sym, used, valence));
        }
        if h > 0 && at.sym != "H" { *counts.entry("H".into()).or_default() += h; mass += h as f64 * 1.008; }
    }
    // Hill order: C, then H, then alphabetical
    let mut formula = String::new();
    let mut keys: Vec<&String> = counts.keys().collect();
    keys.sort_by_key(|k| if *k == "C" { 0 } else if *k == "H" { 1 } else { 2 });
    for k in keys { let c = counts[k]; formula += k; if c > 1 { formula += &c.to_string(); } }
    let rings = (mol.bonds.len() as i64 - n as i64 + 1).max(0);
    // rotatable: single, non-ring, both ends non-terminal (simple rule, stated in README)
    let in_ring = |a: usize, b: usize| -> bool {
        let mut seen = vec![false; n]; let mut stack = vec![a]; seen[a] = true;
        while let Some(u) = stack.pop() {
            for &(x, y, _, _) in &mol.bonds {
                if (x == a && y == b) || (x == b && y == a) { continue; }
                let v = if x == u { y } else if y == u { x } else { continue };
                if v == b { return true; }
                if !seen[v] { seen[v] = true; stack.push(v); }
            }
        }
        false
    };
    let rotatable = mol.bonds.iter().filter(|&&(a, b, o, ar)|
        o == 1 && !ar && degree[a] > 1 && degree[b] > 1 && !in_ring(a, b)).count() as i64;
    (formula, mass, warn, rings, rotatable)
}
fn layout(mol: &Mol) -> Vec<(f64, f64)> {
    // Ring-first layout: find cycles, place each ring as a regular polygon
    // (sharing fused edges), then BFS-place the rest, then relax.
    let n = mol.atoms.len();
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); n];
    for &(a, b, _, _) in &mol.bonds { adj[a].push(b); adj[b].push(a); }
    // cycle basis via DFS spanning tree + back edges
    let mut parent = vec![usize::MAX; n]; let mut depth = vec![0usize; n];
    let mut order = vec![0usize]; parent[0] = 0;
    let mut tree_edges = std::collections::BTreeSet::new();
    let mut idx = 0;
    while idx < order.len() { let u = order[idx]; idx += 1;
        for &v in &adj[u] { if parent[v] == usize::MAX { parent[v] = u; depth[v] = depth[u] + 1;
            tree_edges.insert((u.min(v), u.max(v))); order.push(v); } } }
    let mut rings: Vec<Vec<usize>> = Vec::new();
    for &(a, b, _, _) in &mol.bonds {
        if tree_edges.contains(&(a.min(b), a.max(b))) { continue; }
        // path a -> b through tree
        let (mut x, mut y) = (a, b);
        let mut pa = vec![x]; let mut pb = vec![y];
        while depth[x] > depth[y] { x = parent[x]; pa.push(x); }
        while depth[y] > depth[x] { y = parent[y]; pb.push(y); }
        while x != y { x = parent[x]; pa.push(x); y = parent[y]; pb.push(y); }
        pb.pop(); pb.reverse(); pa.extend(pb);
        if pa.len() >= 3 && pa.len() <= 8 { rings.push(pa); }
    }
    rings.sort_by_key(|r| r.len());
    let mut pos: Vec<Option<(f64, f64)>> = vec![None; n];
    for ring in &rings {
        let placed: Vec<usize> = ring.iter().copied().filter(|&i| pos[i].is_some()).collect();
        let k = ring.len() as f64;
        let radius = 0.5 / (std::f64::consts::PI / k).sin();
        if placed.is_empty() {
            let cx = pos.iter().flatten().map(|p| p.0).fold(0.0, f64::max) + radius + 0.5;
            for (i, &a) in ring.iter().enumerate() {
                let ang = std::f64::consts::FRAC_PI_2 + i as f64 / k * std::f64::consts::TAU;
                pos[a] = Some((cx + radius * ang.cos(), radius * ang.sin()));
            }
        } else if placed.len() >= 2 {
            // fused ring: build polygon on the shared edge, away from existing atoms
            let (a0, a1) = (placed[0], placed[1]);
            let i0 = ring.iter().position(|&x| x == a0).unwrap();
            let rot: Vec<usize> = (0..ring.len()).map(|i| ring[(i0 + i) % ring.len()]).collect();
            let dir = if rot[1] == a1 { 1.0 } else { -1.0 };
            let seq: Vec<usize> = if dir > 0.0 { rot } else {
                let mut r = vec![rot[0]]; r.extend(rot[1..].iter().rev()); r };
            let (p0, p1) = (pos[seq[0]].unwrap(), pos[seq[1]].unwrap());
            let (ex, ey) = (p1.0 - p0.0, p1.1 - p0.1);
            let el = (ex * ex + ey * ey).sqrt().max(0.01);
            let (ux, uy) = (ex / el, ey / el);
            let apothem = 0.5 / (std::f64::consts::PI / k).tan();
            // two candidate centers; pick the one farther from placed atoms
            let mid = ((p0.0 + p1.0) / 2.0, (p0.1 + p1.1) / 2.0);
            let cand = |sgn: f64| (mid.0 - uy * apothem * sgn, mid.1 + ux * apothem * sgn);
            let score = |c: (f64, f64)| pos.iter().flatten()
                .map(|p| ((p.0 - c.0).powi(2) + (p.1 - c.1).powi(2)).sqrt()).fold(f64::MAX, f64::min);
            let center = if score(cand(1.0)) > score(cand(-1.0)) { cand(1.0) } else { cand(-1.0) };
            let start_ang = (p0.1 - center.1).atan2(p0.0 - center.0);
            let step = std::f64::consts::TAU / k;
            // choose direction so seq[1] lands on p1
            let test = (center.0 + radius * (start_ang + step).cos(), center.1 + radius * (start_ang + step).sin());
            let sgn = if ((test.0 - p1.0).powi(2) + (test.1 - p1.1).powi(2)).sqrt() < 0.3 { 1.0 } else { -1.0 };
            for (i, &a) in seq.iter().enumerate() {
                if pos[a].is_none() {
                    let ang = start_ang + sgn * step * i as f64;
                    pos[a] = Some((center.0 + radius * ang.cos(), center.1 + radius * ang.sin()));
                }
            }
        }
    }
    // BFS-place remaining atoms fanning away from parent
    if pos.iter().all(|p| p.is_none()) { pos[0] = Some((0.0, 0.0)); }
    for _ in 0..n {
        for u in 0..n { if let Some(pu) = pos[u] {
            let kids: Vec<usize> = adj[u].iter().copied().filter(|&v| pos[v].is_none()).collect();
            if kids.is_empty() { continue; }
            let placed_nb: Vec<(f64, f64)> = adj[u].iter().filter_map(|&v| pos[v]).collect();
            let base = if placed_nb.is_empty() { 0.0 } else {
                let (mx, my) = placed_nb.iter().fold((0.0, 0.0), |(x, y), p| (x + p.0, y + p.1));
                (pu.1 - my / placed_nb.len() as f64).atan2(pu.0 - mx / placed_nb.len() as f64) };
            for (i, &v) in kids.iter().enumerate() {
                let off = if kids.len() == 1 { 0.0 }
                    else { (i as f64 / (kids.len() - 1) as f64 - 0.5) * 2.1 };
                let ang = base + off;
                pos[v] = Some((pu.0 + ang.cos(), pu.1 + ang.sin()));
            }
        } }
    }
    let mut pos: Vec<(f64, f64)> = pos.into_iter().enumerate()
        .map(|(i, p)| p.unwrap_or((i as f64 * 1.2, 2.5))).collect();
    // gentle relaxation: bond springs + non-bonded repulsion (rings stay near-regular)
    for _ in 0..250 {
        let mut force = vec![(0.0, 0.0); n];
        for &(a, b, _, _) in &mol.bonds {
            let (dx, dy) = (pos[b].0 - pos[a].0, pos[b].1 - pos[a].1);
            let d = (dx * dx + dy * dy).sqrt().max(0.01);
            let f = (d - 1.0) * 0.10;
            force[a].0 += dx / d * f; force[a].1 += dy / d * f;
            force[b].0 -= dx / d * f; force[b].1 -= dy / d * f;
        }
        for a in 0..n { for b in a + 1..n {
            if adj[a].contains(&b) { continue; }
            let (dx, dy) = (pos[b].0 - pos[a].0, pos[b].1 - pos[a].1);
            let d2 = dx * dx + dy * dy;
            if d2 < 0.72 && d2 > 1e-6 { let d = d2.sqrt(); let f = (0.85 - d) * 0.15;
                force[a].0 -= dx / d * f; force[a].1 -= dy / d * f;
                force[b].0 += dx / d * f; force[b].1 += dy / d * f; }
        } }
        for i in 0..n { pos[i].0 += force[i].0; pos[i].1 += force[i].1; }
    }
    pos
}
fn cpk(sym: &str, mono: bool) -> Rgb {
    if mono { return INK; }
    match sym { "O" => RED, "N" => BLUE, "S" => GOLD, "Cl" | "F" => GREEN,
        "Br" => (153, 27, 27), "P" => ORANGE, "H" => GRAY, _ => INK }
}
fn draw(cv: &mut Cv, mol: &Mol, ox: f64, oy: f64, w: f64, h: f64, mono: bool) {
    let pos = layout(mol);
    let (minx, maxx) = (pos.iter().map(|p| p.0).fold(f64::MAX, f64::min), pos.iter().map(|p| p.0).fold(f64::MIN, f64::max));
    let (miny, maxy) = (pos.iter().map(|p| p.1).fold(f64::MAX, f64::min), pos.iter().map(|p| p.1).fold(f64::MIN, f64::max));
    let sc = ((w - 70.0) / (maxx - minx).max(0.5)).min((h - 70.0) / (maxy - miny).max(0.5)).min(90.0);
    let map = |p: (f64, f64)| (ox + w / 2.0 + (p.0 - (minx + maxx) / 2.0) * sc,
                               oy + h / 2.0 - (p.1 - (miny + maxy) / 2.0) * sc);
    for &(a, b, o, ar) in &mol.bonds {
        let (pa, pb) = (map(pos[a]), map(pos[b]));
        let (dx, dy) = (pb.0 - pa.0, pb.1 - pa.1);
        let d = (dx * dx + dy * dy).sqrt().max(1.0);
        let (nx, ny) = (-dy / d, dx / d);
        let shrink = |p: (f64, f64), q: (f64, f64), t: f64| (p.0 + (q.0 - p.0) * t, p.1 + (q.1 - p.1) * t);
        if ar || o == 1 {
            cv.line(pa.0, pa.1, pb.0, pb.1, INK, 3.0);
            if ar { let (s1, s2) = (shrink(pa, pb, 0.22), shrink(pa, pb, 0.78));
                cv.line(s1.0 + nx * 6.0, s1.1 + ny * 6.0, s2.0 + nx * 6.0, s2.1 + ny * 6.0, INK, 2.2); }
        } else if o == 2 {
            for sgn in [-1.0, 1.0] {
                cv.line(pa.0 + nx * 4.5 * sgn, pa.1 + ny * 4.5 * sgn, pb.0 + nx * 4.5 * sgn, pb.1 + ny * 4.5 * sgn, INK, 2.6);
            }
        } else {
            for off in [-7.0, 0.0, 7.0] {
                cv.line(pa.0 + nx * off, pa.1 + ny * off, pb.0 + nx * off, pb.1 + ny * off, INK, 2.4);
            }
        }
    }
    for (i, at) in mol.atoms.iter().enumerate() {
        if at.sym == "C" && at.h_explicit.is_none() { continue; } // skeletal carbon
        let p = map(pos[i]);
        cv.circle(p.0, p.1, 15.0, WHITE, true, 1.0);
        cv.text_c(p.0, p.1 - 8.0, &at.sym.to_uppercase(), 2.6, cpk(&at.sym, mono));
    }
}
fn run(spec: &J, out_png: &str, svg: Option<&str>) -> Result<(String, i32), String> {
    let mols = spec.arr("molecules");
    if mols.is_empty() { return Err("spec needs molecules[{name,smiles}]".into()); }
    let mono = spec.s("style") == Some("mono");
    let mut parsed = Vec::new(); let mut results = Vec::new(); let mut any_warn = false;
    for m in &mols {
        let name = m.s("name").unwrap_or("molecule").to_string();
        let smiles = m.s("smiles").ok_or("each molecule needs 'smiles'")?.to_string();
        let mol = parse_smiles(&smiles).map_err(|e| format!("{name}: {e}"))?;
        let (formula, mass, warn, rings, rot) = analyze(&mol);
        if !warn.is_empty() { any_warn = true; }
        results.push(format!(r#"{{"name":"{}","smiles":"{}","formula":"{}","molar_mass_g_mol":{},"atoms":{},"bonds":{},"rings":{},"rotatable_bonds":{},"warnings":[{}]}}"#,
            esc(&name), esc(&smiles), formula, num(mass), mol.atoms.len(), mol.bonds.len(), rings, rot, jstrs(&warn)));
        parsed.push((name, formula, mol));
    }
    let n = parsed.len();
    let cols = if n == 1 { 1 } else { 2 };
    let rows = (n + cols - 1) / cols;
    let mut cv = Cv::new(1200, 110 + rows * 420, WHITE);
    cv.title("MOLVERDICT - STRUCTURE", &format!("{} MOLECULE(S)", n));
    for (i, (name, formula, mol)) in parsed.iter().enumerate() {
        let (cx, cy) = ((i % cols) as f64 * 600.0, 80.0 + (i / cols) as f64 * 420.0);
        cv.frame(cx + 16.0, cy + 8.0, 568.0, 396.0, LGRAY, 2.0);
        draw(&mut cv, mol, cx + 16.0, cy + 8.0, 568.0, 330.0, mono);
        cv.text_c(cx + 300.0, cy + 352.0, &format!("{}  {}", name.to_uppercase(), formula), 2.4, INK);
    }
    cv.footer("FOR STUDY/REPORT PICTURES - NOT FOR MEDICAL OR CHEMICAL DECISIONS");
    cv.save_png(out_png)?;
    if let Some(p) = svg {
        // simple SVG for the first molecule
        let mol = &parsed[0].2; let pos = layout(mol);
        let mut body = String::new();
        let map = |q: (f64, f64)| (300.0 + q.0 * 70.0, 220.0 - q.1 * 70.0);
        for &(a, b, o, _) in &mol.bonds { let (pa, pb) = (map(pos[a]), map(pos[b]));
            body += &format!(r##"<line x1="{:.0}" y1="{:.0}" x2="{:.0}" y2="{:.0}" stroke="#111" stroke-width="{}"/>"##, pa.0, pa.1, pb.0, pb.1, o * 2); }
        for (i, at) in mol.atoms.iter().enumerate() { if at.sym != "C" { let p = map(pos[i]);
            body += &format!(r##"<text x="{:.0}" y="{:.0}" font-size="20" text-anchor="middle" font-family="sans-serif">{}</text>"##, p.0, p.1 + 7.0, at.sym); } }
        fs::write(p, format!(r#"<svg xmlns="http://www.w3.org/2000/svg" width="600" height="440" viewBox="0 0 600 440">{}</svg>"#, body))
            .map_err(|e| format!("cannot write {p}: {e}"))?;
    }
    Ok((format!(r#"{{"tool":"molverdict","verdict":"{}","molecules":[{}],"note":"2D depiction + formula/mass from SMILES. No 3D, no reaction prediction. Complex molecules may lay out poorly."}}"#,
        if any_warn { "WARN" } else { "PASS" }, results.join(",")), 0))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("molverdict — SMILES to structure picture + formula/mass (zero-crate Rust)\n\nUSAGE:\n  molverdict draw \"CC(=O)Oc1ccccc1C(=O)O\" --out aspirin.png [--svg aspirin.svg] [--name Aspirin]\n  molverdict grid spec.json --out grid.png\n  molverdict demo [--out grid.png]\n\nSpec: molecules[{{name,smiles}}], style color|mono.");
        return;
    }
    if a[0] == "--version" { println!("molverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("molecule.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "grid" && a.len() > 1 { read_spec(&a[1]) }
        else if a[0] == "draw" && a.len() > 1 {
            parse_json(&format!(r#"{{"molecules":[{{"name":"{}","smiles":"{}"}}],"style":"{}"}}"#,
                esc(&opt(&a, "--name").unwrap_or("Molecule".into())), esc(&a[1]),
                if a.iter().any(|x| x == "--mono") { "mono" } else { "color" })).unwrap()
        } else { die("usage: molverdict draw \"SMILES\" --out x.png | grid spec.json | demo"); };
    match run(&spec, &out, opt(&a, "--svg").as_deref()) {
        Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
