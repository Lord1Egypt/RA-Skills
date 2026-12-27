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

// starverdict — sky chart for a place/time (zero-crate Rust).
// Bright-star catalog (J2000 approx), low-precision Sun/Moon/planet math
// (JPL Keplerian elements, valid roughly 1800-2050). Not for telescope pointing.
const DEMO: &str = r#"{"location":{"lat":23.81,"lon":90.41},"datetime":"2026-12-17T20:00+06:00","limiting_magnitude":3.5,"labels":true}"#;
// name, RA hours, Dec deg, magnitude
const STARS: &[(&str, f64, f64, f64)] = &[
    ("Sirius",6.752,-16.72,-1.46),("Canopus",6.399,-52.70,-0.74),("Arcturus",14.261,19.18,-0.05),
    ("Vega",18.616,38.78,0.03),("Capella",5.278,45.99,0.08),("Rigel",5.242,-8.20,0.13),
    ("Procyon",7.655,5.22,0.34),("Betelgeuse",5.919,7.41,0.42),("Achernar",1.629,-57.24,0.46),
    ("Hadar",14.064,-60.37,0.61),("Altair",19.846,8.87,0.76),("Aldebaran",4.599,16.51,0.86),
    ("Antares",16.490,-26.43,0.96),("Spica",13.420,-11.16,0.97),("Pollux",7.755,28.03,1.14),
    ("Fomalhaut",22.961,-29.62,1.16),("Deneb",20.690,45.28,1.25),("Mimosa",12.795,-59.69,1.25),
    ("Regulus",10.139,11.97,1.35),("Adhara",6.977,-28.97,1.50),("Castor",7.576,31.89,1.58),
    ("Shaula",17.560,-37.10,1.63),("Bellatrix",5.419,6.35,1.64),("Alnilam",5.604,-1.20,1.69),
    ("Alnitak",5.679,-1.94,1.74),("Mintaka",5.533,-0.30,2.23),("Dubhe",11.062,61.75,1.79),
    ("Merak",11.031,56.38,2.37),("Phecda",11.897,53.69,2.44),("Megrez",12.257,57.03,3.31),
    ("Alioth",12.900,55.96,1.77),("Mizar",13.399,54.93,2.27),("Alkaid",13.792,49.31,1.86),
    ("Polaris",2.530,89.26,1.98),("Kochab",14.845,74.16,2.08),("Schedar",0.675,56.54,2.24),
    ("Caph",0.153,59.15,2.27),("Gamma Cas",0.945,60.72,2.47),("Ruchbah",1.430,60.24,2.68),
    ("Segin",1.907,63.67,3.35),("Alpheratz",0.139,29.09,2.06),("Mirach",1.162,35.62,2.05),
    ("Almach",2.065,42.33,2.10),("Hamal",2.119,23.46,2.00),("Algol",3.136,40.96,2.09),
    ("Mirfak",3.405,49.86,1.81),("Denebola",11.817,14.57,2.11),("Algieba",10.332,19.84,2.08),
    ("Alphard",9.460,-8.66,1.98),("Avior",8.375,-59.51,1.86),("Atria",16.811,-69.03,1.91),
    ("Peacock",20.427,-56.74,1.94),("Alnair",22.137,-46.96,1.74),("Markab",23.079,15.21,2.49),
    ("Scheat",23.062,28.08,2.44),("Algenib",0.220,15.18,2.83),("Enif",21.736,9.88,2.39),
    ("Ras Alhague",17.588,12.56,2.07),("Kaus Australis",18.403,-34.38,1.85),("Nunki",18.921,-26.30,2.05),
    ("Eltanin",17.943,51.49,2.24),("Alderamin",21.309,62.59,2.44),("Diphda",0.726,-17.99,2.04),
    ("Menkar",3.038,4.09,2.53),("Albireo",19.512,27.96,3.18),("Sadr",20.371,40.26,2.20),
    ("Acrux",12.443,-63.10,0.76),("Gacrux",12.519,-57.11,1.63),("Alsephina",8.745,-54.71,1.96),
];
const LINES: &[(&str, &str)] = &[
    ("Betelgeuse","Bellatrix"),("Bellatrix","Mintaka"),("Mintaka","Alnilam"),("Alnilam","Alnitak"),
    ("Alnitak","Betelgeuse"),("Mintaka","Rigel"),("Alnitak","Rigel"),
    ("Dubhe","Merak"),("Merak","Phecda"),("Phecda","Megrez"),("Megrez","Dubhe"),
    ("Megrez","Alioth"),("Alioth","Mizar"),("Mizar","Alkaid"),
    ("Caph","Schedar"),("Schedar","Gamma Cas"),("Gamma Cas","Ruchbah"),("Ruchbah","Segin"),
    ("Deneb","Sadr"),("Sadr","Albireo"),("Castor","Pollux"),("Regulus","Algieba"),
    ("Antares","Shaula"),("Alpheratz","Mirach"),("Mirach","Almach"),
    ("Markab","Scheat"),("Markab","Algenib"),("Scheat","Alpheratz"),
    ("Acrux","Gacrux"),("Acrux","Mimosa"),("Vega","Deneb"),("Vega","Altair"),("Altair","Deneb"),
];
fn jd_from_iso(s: &str) -> Result<(f64, f64), String> {
    // returns (JD UTC, tz offset hours)
    let bad = || format!("datetime '{s}' must look like 2026-12-17T20:00+06:00");
    let (date, rest) = s.split_once('T').ok_or_else(bad)?;
    let dp: Vec<i64> = date.split('-').map(|x| x.parse().unwrap_or(-1)).collect();
    if dp.len() != 3 || dp.iter().any(|v| *v < 0) { return Err(bad()); }
    let (mut y, mut m, d) = (dp[0], dp[1], dp[2] as f64);
    if m <= 2 { y -= 1; m += 12; }
    let a = y / 100; let b = 2 - a + a / 4;
    let jdn = (365.25 * (y + 4716) as f64) as i64 + (30.6001 * (m + 1) as f64) as i64 + d as i64 + b - 1524;
    // time + tz
    let (time, tz) = if let Some(p) = rest.rfind(['+', '-']) {
        if p == 0 { return Err(bad()); }
        let tzs = &rest[p..];
        let sign = if tzs.starts_with('-') { -1.0 } else { 1.0 };
        let parts: Vec<f64> = tzs[1..].split(':').map(|x| x.parse().unwrap_or(0.0)).collect();
        (&rest[..p], sign * (parts[0] + parts.get(1).copied().unwrap_or(0.0) / 60.0))
    } else if rest.ends_with('Z') { (&rest[..rest.len() - 1], 0.0) } else { (rest, 0.0) };
    let tp: Vec<f64> = time.split(':').map(|x| x.parse().unwrap_or(-1.0)).collect();
    if tp.len() < 2 || tp[0] < 0.0 || tp[0] > 24.0 || tp[1] < 0.0 || tp[1] >= 60.0 { return Err(bad()); }
    let hours_utc = tp[0] + tp[1] / 60.0 + tp.get(2).copied().unwrap_or(0.0) / 3600.0 - tz;
    Ok((jdn as f64 - 0.5 + hours_utc / 24.0, tz))
}
fn gmst_deg(jd: f64) -> f64 {
    let t = (jd - 2451545.0) / 36525.0;
    let mut g = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t * t;
    g %= 360.0; if g < 0.0 { g += 360.0; } g
}
fn alt_az(ra_h: f64, dec: f64, lat: f64, lst_deg: f64) -> (f64, f64) {
    let ha = (lst_deg - ra_h * 15.0).to_radians();
    let (dec_r, lat_r) = (dec.to_radians(), lat.to_radians());
    let alt = (dec_r.sin() * lat_r.sin() + dec_r.cos() * lat_r.cos() * ha.cos()).asin();
    let az = (dec_r.sin() - alt.sin() * lat_r.sin()).atan2(dec_r.cos() * ha.sin() * -1.0);
    // standard: az from north, eastward
    let mut azd = az.to_degrees();
    // atan2 form above can flip; use vector form for reliability:
    let (x, y, z) = (-dec_r.cos() * ha.sin(),
        dec_r.sin() * lat_r.cos() - dec_r.cos() * ha.cos() * lat_r.sin(), alt.sin());
    azd = x.atan2(y).to_degrees(); let _ = z;
    if azd < 0.0 { azd += 360.0; }
    (alt.to_degrees(), azd)
}
fn sun_radec(jd: f64) -> (f64, f64, f64) { // RA h, Dec, ecliptic longitude
    let n = jd - 2451545.0;
    let l = (280.460 + 0.9856474 * n) % 360.0;
    let g = ((357.528 + 0.9856003 * n) % 360.0).to_radians();
    let lambda = l + 1.915 * g.sin() + 0.020 * (2.0 * g).sin();
    let eps = 23.439f64.to_radians();
    let lam_r = lambda.to_radians();
    let ra = (eps.cos() * lam_r.sin()).atan2(lam_r.cos()).to_degrees() / 15.0;
    let dec = (eps.sin() * lam_r.sin()).asin().to_degrees();
    (if ra < 0.0 { ra + 24.0 } else { ra }, dec, lambda)
}
fn planet_radec(jd: f64) -> Vec<(&'static str, f64, f64)> {
    // JPL approximate Keplerian elements (a,e,I,L,varpi,Omega) + rates/century
    const EL: &[(&str, [f64; 6], [f64; 6])] = &[
        ("Mercury",[0.38709927,0.20563593,7.00497902,252.25032350,77.45779628,48.33076593],
                   [0.00000037,0.00001906,-0.00594749,149472.67411175,0.16047689,-0.12534081]),
        ("Venus",[0.72333566,0.00677672,3.39467605,181.97909950,131.60246718,76.67984255],
                 [0.00000390,-0.00004107,-0.00078890,58517.81538729,0.00268329,-0.27769418]),
        ("Earth",[1.00000261,0.01671123,-0.00001531,100.46457166,102.93768193,0.0],
                 [0.00000562,-0.00004392,-0.01294668,35999.37244981,0.32327364,0.0]),
        ("Mars",[1.52371034,0.09339410,1.84969142,-4.55343205,-23.94362959,49.55953891],
                [0.00001847,0.00007882,-0.00813131,19140.30268499,0.44441088,-0.29257343]),
        ("Jupiter",[5.20288700,0.04838624,1.30439695,34.39644051,14.72847983,100.47390909],
                   [-0.00011607,-0.00013253,-0.00183714,3034.74612775,0.21252668,0.20469106]),
        ("Saturn",[9.53667594,0.05386179,2.48599187,49.95424423,92.59887831,113.66242448],
                  [-0.00125060,-0.00050991,0.00193609,1222.49362201,-0.41897216,-0.28867794]),
    ];
    let t = (jd - 2451545.0) / 36525.0;
    let helio = |el: &[f64; 6], rate: &[f64; 6]| -> (f64, f64, f64) {
        let a = el[0] + rate[0] * t; let e = el[1] + rate[1] * t;
        let inc = (el[2] + rate[2] * t).to_radians();
        let l = (el[3] + rate[3] * t).to_radians();
        let varpi = (el[4] + rate[4] * t).to_radians();
        let node = (el[5] + rate[5] * t).to_radians();
        let omega = varpi - node;
        let m = l - varpi;
        let mut ea = m + e * m.sin();
        for _ in 0..12 { ea = ea - (ea - e * ea.sin() - m) / (1.0 - e * ea.cos()); }
        let xp = a * (ea.cos() - e); let yp = a * (1.0 - e * e).sqrt() * ea.sin();
        let (cw, sw, co, so, ci, si) = (omega.cos(), omega.sin(), node.cos(), node.sin(), inc.cos(), inc.sin());
        ( (cw * co - sw * so * ci) * xp + (-sw * co - cw * so * ci) * yp,
          (cw * so + sw * co * ci) * xp + (-sw * so + cw * co * ci) * yp,
          (sw * si) * xp + (cw * si) * yp )
    };
    let earth = helio(&EL[2].1, &EL[2].2);
    let eps = 23.439f64.to_radians();
    EL.iter().filter(|(n, _, _)| *n != "Earth").map(|(name, el, rate)| {
        let p = helio(el, rate);
        let (x, y, z) = (p.0 - earth.0, p.1 - earth.1, p.2 - earth.2);
        // ecliptic -> equatorial
        let (ye, ze) = (y * eps.cos() - z * eps.sin(), y * eps.sin() + z * eps.cos());
        let mut ra = ye.atan2(x).to_degrees() / 15.0; if ra < 0.0 { ra += 24.0; }
        let dec = ze.atan2((x * x + ye * ye).sqrt()).to_degrees();
        (*name, ra, dec)
    }).collect()
}
fn fmt_clock(hours: f64) -> String {
    let mut h = hours % 24.0; if h < 0.0 { h += 24.0; }
    format!("{:02}:{:02}", h as i64, ((h.fract()) * 60.0).round() as i64 % 60)
}
fn run(spec: &J, out_png: &str) -> Result<(String, i32), String> {
    let loc = spec.obj("location");
    let lat = loc.req("lat")?; let lon = loc.req("lon")?;
    if !(-90.0..=90.0).contains(&lat) { return Err(format!("lat {lat} out of range -90..90")); }
    if !(-180.0..=180.0).contains(&lon) { return Err(format!("lon {lon} out of range -180..180")); }
    let dt = spec.s("datetime").ok_or("missing field 'datetime' (ISO with timezone)")?.to_string();
    let (jd, tz) = jd_from_iso(&dt)?;
    let lst = (gmst_deg(jd) + lon) % 360.0;
    let lim = spec.f("limiting_magnitude").unwrap_or(3.5);
    let labels = spec.get("labels").map(|v| matches!(v, J::Bool(true))).unwrap_or(true);
    let (sun_ra, sun_dec, _) = sun_radec(jd);
    let (sun_alt, _) = alt_az(sun_ra, sun_dec, lat, lst);
    // sunset / astronomical dark (approx, local clock)
    let cos_h = |alt_deg: f64| {
        let (la, de) = (lat.to_radians(), sun_dec.to_radians());
        (alt_deg.to_radians().sin() - la.sin() * de.sin()) / (la.cos() * de.cos())
    };
    let noon_clock = 12.0 + tz - lon / 15.0; // mean solar noon, ignores equation of time
    let sunset = { let c = cos_h(-0.833); if (-1.0..=1.0).contains(&c) {
        Some(fmt_clock(noon_clock + c.acos().to_degrees() / 15.0)) } else { None } };
    let dark = { let c = cos_h(-18.0); if (-1.0..=1.0).contains(&c) {
        Some(fmt_clock(noon_clock + c.acos().to_degrees() / 15.0)) } else { None } };
    // moon phase
    let age = ((jd - 2451550.1) % 29.53058867 + 29.53058867) % 29.53058867;
    let illum = (1.0 - (std::f64::consts::TAU * age / 29.53058867).cos()) / 2.0 * 100.0;
    let phase_name = match age {
        a if a < 1.8 || a > 27.7 => "New", a if a < 5.5 => "Waxing crescent",
        a if a < 9.2 => "First quarter", a if a < 12.9 => "Waxing gibbous",
        a if a < 16.6 => "Full", a if a < 20.3 => "Waning gibbous",
        a if a < 24.0 => "Last quarter", _ => "Waning crescent",
    };
    // moon approx position: ecliptic longitude from age + sun longitude
    let (_, _, sun_lon) = sun_radec(jd);
    let moon_lon = (sun_lon + age / 29.53058867 * 360.0).to_radians();
    let eps = 23.439f64.to_radians();
    let mut moon_ra = (eps.cos() * moon_lon.sin()).atan2(moon_lon.cos()).to_degrees() / 15.0;
    if moon_ra < 0.0 { moon_ra += 24.0; }
    let moon_dec = (eps.sin() * moon_lon.sin()).asin().to_degrees();
    let (moon_alt, moon_az) = alt_az(moon_ra, moon_dec, lat, lst);
    // stars + planets visible
    let mut visible_stars: Vec<(&str, f64, f64, f64)> = Vec::new(); // name, alt, az, mag
    for &(name, ra, dec, mag) in STARS {
        if mag > lim { continue; }
        let (alt, az) = alt_az(ra, dec, lat, lst);
        if alt > 0.0 { visible_stars.push((name, alt, az, mag)); }
    }
    let mut planets: Vec<(String, f64, f64)> = Vec::new();
    for (name, ra, dec) in planet_radec(jd) {
        let (alt, az) = alt_az(ra, dec, lat, lst);
        if alt > 0.0 { planets.push((name.to_string(), alt, az)); }
    }
    let mut warn: Vec<String> = Vec::new();
    if sun_alt > 0.0 { warn.push(format!("the Sun is above the horizon (alt {sun_alt:.0} deg): stars not visible")); }
    else if sun_alt > -18.0 { warn.push(format!("twilight (Sun alt {sun_alt:.0} deg): sky not fully dark")); }
    if illum > 70.0 && moon_alt > 0.0 { warn.push(format!("bright Moon ({illum:.0}% lit) will wash out faint stars")); }
    warn.push("cloud cover and light pollution are not known to this tool".into());
    // ---- PNG polar chart: zenith centre, N up, E left (looking up) ----
    let mut cv = Cv::new(1050, 980, (8, 12, 32));
    cv.rect(0.0, 0.0, 1050.0, 64.0, NAVY);
    cv.text(24.0, 14.0, "STARVERDICT - SKY CHART", 3.4, WHITE);
    cv.text(24.0, 42.0, &format!("LAT {} LON {}  {}  MOON {} {:.0}%", num(lat), num(lon), dt, phase_name.to_uppercase(), illum), 1.9, (191, 219, 254));
    let (cx, cy, r) = (430.0, 520.0, 400.0);
    cv.circle(cx, cy, r, (30, 41, 82), true, 1.0);
    for alt in [0.0, 30.0, 60.0] {
        cv.circle(cx, cy, (90.0 - alt) / 90.0 * r, (71, 85, 140), false, 1.4);
        cv.text(cx + 6.0, cy - (90.0 - alt) / 90.0 * r + 4.0, &format!("{} DEG", alt as i64), 1.5, (148, 163, 199));
    }
    let proj = |alt: f64, az: f64| {
        let rr = (90.0 - alt) / 90.0 * r; let a = az.to_radians();
        (cx - rr * a.sin(), cy - rr * a.cos()) // E to the left when looking up
    };
    for (label, az) in [("N", 0.0), ("E", 90.0), ("S", 180.0), ("W", 270.0)] {
        let p = proj(-4.0, az);
        cv.text_c(p.0, (p.1 - 8.0).min(930.0), label, 3.0, (191, 219, 254));
    }
    let star_pos = |name: &str| visible_stars.iter().find(|s| s.0 == name).map(|s| proj(s.1, s.2));
    for (a, b) in LINES {
        if let (Some(pa), Some(pb)) = (star_pos(a), star_pos(b)) {
            cv.line(pa.0, pa.1, pb.0, pb.1, (100, 130, 200), 1.6);
        }
    }
    for (name, alt, az, mag) in &visible_stars {
        let p = proj(*alt, *az);
        let sr = (4.6 - mag * 1.1).clamp(1.4, 6.0);
        cv.circle(p.0, p.1, sr, WHITE, true, 1.0);
        if labels && *mag < 1.6 { cv.text(p.0 + 8.0, p.1 - 6.0, &name.to_uppercase(), 1.5, (191, 219, 254)); }
    }
    for (name, alt, az) in &planets {
        let p = proj(*alt, *az);
        cv.circle(p.0, p.1, 7.0, GOLD, false, 2.4);
        cv.circle(p.0, p.1, 2.5, GOLD, true, 1.0);
        cv.text(p.0 + 11.0, p.1 + 12.0, &name.to_uppercase(), 1.9, GOLD);
    }
    if moon_alt > 0.0 {
        let p = proj(moon_alt, moon_az);
        // phase disc: terminator ellipse, waxing lit on the right
        let cos_term = (std::f64::consts::TAU * age / 29.53058867).cos();
        for yy in -17..=17 { for xx in -17..=17 {
            let (nx, ny) = (xx as f64 / 17.0, yy as f64 / 17.0);
            if nx * nx + ny * ny > 1.0 { continue; }
            let term = cos_term * (1.0 - ny * ny).max(0.0).sqrt();
            let lit = if age < 14.77 { nx > term } else { nx < -term };
            cv.set(p.0 as i32 + xx, p.1 as i32 + yy,
                   if lit { (226, 232, 240) } else { (51, 65, 110) });
        } }
        cv.text(p.0 + 22.0, p.1 - 22.0, "MOON", 1.9, WHITE);
    }
    let mut ly = 120.0;
    cv.text(880.0, ly, "VISIBLE", 2.4, WHITE); ly += 36.0;
    cv.text(880.0, ly, &format!("STARS: {}", visible_stars.len()), 2.0, (191, 219, 254)); ly += 34.0;
    for (name, alt, az) in &planets {
        cv.text(880.0, ly, &format!("{} {:.0}D AZ{:.0}", name.to_uppercase(), alt, az), 1.8, GOLD); ly += 30.0;
    }
    if planets.is_empty() { cv.text(880.0, ly, "NO PLANETS UP", 1.8, GOLD); ly += 30.0; }
    ly += 12.0;
    if let Some(s) = &sunset { cv.text(880.0, ly, &format!("SUNSET ~{}", s), 1.9, WHITE); ly += 32.0; }
    if let Some(s) = &dark { cv.text(880.0, ly, &format!("DARK ~{}", s), 1.9, WHITE); ly += 32.0; }
    cv.text(880.0, ly, &format!("MOON {:.0}% LIT", illum), 1.9, WHITE); ly += 32.0;
    cv.text(880.0, ly, &format!("SUN ALT {:.0} DEG", sun_alt), 1.9, WHITE);
    cv.text(24.0, 946.0, "LOW-PRECISION POSITIONS - NOT FOR TELESCOPE POINTING. CLOUDS NOT KNOWN.", 1.8, (148, 163, 199));
    cv.save_png(out_png)?;
    let pj: Vec<String> = planets.iter().map(|(n, alt, az)| format!(
        r#"{{"planet":"{}","altitude_deg":{},"azimuth_deg":{}}}"#, n, num(*alt), num(*az))).collect();
    let note = if sun_alt > 0.0 { "Daytime: come back after sunset." }
        else if illum > 70.0 && moon_alt > 0.0 { "Bright moonlight: planets and bright stars only." }
        else { "Good dark-sky window if clouds stay away." };
    let js = format!(r#"{{"tool":"starverdict","verdict":"{}","visible_stars":{},"visible_planets":[{}],"moon":{{"phase":"{}","illumination_percent":{},"age_days":{},"altitude_deg":{}}},"sun_altitude_deg":{},"sunset_local_approx":{},"dark_from_local_approx":{},"best_viewing_note":"{}","warnings":[{}],"note":"Bright-star catalog + low-precision Sun/Moon/planet math; positions approximate, not for telescope pointing. Sunset ignores equation of time (few minutes)."}}"#,
        if sun_alt > 0.0 { "WARN" } else { "PASS" }, visible_stars.len(), pj.join(","),
        phase_name, num(illum), num(age), num(moon_alt), num(sun_alt),
        sunset.map(|s| format!("\"{s}\"")).unwrap_or("null".into()),
        dark.map(|s| format!("\"{s}\"")).unwrap_or("null".into()),
        note, jstrs(&warn));
    Ok((js, 0))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("starverdict — sky chart for a place and time (zero-crate Rust)\n\nUSAGE:\n  starverdict chart --lat 23.81 --lon 90.41 --at 2026-12-17T20:00+06:00 --out sky.png\n  starverdict chart spec.json --out sky.png\n  starverdict demo [--out sky.png]\n\nSpec: location{{lat,lon}}, datetime ISO with timezone,\nlimiting_magnitude, labels.");
        return;
    }
    if a[0] == "--version" { println!("starverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("sky.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "chart" && a.len() > 1 && !a[1].starts_with("--") { read_spec(&a[1]) }
        else if a[0] == "chart" {
            let lat = opt(&a, "--lat").unwrap_or_else(|| die("--lat required"));
            let lon = opt(&a, "--lon").unwrap_or_else(|| die("--lon required"));
            let at = opt(&a, "--at").unwrap_or_else(|| die("--at required (ISO with timezone)"));
            parse_json(&format!(r#"{{"location":{{"lat":{},"lon":{}}},"datetime":"{}"}}"#, lat, lon, esc(&at)))
                .unwrap_or_else(|e| die(&e))
        } else { die("usage: starverdict chart --lat .. --lon .. --at .. --out sky.png | demo"); };
    match run(&spec, &out) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
