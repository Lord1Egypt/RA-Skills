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

// timberverdict — furniture cut list + board packing (zero-crate Rust).
const DEMO: &str = r#"{"furniture":"table","dimensions_mm":{"length":1500,"width":900,"height":750},
 "board":{"length_mm":2400,"width_mm":300,"thickness_mm":25,"price":1800},
 "leg_mm":75,"currency":"BDT","hardware_price":600}"#;

struct Piece { name: String, len: f64, wid: f64, thick: f64, qty: i64 }
fn pieces_for(spec: &J) -> Result<(Vec<Piece>, Vec<String>), String> {
    let f = spec.s("furniture").ok_or("missing field 'furniture' (table|bed|bookshelf)")?;
    let d = spec.obj("dimensions_mm");
    let (l, w, h) = (pos(d.req("length")?, "dimensions_mm.length")?,
                     pos(d.req("width")?, "dimensions_mm.width")?,
                     pos(d.req("height")?, "dimensions_mm.height")?);
    let board = spec.obj("board");
    let t = pos(board.req("thickness_mm")?, "board.thickness_mm")?;
    let leg = spec.f("leg_mm").unwrap_or(75.0);
    let mut warn = Vec::new(); let mut v: Vec<Piece> = Vec::new();
    let mut add = |name: &str, len: f64, wid: f64, thick: f64, qty: i64, v: &mut Vec<Piece>| {
        v.push(Piece { name: name.into(), len, wid, thick, qty }); };
    match f {
        "table" => {
            // top made of boards side by side along length
            let bw = pos(board.req("width_mm")?, "board.width_mm")?;
            let top_boards = (w / bw).ceil() as i64;
            add("Tabletop board", l, (w / top_boards as f64).min(bw), t, top_boards, &mut v);
            add("Leg", h - t, leg, leg, 4, &mut v);
            add("Apron long", l - 2.0 * leg, 100.0, t, 2, &mut v);
            add("Apron short", w - 2.0 * leg, 100.0, t, 2, &mut v);
            if leg < h / 14.0 { warn.push(format!("legs {leg}mm look slender for height {h}mm (rule of thumb: >= height/14)")); }
            if l > 1800.0 { warn.push("top span over 1800mm: add a centre support or thicker top".into()); }
        }
        "bed" => {
            let bw = pos(board.req("width_mm")?, "board.width_mm")?;
            add("Side rail", l, 200.0, t, 2, &mut v);
            add("Head/foot rail", w, 200.0, t, 2, &mut v);
            add("Headboard board", w, bw.min(300.0), t, 2, &mut v);
            add("Leg", h, leg, leg, 4, &mut v);
            let slats = ((l / 150.0).floor() as i64).max(3);
            add("Slat", w - 2.0 * t, 90.0, t, slats, &mut v);
            add("Centre support", l - 2.0 * t, 90.0, t, 1, &mut v);
            if w > 1400.0 { warn.push("wide bed: centre support included; check slat span".into()); }
        }
        "bookshelf" => {
            let shelves = spec.f("shelf_count").unwrap_or(4.0) as i64;
            if shelves < 1 || shelves > 12 { return Err("shelf_count must be 1..12".into()); }
            add("Side", h, w, t, 2, &mut v);
            add("Shelf", l - 2.0 * t, w, t, shelves, &mut v);
            add("Top", l, w, t, 1, &mut v);
            add("Bottom", l - 2.0 * t, w, t, 1, &mut v);
            add("Back panel strip", h, 100.0, t, 2, &mut v);
            // simple sag rule of thumb, stated in README
            if l - 2.0 * t > 900.0 && t < 25.0 {
                warn.push(format!("shelf span {:.0}mm with {t}mm board will likely sag under books (rule: span <= 900mm at <25mm)", l - 2.0 * t)); }
            if h > 1800.0 { warn.push("tall shelf: anchor to wall (tip-over risk)".into()); }
        }
        _ => return Err(format!("furniture '{f}' not supported; use table|bed|bookshelf")),
    }
    for p in &v { if p.len <= 0.0 || p.wid <= 0.0 { return Err(format!("piece '{}' has non-positive size; check dimensions", p.name)); } }
    Ok((v, warn))
}
fn run(spec: &J, out_png: &str) -> Result<(String, i32), String> {
    let (pieces, mut warn) = pieces_for(spec)?;
    let board = spec.obj("board");
    let bl = pos(board.req("length_mm")?, "board.length_mm")?;
    let bw = pos(board.req("width_mm")?, "board.width_mm")?;
    let kerf = spec.f("kerf_mm").unwrap_or(3.0);
    let board_t = board.f("thickness_mm").unwrap_or(0.0);
    for p in &pieces { if p.thick > board_t {
        warn.push(format!("'{}' needs {:.0}mm stock but board is {:.0}mm: laminate or buy thicker stock", p.name, p.thick, board_t)); } }
    // shelf packing: pieces (rotatable if that fits) onto boards bl x bw
    #[derive(Clone)]
    struct Item { name: String, len: f64, wid: f64 }
    let mut items: Vec<Item> = Vec::new();
    for p in &pieces { for _ in 0..p.qty { items.push(Item { name: p.name.clone(), len: p.len, wid: p.wid }); } }
    items.sort_by(|a, b| (b.len * b.wid).partial_cmp(&(a.len * a.wid)).unwrap());
    // boards: list of shelves (y, height, used_x)
    let mut boards: Vec<Vec<(f64, f64, f64)>> = Vec::new();
    let mut placed: Vec<(usize, f64, f64, f64, f64, String)> = Vec::new(); // board,x,y,len,wid,name
    let mut fail: Vec<String> = Vec::new();
    for it in &items {
        let (mut len, mut wid) = (it.len, it.wid);
        if len > bl && wid <= bl && len <= bw { std::mem::swap(&mut len, &mut wid); }
        if len > bl || wid > bw {
            fail.push(format!("piece '{}' {:.0}x{:.0}mm does not fit board {:.0}x{:.0}mm", it.name, it.len, it.wid, bl, bw));
            continue;
        }
        let mut done = false;
        for (bi, shelves) in boards.iter_mut().enumerate() {
            for sh in shelves.iter_mut() {
                if wid <= sh.1 && sh.2 + len + kerf <= bl {
                    placed.push((bi, sh.2, sh.0, len, wid, it.name.clone()));
                    sh.2 += len + kerf; done = true; break;
                }
            }
            if done { break; }
            let used_y: f64 = shelves.iter().map(|s| s.1 + kerf).sum();
            if used_y + wid <= bw {
                shelves.push((used_y, wid, len + kerf));
                placed.push((bi, 0.0, used_y, len, wid, it.name.clone()));
                done = true; break;
            }
        }
        if !done {
            boards.push(vec![(0.0, wid, len + kerf)]);
            placed.push((boards.len() - 1, 0.0, 0.0, len, wid, it.name.clone()));
        }
    }
    let nboards = boards.len() as f64;
    let used_area: f64 = items.iter().map(|i| i.len * i.wid).sum();
    let waste = if nboards > 0.0 { (1.0 - used_area / (nboards * bl * bw)) * 100.0 } else { 0.0 };
    let cost = board.f("price").map(|p| p * nboards + spec.f("hardware_price").unwrap_or(0.0));
    let screws = items.len() as i64 * 4;
    // ---- PNG: board layouts stacked + cut list side ----
    let rows = boards.len().max(1);
    let bh_px = (560.0 / rows as f64).min(150.0);
    let mut cv = Cv::new(1250, 150 + (rows as f64 * (bh_px + 26.0)) as usize + 60, WHITE);
    cv.title("TIMBERVERDICT - CUT LIST + BOARD LAYOUT", &format!("{}  {} BOARD(S)  WASTE {:.0}%  {} SCREWS (EST)",
        spec.s("furniture").unwrap_or("").to_uppercase(), rows, waste, screws));
    let sc = 800.0 / bl;
    let cols = [BLUE, TEAL, PURPLE, ORANGE, GREEN, RED, GOLD];
    let names: Vec<String> = pieces.iter().map(|p| p.name.clone()).collect();
    for bi in 0..boards.len() {
        let oy = 95.0 + bi as f64 * (bh_px + 26.0);
        cv.text(40.0, oy - 18.0, &format!("BOARD {}  {}X{} MM", bi + 1, num(bl), num(bw)), 1.8, INK);
        cv.rect(40.0, oy, bl * sc, bw * sc * (bh_px / (bw * sc)).min(1.0), (254, 243, 199));
        let ysc = (bh_px / bw).min(sc);
        cv.frame(40.0, oy, bl * sc, bw * ysc, INK, 2.0);
        for (_, x, y, len, wid, name) in placed.iter().filter(|p| p.0 == bi) {
            let ci = names.iter().position(|n| n == name).unwrap_or(0);
            cv.rect(40.0 + x * sc + 1.0, oy + y * ysc + 1.0, len * sc - 2.0, wid * ysc - 2.0, cols[ci % cols.len()]);
            if len * sc > 90.0 && wid * ysc > 22.0 {
                cv.text_c(40.0 + (x + len / 2.0) * sc, oy + (y + wid / 2.0) * ysc - 7.0,
                    &format!("{} {:.0}X{:.0}", name.to_uppercase(), len, wid), 1.5, WHITE);
            }
        }
    }
    let mut ly = 110.0;
    cv.text(880.0, ly, "CUT LIST", 2.4, INK); ly += 36.0;
    for (i, p) in pieces.iter().enumerate() {
        cv.rect(880.0, ly + 2.0, 14.0, 14.0, cols[i % cols.len()]);
        cv.text(902.0, ly, &format!("{} X{}", p.name.to_uppercase(), p.qty), 1.9, INK); ly += 24.0;
        cv.text(902.0, ly, &format!("{:.0} X {:.0} X {:.0} MM", p.len, p.wid, p.thick), 1.7, GRAY); ly += 32.0;
    }
    if let Some(c) = cost { cv.text(880.0, ly + 8.0, &format!("EST COST: {:.0} {}", c, spec.s("currency").unwrap_or("")), 2.0, INK); }
    cv.footer("NO LOAD GUARANTEE - CHECK JOINTS/SPANS; WEAR SAFETY GEAR WHEN CUTTING");
    cv.save_png(out_png)?;
    if waste > 45.0 { warn.push(format!("waste {waste:.0}% is high; different board size may be cheaper")); }
    let pj: Vec<String> = pieces.iter().map(|p| format!(
        r#"{{"name":"{}","length_mm":{},"width_mm":{},"thickness_mm":{},"qty":{}}}"#,
        esc(&p.name), num(p.len), num(p.wid), num(p.thick), p.qty)).collect();
    let js = format!(r#"{{"tool":"timberverdict","verdict":"{}","pieces":[{}],"boards_needed":{},"waste_percent":{},"est_cost":{},"screws_est":{},"joinery_note":"4 screws per piece estimated; pre-drill hardwood, glue + screw aprons/rails.","failures":[{}],"warnings":[{}],"note":"Cut list + packing estimate. No load guarantee; span warnings are rules of thumb stated in README."}}"#,
        if !fail.is_empty() { "FAIL" } else if !warn.is_empty() { "WARN" } else { "PASS" },
        pj.join(","), rows, num(waste), cost.map(num).unwrap_or("null".into()), screws, jstrs(&fail), jstrs(&warn));
    Ok((js, if fail.is_empty() { 0 } else { 1 }))
}
fn main() {
    let a = args();
    if a.is_empty() || a[0] == "--help" || a[0] == "-h" {
        println!("timberverdict — furniture cut list + board packing (zero-crate Rust)\n\nUSAGE:\n  timberverdict plan spec.json --out layout.png\n  timberverdict demo [--out layout.png]\n\nSpec: furniture table|bed|bookshelf, dimensions_mm{{length,width,height}},\nboard{{length_mm,width_mm,thickness_mm,price}}, leg_mm, shelf_count,\nkerf_mm, hardware_price, currency.");
        return;
    }
    if a[0] == "--version" { println!("timberverdict 0.1.0"); return; }
    let out = opt(&a, "--out").unwrap_or("layout.png".into());
    let spec = if a[0] == "demo" { parse_json(DEMO).unwrap() }
        else if a[0] == "plan" && a.len() > 1 { read_spec(&a[1]) }
        else { die("usage: timberverdict plan spec.json --out layout.png | timberverdict demo"); };
    match run(&spec, &out) { Ok((js, code)) => { println!("{js}"); exit(code); } Err(e) => die(&e) }
}
