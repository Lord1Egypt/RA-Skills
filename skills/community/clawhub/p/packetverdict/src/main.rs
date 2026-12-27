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

// packetverdict — subnet math + topology/ping simulation (zero-crate Rust).
// Learning/planning simulation: no OSPF/VLAN/NAT/firewall behaviour.
const DEMO: &str = r#"{"devices":[
 {"name":"PC1","type":"pc","ip":"192.168.1.10","cidr":24,"gateway":"192.168.1.1"},
 {"name":"PC2","type":"pc","ip":"192.168.1.11","cidr":24,"gateway":"192.168.1.1"},
 {"name":"SW1","type":"switch"},
 {"name":"R1","type":"router","ip":"192.168.1.1","cidr":24},
 {"name":"Server","type":"server","ip":"192.168.2.10","cidr":24,"gateway":"192.168.2.1"},
 {"name":"R1-LAN2","type":"router","ip":"192.168.2.1","cidr":24}],
 "links":[{"a":"PC1","b":"SW1"},{"a":"PC2","b":"SW1"},{"a":"SW1","b":"R1"},
          {"a":"R1","b":"R1-LAN2"},{"a":"R1-LAN2","b":"Server"}],
 "subnet_split":{"network":"192.168.1.0/24","new_prefix":26},
 "test_ping":{"from":"PC1","to":"Server"}}"#;

fn parse_ip(s: &str) -> Result<u32, String> {
    let parts: Vec<&str> = s.split('.').collect();
    if parts.len() != 4 { return Err(format!("'{s}' is not a valid IPv4 address")); }
    let mut v = 0u32;
    for p in parts {
        let n: u32 = p.parse().map_err(|_| format!("'{s}' is not a valid IPv4 address"))?;
        if n > 255 || (p.len() > 1 && p.starts_with('0')) { return Err(format!("'{s}' is not a valid IPv4 address")); }
        v = (v << 8) | n;
    }
    Ok(v)
}
fn ip_str(v: u32) -> String { format!("{}.{}.{}.{}", v >> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255) }
fn mask(prefix: u32) -> u32 { if prefix == 0 { 0 } else { u32::MAX << (32 - prefix) } }
fn subnet_info(network: u32, prefix: u32) -> String {
    let net = network & mask(prefix);
    let bcast = net | !mask(prefix);
    let hosts = if prefix >= 31 { 0 } else { (1u64 << (32 - prefix)) - 2 };
    format!(r#"{{"network":"{}/{}","broadcast":"{}","first_host":"{}","last_host":"{}","usable_hosts":{}}}"#,
        ip_str(net), prefix, ip_str(bcast),
        if hosts > 0 { ip_str(net + 1) } else { "-".into() },
        if hosts > 0 { ip_str(bcast - 1) } else { "-".into() }, hosts)
}
struct Dev { name: String, kind: String, ip: Option<u32>, cidr: u32, gateway: Option<u32> }
fn run(spec: &J, out_png: &str) -> Result<(String, i32), String> {
    let devs_json = spec.arr("devices");
    if devs_json.is_empty() { return Err("spec needs devices[{name,type,ip,cidr,gateway}]".into()); }
    let mut devs: Vec<Dev> = Vec::new();
    for d in &devs_json {
        let name = d.s("name").ok_or("each device needs 'name'")?.to_string();
        if devs.iter().any(|x| x.name == name) { return Err(format!("duplicate device name '{name}'")); }
        let ip = match d.s("ip") { Some(s) => Some(parse_ip(s)?), None => None };
        let cidr = d.f("cidr").unwrap_or(24.0) as u32;
        if cidr > 32 { return Err(format!("device '{name}' cidr /{cidr} invalid (0..32)")); }
        let gateway = match d.s("gateway") { Some(s) => Some(parse_ip(s)?), None => None };
        devs.push(Dev { name, kind: d.s("type").unwrap_or("pc").to_string(), ip, cidr, gateway });
    }
    let idx = |name: &str| devs.iter().position(|d| d.name == name);
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); devs.len()];
    let mut links: Vec<(usize, usize)> = Vec::new();
    for l in spec.arr("links") {
        let (a, b) = (l.s("a").ok_or("link needs 'a'")?, l.s("b").ok_or("link needs 'b'")?);
        let (ia, ib) = (idx(a).ok_or_else(|| format!("link refers to unknown device '{a}'"))?,
                        idx(b).ok_or_else(|| format!("link refers to unknown device '{b}'"))?);
        if ia == ib { return Err(format!("link from '{a}' to itself")); }
        adj[ia].push(ib); adj[ib].push(ia); links.push((ia, ib));
    }
    let mut issues: Vec<String> = Vec::new(); let mut fail = false;
    // duplicate IPs, gateway checks, network/broadcast misuse
    for i in 0..devs.len() {
        if let Some(ip) = devs[i].ip {
            for j in i + 1..devs.len() {
                if devs[j].ip == Some(ip) {
                    issues.push(format!("duplicate IP {} on {} and {}", ip_str(ip), devs[i].name, devs[j].name));
                    fail = true;
                }
            }
            let net = ip & mask(devs[i].cidr);
            let bcast = net | !mask(devs[i].cidr);
            if ip == net && devs[i].cidr < 31 { issues.push(format!("{} uses network address {}", devs[i].name, ip_str(ip))); fail = true; }
            if ip == bcast && devs[i].cidr < 31 { issues.push(format!("{} uses broadcast address {}", devs[i].name, ip_str(ip))); fail = true; }
            if let Some(gw) = devs[i].gateway {
                if gw & mask(devs[i].cidr) != net {
                    issues.push(format!("{} gateway {} is outside its subnet {}/{}", devs[i].name, ip_str(gw), ip_str(net), devs[i].cidr));
                    fail = true;
                }
                if gw == ip { issues.push(format!("{} gateway equals its own IP", devs[i].name)); fail = true; }
            }
        }
    }
    // subnets present
    let mut subnets: Vec<String> = Vec::new();
    let mut seen_nets: Vec<(u32, u32)> = Vec::new();
    for d in &devs { if let Some(ip) = d.ip {
        let net = (ip & mask(d.cidr), d.cidr);
        if !seen_nets.contains(&net) { seen_nets.push(net); subnets.push(subnet_info(net.0, net.1)); }
    } }
    // optional subnet split exercise
    let mut split_json = String::new();
    if let Some(sp) = spec.get("subnet_split") {
        let net_s = sp.s("network").ok_or("subnet_split.network required")?;
        let (ip_s, pfx_s) = net_s.split_once('/').ok_or("subnet_split.network must look like 192.168.1.0/24")?;
        let base = parse_ip(ip_s)?;
        let pfx: u32 = pfx_s.parse().map_err(|_| "bad prefix in subnet_split.network")?;
        let new_pfx = sp.f("new_prefix").ok_or("subnet_split.new_prefix required")? as u32;
        if new_pfx < pfx || new_pfx > 32 { return Err("subnet_split.new_prefix must be >= network prefix and <= 32".into()); }
        let count = 1u64 << (new_pfx - pfx);
        if count > 256 { return Err(format!("split would make {count} subnets; cap is 256 for display")); }
        let size = 1u64 << (32 - new_pfx);
        let start = (base & mask(pfx)) as u64;
        let parts: Vec<String> = (0..count).map(|i| subnet_info((start + i * size) as u32, new_pfx)).collect();
        split_json = format!(r#","subnet_split":{{"from":"{}","count":{},"subnets":[{}]}}"#, esc(net_s), count, parts.join(","));
    }
    // ping path: BFS over links, with IP-layer reasoning
    let mut path_names: Vec<String> = Vec::new();
    let mut ping_json = String::new();
    if let Some(tp) = spec.get("test_ping") {
        let (from, to) = (tp.s("from").ok_or("test_ping.from required")?, tp.s("to").ok_or("test_ping.to required")?);
        let (ia, ib) = (idx(from).ok_or_else(|| format!("unknown device '{from}'"))?,
                        idx(to).ok_or_else(|| format!("unknown device '{to}'"))?);
        // BFS
        let mut prev = vec![usize::MAX; devs.len()]; let mut queue = vec![ia]; prev[ia] = ia;
        while let Some(u) = queue.first().copied() { queue.remove(0);
            if u == ib { break; }
            for &v in &adj[u] { if prev[v] == usize::MAX { prev[v] = u; queue.push(v); } } }
        let mut reason: String;
        let reachable;
        if prev[ib] == usize::MAX {
            reachable = false; reason = format!("no link path from {from} to {to}");
        } else {
            let mut path = vec![ib]; let mut cur = ib;
            while cur != ia { cur = prev[cur]; path.push(cur); }
            path.reverse();
            path_names = path.iter().map(|&i| devs[i].name.clone()).collect();
            // IP reasoning
            let (da, db) = (&devs[ia], &devs[ib]);
            match (da.ip, db.ip) {
                (Some(ipa), Some(ipb)) => {
                    let same = ipa & mask(da.cidr) == ipb & mask(da.cidr)
                        && ipb & mask(db.cidr) == ipa & mask(db.cidr);
                    let has_router = path.iter().any(|&i| devs[i].kind == "router");
                    if same { reachable = true; reason = "same subnet, direct delivery".into(); }
                    else if da.gateway.is_none() { reachable = false;
                        reason = format!("different subnets but {from} has no gateway"); }
                    else if !has_router { reachable = false;
                        reason = "different subnets but no router on the path".into(); }
                    else { reachable = true;
                        reason = format!("different subnets, routed via gateway {}", ip_str(da.gateway.unwrap())); }
                }
                _ => { reachable = false; reason = "source or destination has no IP address".into(); }
            }
        }
        if !reachable { fail = true; }
        ping_json = format!(r#","ping":{{"from":"{}","to":"{}","reachable":{},"reason":"{}"}}"#,
            esc(from), esc(to), reachable, esc(&reason));
        let _ = &mut reason;
    }
    let verdict = if fail { "FAIL" } else if !issues.is_empty() { "WARN" } else { "PASS" };
    // ---- topology PNG (circular layout) ----
    let mut cv = Cv::new(1250, 860, WHITE);
    cv.title("PACKETVERDICT - TOPOLOGY", &format!("VERDICT {}  {} DEVICES  {} SUBNET(S)", verdict, devs.len(), subnets.len()));
    let (cx, cy, r) = (440.0, 470.0, 300.0);
    let n = devs.len();
    let pos: Vec<(f64, f64)> = (0..n).map(|i| {
        if n == 1 { (cx, cy) } else {
            let a = -std::f64::consts::FRAC_PI_2 + i as f64 / n as f64 * std::f64::consts::TAU;
            (cx + r * a.cos(), cy + r * a.sin())
        } }).collect();
    for &(a, b) in &links { cv.line(pos[a].0, pos[a].1, pos[b].0, pos[b].1, GRAY, 2.5); }
    // highlight ping path
    for w in path_names.windows(2) {
        if let (Some(a), Some(b)) = (idx(&w[0]), idx(&w[1])) {
            cv.line(pos[a].0, pos[a].1, pos[b].0, pos[b].1, ORANGE, 5.0);
        }
    }
    for (i, d) in devs.iter().enumerate() {
        let (x, y) = pos[i];
        let color = match d.kind.as_str() { "router" => PURPLE, "switch" => TEAL, "server" => BLUE, _ => INK };
        cv.circle(x, y, 34.0, WHITE, true, 1.0);
        cv.circle(x, y, 34.0, color, false, 3.0);
        cv.text_c(x, y - 16.0, &d.kind.to_uppercase(), 1.6, color);
        cv.text_c(x, y + 2.0, &d.name.to_uppercase(), 1.9, INK);
        if let Some(ip) = d.ip { cv.text_c(x, y + 42.0, &format!("{}/{}", ip_str(ip), d.cidr), 1.6, GRAY); }
    }
    let mut ly = 120.0;
    cv.text(880.0, ly, "SUBNETS", 2.4, INK); ly += 36.0;
    for (net, pfx) in &seen_nets {
        let hosts = if *pfx >= 31 { 0 } else { (1u64 << (32 - pfx)) - 2 };
        cv.text(880.0, ly, &format!("{}/{}", ip_str(*net), pfx), 1.9, INK); ly += 26.0;
        cv.text(880.0, ly, &format!("{} HOSTS", hosts), 1.6, GRAY); ly += 34.0;
    }
    if !path_names.is_empty() {
        ly += 10.0;
        cv.text(880.0, ly, "PING PATH", 2.2, ORANGE); ly += 32.0;
        for p in &path_names { cv.text(880.0, ly, &format!("> {}", p.to_uppercase()), 1.9, INK); ly += 28.0; }
    }
    if let Some(first) = issues.first() {
        cv.text(40.0, 806.0, &format!("ISSUE: {}", first.to_uppercase()), 1.8, RED);
    }
    cv.footer("SIMULATION FOR LEARNING/PLANNING - NO OSPF/VLAN/NAT/FIREWALL MODELLED");
    cv.save_png(out_png)?;
    let js = format!(r#"{{"tool":"packetverdict","verdict":"{}","subnets":[{}],"path":[{}],"issues":[{}]{}{},"note":"Subnet math is exact; routing model is simple (same subnet / gateway+router on path). OSPF, VLAN, NAT and firewalls are not modelled."}}"#,
        verdict, subnets.join(","), jstrs(&path_names), jstrs(&issues), split_json, ping_json);
    Ok((js, if fail { 1 } else { 0 }))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("packetverdict — subnet math + topology/ping simulation (zero-crate Rust)\n\nUSAGE:\n  packetverdict simulate spec.json --out topology.png\n  packetverdict demo [--out topology.png]\n\nSpec: devices[{{name,type,ip,cidr,gateway}}], links[{{a,b}}],\nsubnet_split{{network,new_prefix}} optional, test_ping{{from,to}} optional.");
        return;
    }
    if a[0] == "--version" { println!("packetverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("topology.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "simulate" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: packetverdict simulate spec.json --out topology.png | packetverdict demo"); };
    match run(&spec, &out) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
