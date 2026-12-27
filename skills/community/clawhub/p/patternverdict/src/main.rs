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

// patternverdict — sewing block drafting from measurements (zero-crate Rust).
// Standard block-drafting proportions; starting block, not a fit guarantee.
const DEMO: &str = r#"{"garment":"shirt","measurements_cm":{"chest":96,"waist":84,"hip":98,
 "length":72,"sleeve":60,"shoulder":44,"inseam":76},"ease_cm":8,"seam_allowance_cm":1.5,
 "fabric_width_cm":114,"paper":"A4","sizes":["S","M","L","XL"]}"#;

struct Piece { name: String, cut: i64, pts: Vec<(f64, f64)> } // cm, origin top-left
impl Piece {
    fn w(&self) -> f64 { self.pts.iter().map(|p| p.0).fold(0.0, f64::max) }
    fn h(&self) -> f64 { self.pts.iter().map(|p| p.1).fold(0.0, f64::max) }
}
fn draft(garment: &str, m: &J, ease: f64, seam: f64) -> Result<Vec<Piece>, String> {
    let g = |k: &str| m.f(k).ok_or_else(|| format!("measurements_cm.{k} is required for {garment}"));
    let s = seam;
    let mut v: Vec<Piece> = Vec::new();
    match garment {
        "shirt" => {
            let (chest, len, sleeve, shoulder) = (g("chest")?, g("length")?, g("sleeve")?, g("shoulder")?);
            let waist = m.f("waist").unwrap_or(chest - 12.0);
            let qw = (chest + ease) / 4.0;           // quarter chest width
            let ww = (waist + ease) / 4.0;
            let arm = chest / 4.0 + 2.0;             // armhole depth (standard block rule)
            let neck = chest / 12.0 + 1.0;
            for (name, neck_d) in [("Shirt front", neck * 1.15), ("Shirt back", neck * 0.35)] {
                v.push(Piece { name: name.into(), cut: 1, pts: vec![
                    (s, s + neck_d), (s + neck, s), (s + shoulder / 2.0, s + 3.0),
                    (s + qw, s + arm), (s + ww.max(qw - 3.0), s + len * 0.55),
                    (s + qw, s + len), (s, s + len)] });
            }
            let cap = arm * 0.75; let sw = (chest / 5.0 + 8.0) / 2.0; // sleeve half-width
            v.push(Piece { name: "Sleeve".into(), cut: 2, pts: vec![
                (s, s + cap), (s + sw, s), (s + sw * 2.0, s + cap),
                (s + sw * 1.7, s + sleeve), (s + sw * 0.3, s + sleeve)] });
        }
        "dress" => {
            let (chest, waist, hip, len) = (g("chest")?, g("waist")?, g("hip")?, g("length")?);
            let qw = (chest + ease) / 4.0; let ww = (waist + ease * 0.6) / 4.0; let hw = (hip + ease) / 4.0;
            let bodice = len * 0.42; let arm = chest / 4.0 + 1.0; let neck = chest / 12.0 + 0.5;
            for (name, nd) in [("Bodice front", neck * 1.3), ("Bodice back", neck * 0.4)] {
                v.push(Piece { name: name.into(), cut: 1, pts: vec![
                    (s, s + nd), (s + neck, s), (s + qw * 0.85, s + 2.5), (s + qw, s + arm),
                    (s + ww, s + bodice), (s, s + bodice)] });
            }
            let skirt = len - bodice;
            v.push(Piece { name: "Skirt front".into(), cut: 1, pts: vec![
                (s, s), (s + ww, s), (s + hw, s + skirt * 0.35), (s + hw * 1.12, s + skirt), (s, s + skirt)] });
            v.push(Piece { name: "Skirt back".into(), cut: 1, pts: vec![
                (s, s), (s + ww, s), (s + hw, s + skirt * 0.35), (s + hw * 1.08, s + skirt), (s, s + skirt)] });
        }
        "pants" => {
            let (waist, hip, inseam) = (g("waist")?, g("hip")?, g("inseam")?);
            let ww = (waist + ease * 0.5) / 4.0; let hw = (hip + ease) / 4.0;
            let rise = hip / 4.0 + 4.0; let leg = inseam + rise;
            let hem = hw * 0.62;
            for (name, ext) in [("Pants front", 0.0), ("Pants back", 2.5)] {
                v.push(Piece { name: name.into(), cut: 2, pts: vec![
                    (s, s), (s + ww + ext * 0.4, s), (s + hw + ext, s + rise * 0.7),
                    (s + hw * 0.55 + ext, s + rise), (s + hem + ext * 0.5, s + leg),
                    (s + (hw - hem) * 0.3, s + leg), (s, s + rise * 0.75)] });
            }
        }
        _ => return Err(format!("garment '{garment}' not supported; use shirt|dress|pants")),
    }
    Ok(v)
}
fn grade(base: &J, garment: &str, sizes: &[String]) -> String {
    // Standard grade steps (cm) around the given size = M.
    let steps: Vec<(&str, f64)> = vec![("XS", -8.0), ("S", -4.0), ("M", 0.0), ("L", 4.0), ("XL", 8.0), ("XXL", 12.0)];
    let mut rows = Vec::new();
    for sz in sizes {
        if let Some((_, d)) = steps.iter().find(|(n, _)| n == &sz.as_str()) {
            let get = |k: &str| base.f(k).map(|v| num(v + d)).unwrap_or("null".into());
            rows.push(format!(r#"{{"size":"{}","chest_cm":{},"waist_cm":{},"hip_cm":{}}}"#, sz, get("chest"), get("waist"), get("hip")));
        }
    }
    let _ = garment; rows.join(",")
}
fn write_svg(pieces: &[Piece], path: &str) -> Result<(), String> {
    // true scale: 1 unit = 1 mm
    let mut x = 10.0; let mut body = String::new(); let mut maxh = 0.0f64;
    for p in pieces {
        let pts: Vec<String> = p.pts.iter().map(|&(px, py)| format!("{:.1},{:.1}", x + px * 10.0, 10.0 + py * 10.0)).collect();
        body += &format!(r##"<polygon points="{}" fill="none" stroke="#111" stroke-width="0.7"/><text x="{:.0}" y="{:.0}" font-size="9" font-family="sans-serif">{} x{}</text>"##,
            pts.join(" "), x + 4.0, 26.0, esc(&p.name), p.cut);
        maxh = maxh.max(p.h() * 10.0); x += p.w() * 10.0 + 20.0;
    }
    let svg = format!(r#"<svg xmlns="http://www.w3.org/2000/svg" width="{:.0}mm" height="{:.0}mm" viewBox="0 0 {:.0} {:.0}">{}</svg>"#,
        x / 10.0, (maxh + 20.0) / 10.0, x, maxh + 20.0, body);
    fs::write(path, svg).map_err(|e| format!("cannot write {path}: {e}"))
}
fn write_pdf(pieces: &[Piece], path: &str, paper: &str) -> Result<(), String> {
    // Tiled vector PDF, true scale (72pt = 25.4mm), 10mm overlap margin, 10cm test square p.1
    let (pw, ph) = if paper.eq_ignore_ascii_case("letter") { (612.0, 792.0) } else { (595.0, 842.0) };
    let mm = 72.0 / 25.4; let margin = 12.0 * mm;
    let total_w = pieces.iter().map(|p| p.w()).sum::<f64>() + pieces.len() as f64 * 2.0;
    let total_h = pieces.iter().map(|p| p.h()).fold(0.0, f64::max);
    let cols = ((total_w * 10.0 * mm) / (pw - 2.0 * margin)).ceil().max(1.0) as usize;
    let rows = ((total_h * 10.0 * mm) / (ph - 2.0 * margin)).ceil().max(1.0) as usize;
    // piece offsets in cm
    let mut offs = Vec::new(); let mut x = 0.0;
    for p in pieces { offs.push(x); x += p.w() + 2.0; }
    let mut objs: Vec<String> = Vec::new();
    let npages = cols * rows;
    let mut page_ids = Vec::new();
    for r in 0..rows { for c in 0..cols {
        let (ox, oy) = (c as f64 * (pw - 2.0 * margin), r as f64 * (ph - 2.0 * margin));
        let mut s = String::from("0.7 w 0 0 0 RG\n");
        for (pi, p) in pieces.iter().enumerate() {
            for (i, &(px, py)) in p.pts.iter().enumerate() {
                let X = margin + (offs[pi] + px) * 10.0 * mm - ox;
                let Y = ph - margin - py * 10.0 * mm + oy;
                s += &format!("{:.1} {:.1} {}\n", X, Y, if i == 0 { "m" } else { "l" });
            }
            s += "h S\n";
            let lx = margin + offs[pi] * 10.0 * mm - ox + 6.0;
            let ly = ph - margin - 14.0 + oy;
            if lx > 0.0 && lx < pw && ly > 0.0 && ly < ph {
                s += &format!("BT /F1 11 Tf {:.0} {:.0} Td ({} x{}) Tj ET\n", lx, ly, p.name.replace('(', ""), p.cut);
            }
        }
        if r == 0 && c == 0 { // 10 cm test square + warning
            let t = 100.0 * mm;
            s += &format!("{m:.0} {y:.0} {t:.0} {t:.0} re S\nBT /F1 10 Tf {m:.0} {y2:.0} Td (TEST SQUARE 10x10 cm - measure before cutting. Make a muslin/toile first.) Tj ET\n",
                m = margin, y = margin, t = t, y2 = margin - 14.0);
        }
        s += &format!("BT /F1 10 Tf {:.0} 18 Td (patternverdict page {} of {} - row {} col {} - align overlap marks) Tj ET\n",
            margin, r * cols + c + 1, npages, r + 1, c + 1);
        objs.push(format!("<< /Length {} >>\nstream\n{}endstream", s.len(), s));
        page_ids.push(objs.len()); // 1-based after header objs added later; fixed below
    } }
    // assemble: 1 catalog, 2 pages, 3 font, then per page: page obj + content obj
    let mut out = String::from("%PDF-1.4\n");
    let mut offsets: Vec<usize> = Vec::new();
    let mut add = |out: &mut String, offsets: &mut Vec<usize>, body: &str| {
        offsets.push(out.len());
        out.push_str(&format!("{} 0 obj\n{}\nendobj\n", offsets.len(), body));
    };
    add(&mut out, &mut offsets, "<< /Type /Catalog /Pages 2 0 R >>");
    let kids: Vec<String> = (0..npages).map(|i| format!("{} 0 R", 4 + i * 2)).collect();
    add(&mut out, &mut offsets, &format!("<< /Type /Pages /Kids [{}] /Count {} >>", kids.join(" "), npages));
    add(&mut out, &mut offsets, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
    for (i, content) in objs.iter().enumerate() {
        add(&mut out, &mut offsets, &format!(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw:.0} {ph:.0}] /Resources << /Font << /F1 3 0 R >> >> /Contents {} 0 R >>", 5 + i * 2));
        add(&mut out, &mut offsets, content);
    }
    let xref = out.len();
    out += &format!("xref\n0 {}\n0000000000 65535 f \n", offsets.len() + 1);
    for o in &offsets { out += &format!("{:010} 00000 n \n", o); }
    out += &format!("trailer\n<< /Size {} /Root 1 0 R >>\nstartxref\n{}\n%%EOF\n", offsets.len() + 1, xref);
    fs::write(path, out).map_err(|e| format!("cannot write {path}: {e}"))?;
    Ok(())
}
fn run(spec: &J, out_png: &str, svg: Option<&str>, pdf: Option<&str>) -> Result<(String, i32), String> {
    let garment = spec.s("garment").ok_or("missing field 'garment' (shirt|dress|pants)")?.to_string();
    let m = spec.obj("measurements_cm");
    for k in ["chest", "waist", "hip", "length", "sleeve", "shoulder", "inseam"] {
        if let Some(v) = m.f(k) { pos(v, &format!("measurements_cm.{k}"))?; }
    }
    let ease = spec.f("ease_cm").unwrap_or(6.0);
    let seam = nonneg(spec.f("seam_allowance_cm").unwrap_or(1.5), "seam_allowance_cm")?;
    let fabric_w = pos(spec.f("fabric_width_cm").unwrap_or(114.0), "fabric_width_cm")?;
    let pieces = draft(&garment, &m, ease, seam)?;
    let mut warn: Vec<String> = Vec::new();
    if seam == 0.0 { warn.push("seam_allowance_cm is 0: pieces have no seam allowance".into()); }
    if let (Some(c), Some(w)) = (m.f("chest"), m.f("waist")) {
        if w > c + 25.0 { warn.push(format!("waist {w}cm is far larger than chest {c}cm; check measurements")); } }
    // nesting: shelf packing across fabric width (pieces repeated by cut count)
    let mut items: Vec<(f64, f64, String)> = Vec::new();
    for p in &pieces { for _ in 0..p.cut { items.push((p.w(), p.h(), p.name.clone())); } }
    items.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());
    let mut shelves: Vec<(f64, f64)> = Vec::new(); // (used_w, shelf_h)
    let mut placed: Vec<(f64, f64, f64, f64, String)> = Vec::new();
    for (w, h, name) in &items {
        if *w > fabric_w { warn.push(format!("piece '{name}' is {w:.0}cm wide, wider than fabric {fabric_w:.0}cm")); }
        let mut done = false;
        let mut ybase = 0.0;
        for sh in shelves.iter_mut() {
            if sh.0 + w <= fabric_w && *h <= sh.1 {
                placed.push((sh.0, ybase, *w, *h, name.clone())); sh.0 += w + 1.0; done = true; break; }
            ybase += sh.1 + 1.0;
        }
        if !done { placed.push((0.0, ybase, *w, *h, name.clone())); shelves.push((w + 1.0, *h)); }
    }
    let fabric_len_cm: f64 = shelves.iter().map(|s| s.1 + 1.0).sum();
    // PNG: pieces row (top) + nesting (bottom)
    let mut cv = Cv::new(1200, 950, WHITE);
    cv.title("PATTERNVERDICT", &format!("{}  EASE {} CM  SEAM {} CM  FABRIC {:.2} M OF {} CM",
        garment.to_uppercase(), num(ease), num(seam), fabric_len_cm / 100.0, num(fabric_w)));
    let total_w: f64 = pieces.iter().map(|p| p.w() + 3.0).sum();
    let max_h = pieces.iter().map(|p| p.h()).fold(0.0, f64::max);
    let sc = (1140.0 / total_w).min(430.0 / max_h);
    let mut x = 30.0;
    let cols = [BLUE, TEAL, PURPLE, ORANGE, GREEN, RED];
    for (i, p) in pieces.iter().enumerate() {
        let pts: Vec<(f64, f64)> = p.pts.iter().map(|&(px, py)| (x + px * sc, 95.0 + py * sc)).collect();
        cv.poly(&pts, cols[i % cols.len()], 2.5, true);
        // grain line
        let gx = x + p.w() * sc / 2.0;
        cv.line(gx, 105.0, gx, 95.0 + p.h() * sc - 10.0, GRAY, 1.5);
        cv.poly(&[(gx - 6.0, 118.0), (gx, 104.0), (gx + 6.0, 118.0)], GRAY, 1.5, false);
        cv.text_c(x + p.w() * sc / 2.0, 95.0 + p.h() * sc + 8.0, &format!("{} X{}", p.name.to_uppercase(), p.cut), 1.8, INK);
        cv.text_c(x + p.w() * sc / 2.0, 95.0 + p.h() * sc + 28.0, &format!("{:.0}X{:.0} CM", p.w(), p.h()), 1.6, GRAY);
        x += (p.w() + 3.0) * sc;
    }
    // nesting
    let ny = 630.0; let nsc = (760.0 / fabric_w).min(230.0 / fabric_len_cm.max(1.0));
    cv.text(30.0, ny - 24.0, "FABRIC NESTING (ESTIMATE)", 2.0, INK);
    cv.frame(30.0, ny, fabric_w * nsc, fabric_len_cm * nsc, INK, 2.0);
    for (i, (px, py, w, h, _)) in placed.iter().enumerate() {
        cv.rect(30.0 + px * nsc + 1.0, ny + py * nsc + 1.0, w * nsc - 2.0, h * nsc - 2.0, cols[i % cols.len()]);
    }
    cv.text(830.0, ny, &format!("FABRIC: {:.2} M", fabric_len_cm / 100.0), 2.2, INK);
    cv.text(830.0, ny + 36.0, &format!("WIDTH: {} CM", num(fabric_w)), 2.2, INK);
    cv.footer("STARTING BLOCK ONLY - SEW A MUSLIN/TOILE BEFORE CUTTING GOOD FABRIC");
    cv.save_png(out_png)?;
    if let Some(p) = svg { write_svg(&pieces, p)?; }
    if let Some(p) = pdf { write_pdf(&pieces, p, spec.s("paper").unwrap_or("A4"))?; }
    let sizes: Vec<String> = spec.arr("sizes").iter().filter_map(|v| if let J::Str(s) = v { Some(s.clone()) } else { None }).collect();
    let pj: Vec<String> = pieces.iter().map(|p| format!(
        r#"{{"name":"{}","width_cm":{},"height_cm":{},"cut_count":{}}}"#, esc(&p.name), num(p.w()), num(p.h()), p.cut)).collect();
    let js = format!(r#"{{"tool":"patternverdict","verdict":"{}","garment":"{}","pieces":[{}],"fabric_length_m":{},"fabric_width_cm":{},"grading":[{}],"warnings":[{}],"note":"Starting block from standard drafting proportions; not a fit guarantee. Sew a muslin/toile first. PDF page 1 has a 10x10cm test square - measure it before cutting."}}"#,
        if warn.is_empty() { "PASS" } else { "WARN" }, garment, pj.join(","), num(fabric_len_cm / 100.0),
        num(fabric_w), grade(&m, &garment, &sizes), jstrs(&warn));
    Ok((js, 0))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("patternverdict — sewing pattern drafting from measurements (zero-crate Rust)\n\nUSAGE:\n  patternverdict draft spec.json --out pattern.png [--svg pattern.svg] [--pdf pages.pdf]\n  patternverdict demo [--out pattern.png] [--svg pattern.svg] [--pdf pages.pdf]\n\nSpec: garment shirt|dress|pants, measurements_cm{{chest,waist,hip,length,\nsleeve,shoulder,inseam}}, ease_cm, seam_allowance_cm, fabric_width_cm,\npaper A4|Letter, sizes [S,M,L,XL]. SVG/PDF are true scale (mm).");
        return;
    }
    if a[0] == "--version" { println!("patternverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("pattern.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "draft" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: patternverdict draft spec.json --out pattern.png | patternverdict demo"); };
    match run(&spec, &out, opt(&a, "--svg").as_deref(), opt(&a, "--pdf").as_deref()) {
        Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
