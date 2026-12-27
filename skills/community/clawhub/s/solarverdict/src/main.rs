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

// solarverdict — rooftop solar layout + yield estimate for AI agents.
// Every number comes from the spec; no weather data is invented.
const DEMO: &str = r#"{"roof":{"width_m":10,"length_m":11.15,"tilt_deg":15,"azimuth_deg":180,
 "obstacles":[{"x":8,"y":8,"w":1.6,"l":1.6},{"x":0,"y":9.5,"w":2.2,"l":1.65}]},
 "panel":{"watt":550,"width_m":1.13,"length_m":2.28},"location":{"lat":23.81,"lon":90.41},
 "peak_sun_hours_per_day":4.5,"system_loss_percent":18,"tariff_per_kwh":10.5,
 "total_cost":1100000,"monthly_bill_kwh":1700,"inverter_watt":12000,"currency":"BDT"}"#;

fn layout(rw: f64, rl: f64, pw: f64, pl: f64, tilt: f64, lat: f64, obs: &[J], gap: f64)
    -> (Vec<(f64, f64, f64, f64)>, f64) {
    // Row pitch: projected panel length + shadow gap from winter-noon sun.
    // Winter noon elevation ~ 90 - |lat| - 23.44 (standard approximation).
    let elev = (90.0 - lat.abs() - 23.44).max(5.0).to_radians();
    let t = tilt.to_radians();
    let pitch = pl * t.cos() + pl * t.sin() / elev.tan() + gap;
    let mut out = Vec::new();
    let mut y = 0.3;
    while y + pl * t.cos() <= rl - 0.29 {
        let mut x = 0.3;
        while x + pw <= rw - 0.29 {
            let d = pl * t.cos();
            if !obs.iter().any(|o| overlap(x, y, pw, d, o)) { out.push((x, y, pw, d)); }
            x += pw + gap;
        }
        y += pitch.max(pl * t.cos() + gap);
    }
    (out, pitch)
}

fn run(spec: &J, out_png: &str) -> Result<(String, i32), String> {
    let roof = spec.obj("roof"); let panel = spec.obj("panel"); let loc = spec.obj("location");
    let rw = pos(roof.req("width_m")?, "roof.width_m")?;
    let rl = pos(roof.req("length_m")?, "roof.length_m")?;
    let tilt = roof.f("tilt_deg").unwrap_or(15.0);
    let az = roof.f("azimuth_deg").unwrap_or(180.0);
    let pwatt = pos(panel.req("watt")?, "panel.watt")?;
    let pw = pos(panel.req("width_m")?, "panel.width_m")?;
    let pl = pos(panel.req("length_m")?, "panel.length_m")?;
    let lat = loc.f("lat").unwrap_or(0.0); let lon = loc.f("lon").unwrap_or(0.0);
    if !(-90.0..=90.0).contains(&lat) { return Err(format!("location.lat {lat} out of range -90..90")); }
    if !(-180.0..=180.0).contains(&lon) { return Err(format!("location.lon {lon} out of range -180..180")); }
    let psh = pos(spec.req("peak_sun_hours_per_day")?, "peak_sun_hours_per_day")?;
    let loss = spec.f("system_loss_percent").unwrap_or(0.0);
    if !(0.0..90.0).contains(&loss) { return Err("system_loss_percent must be 0..90".into()); }
    let obs = roof.arr("obstacles");
    let gap = spec.f("panel_gap_m").unwrap_or(0.05);
    let (port, pitch_p) = layout(rw, rl, pw, pl, tilt, lat, &obs, gap);
    let (land, pitch_l) = layout(rw, rl, pl, pw, tilt, lat, &obs, gap);
    let (panels, orient, pitch) = if land.len() > port.len() { (land, "landscape", pitch_l) } else { (port, "portrait", pitch_p) };
    let count = panels.len() as f64;
    let kwp = count * pwatt / 1000.0;
    let kwh_day = kwp * psh * (1.0 - loss / 100.0);
    let kwh_month = kwh_day * 30.44; let kwh_year = kwh_day * 365.0;
    let tariff = spec.f("tariff_per_kwh"); let cost = spec.f("total_cost");
    let save_year = tariff.map(|t| kwh_year * t);
    let payback = match (cost, save_year) { (Some(c), Some(s)) if s > 0.0 => Some(c / s), _ => None };
    let offset = spec.f("monthly_bill_kwh").filter(|b| *b > 0.0).map(|b| (kwh_month / b * 100.0).min(999.0));
    let dc_ac = spec.f("inverter_watt").filter(|w| *w > 0.0).map(|w| kwp * 1000.0 / w);
    let mut warn: Vec<String> = Vec::new();
    if count == 0.0 { warn.push("no panel fits on this roof (too small or fully obstructed)".into()); }
    if !(0.0..=60.0).contains(&tilt) { warn.push(format!("tilt {tilt} deg is unusual for rooftop solar (0..60 expected)")); }
    if lat >= 0.0 && (az < 90.0 || az > 270.0) { warn.push("azimuth faces north in the northern hemisphere; yield will suffer".into()); }
    if lat < 0.0 && az > 90.0 && az < 270.0 { warn.push("azimuth faces south in the southern hemisphere; yield will suffer".into()); }
    if let Some(p) = payback { if p > 25.0 { warn.push(format!("payback {p:.1} years exceeds typical panel life; check cost/tariff inputs")); } }
    if let Some(r) = dc_ac { if r > 1.5 { warn.push(format!("DC/AC ratio {r:.2} is high; inverter clipping likely")); }
        if r < 0.7 { warn.push(format!("DC/AC ratio {r:.2} is low; inverter is oversized")); } }
    if loss == 0.0 { warn.push("system_loss_percent not given (0 used): real yield will be lower".into()); }
    // solar noon elevation, winter/summer solstice (low-precision)
    let noon_w = 90.0 - (lat + 23.44 * lat.signum().max(1.0)).abs();
    let noon_s = 90.0 - (lat - 23.44 * lat.signum().max(1.0)).abs();
    // ---- PNG ----
    let mut cv = Cv::new(1100, 820, WHITE);
    cv.title("SOLARVERDICT - ROOF LAYOUT", &format!("{} PANELS  {:.2} KWP  {}  TILT {} DEG", count as i64, kwp, orient.to_uppercase(), num(tilt)));
    let (ox, oy, aw, ah) = (60.0, 100.0, 700.0, 640.0);
    let sc = (aw / rw).min(ah / rl);
    cv.rect(ox, oy, rw * sc, rl * sc, (241, 245, 249));
    cv.frame(ox, oy, rw * sc, rl * sc, INK, 2.5);
    for o in &obs {
        let (x, y) = (o.f("x").unwrap_or(0.0), o.f("y").unwrap_or(0.0));
        let (w, l) = (o.f("w").unwrap_or(0.0), o.f("l").unwrap_or(o.f("h").unwrap_or(0.0)));
        cv.rect(ox + x * sc, oy + (rl - y - l) * sc, w * sc, l * sc, (203, 213, 225));
        cv.frame(ox + x * sc, oy + (rl - y - l) * sc, w * sc, l * sc, GRAY, 1.5);
        cv.text(ox + x * sc + 4.0, oy + (rl - y - l) * sc + 4.0, "OBSTACLE", 1.5, INK);
    }
    for &(x, y, w, d) in &panels {
        cv.rect(ox + x * sc + 1.0, oy + (rl - y - d) * sc + 1.0, w * sc - 2.0, d * sc - 2.0, BLUE);
        cv.frame(ox + x * sc + 1.0, oy + (rl - y - d) * sc + 1.0, w * sc - 2.0, d * sc - 2.0, NAVY, 1.2);
    }
    // north arrow
    cv.line(ox + rw * sc + 45.0, oy + 70.0, ox + rw * sc + 45.0, oy + 15.0, INK, 2.5);
    cv.poly(&[(ox + rw * sc + 35.0, oy + 32.0), (ox + rw * sc + 45.0, oy + 10.0), (ox + rw * sc + 55.0, oy + 32.0)], INK, 2.5, false);
    cv.text_c(ox + rw * sc + 45.0, oy + 76.0, "N", 2.6, INK);
    cv.text_c(ox + rw * sc / 2.0, oy + rl * sc + 14.0, &format!("{} M", num(rw)), 2.0, INK);
    let cur = spec.s("currency").unwrap_or("");
    let lines = [
        format!("PANELS: {}", count as i64), format!("CAPACITY: {:.2} KWP", kwp),
        format!("ROW PITCH: {:.2} M", pitch),
        format!("EST: {:.0} KWH/MONTH", kwh_month), format!("EST: {:.0} KWH/YEAR", kwh_year),
        offset.map(|o| format!("BILL OFFSET: {:.0}%", o)).unwrap_or_default(),
        payback.map(|p| format!("PAYBACK: {:.1} YEARS", p)).unwrap_or_default(),
        save_year.map(|s| format!("SAVE/YEAR: {:.0} {}", s, cur)).unwrap_or_default(),
        dc_ac.map(|r| format!("DC/AC: {:.2}", r)).unwrap_or_default(),
        format!("NOON SUN W/S: {:.0}/{:.0} DEG", noon_w, noon_s),
    ];
    let mut ly = 120.0;
    for l in lines.iter().filter(|l| !l.is_empty()) { cv.text(800.0, ly, l, 2.1, INK); ly += 34.0; }
    cv.footer("ESTIMATE ONLY - VERIFY ROOF LOAD + WIRING WITH LICENSED PROFESSIONALS");
    cv.save_png(out_png)?;
    let js = format!(r#"{{"tool":"solarverdict","verdict":"{}","panel_count":{},"orientation":"{}","kwp":{},"row_pitch_m":{},"est_kwh_month":{},"est_kwh_year":{},"bill_offset_percent":{},"payback_years":{},"dc_ac_ratio":{},"solar_noon_elevation_deg":{{"winter":{},"summer":{}}},"warnings":[{}],"inputs_echo":{{"roof_width_m":{},"roof_length_m":{},"tilt_deg":{},"azimuth_deg":{},"panel_watt":{},"peak_sun_hours_per_day":{},"system_loss_percent":{},"lat":{},"lon":{}}},"note":"Estimate from your inputs only; no weather data invented. Verify roof load capacity and electrical work with licensed professionals."}}"#,
        if count == 0.0 { "FAIL" } else if warn.is_empty() { "PASS" } else { "WARN" },
        count as i64, orient, num(kwp), num(pitch), num(kwh_month), num(kwh_year),
        offset.map(num).unwrap_or("null".into()), payback.map(num).unwrap_or("null".into()),
        dc_ac.map(num).unwrap_or("null".into()), num(noon_w), num(noon_s), jstrs(&warn),
        num(rw), num(rl), num(tilt), num(az), num(pwatt), num(psh), num(loss), num(lat), num(lon));
    Ok((js, if count == 0.0 { 1 } else { 0 }))
}

fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("solarverdict — rooftop solar layout + yield estimate (zero-crate Rust)\n\nUSAGE:\n  solarverdict design spec.json --out layout.png\n  solarverdict demo [--out layout.png]\n\nSpec: roof{{width_m,length_m,tilt_deg,azimuth_deg,obstacles[{{x,y,w,l}}]}},\npanel{{watt,width_m,length_m}}, location{{lat,lon}}, peak_sun_hours_per_day,\nsystem_loss_percent, tariff_per_kwh, total_cost, monthly_bill_kwh,\ninverter_watt, currency. Prints JSON verdict; exit 0 pass/warn, 1 fail, 2 bad input.");
        return;
    }
    if a[0] == "--version" { println!("solarverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("layout.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "design" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: solarverdict design spec.json --out layout.png | solarverdict demo"); };
    match run(&spec, &out) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
