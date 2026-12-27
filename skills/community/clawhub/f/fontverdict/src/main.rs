// Tiny font engine — pure Rust, zero crates.
// Parametric stroke glyphs -> real TrueType font (.ttf) + specimen SVG.
// Usage: fontengine --name MyFont --weight 90 --out MyFont.ttf [--specimen out.svg]
// Weight = stroke width in font units (40 thin .. 160 black). UPM 1000.
use std::env;
use std::fs;
use std::process::exit;

// Stroke definitions on a 0..600 x, 0..700 y cap grid (baseline y=0).
// Each glyph: list of polylines; each polyline: (x,y) points.
fn glyph_strokes(c: char) -> Option<Vec<Vec<(f64, f64)>>> {
    let g: &[&[(f64, f64)]] = match c {
        'A' => &[&[(0.,0.),(300.,700.),(600.,0.)], &[(120.,240.),(480.,240.)]],
        'B' => &[&[(0.,0.),(0.,700.),(380.,700.),(500.,560.),(380.,420.),(0.,420.)], &[(380.,420.),(520.,280.),(500.,80.),(380.,0.),(0.,0.)]],
        'C' => &[&[(560.,560.),(380.,700.),(160.,640.),(40.,420.),(40.,280.),(160.,60.),(380.,0.),(560.,140.)]],
        'D' => &[&[(0.,0.),(0.,700.),(320.,700.),(560.,480.),(560.,220.),(320.,0.),(0.,0.)]],
        'E' => &[&[(520.,700.),(0.,700.),(0.,0.),(540.,0.)], &[(0.,360.),(420.,360.)]],
        'F' => &[&[(540.,700.),(0.,700.),(0.,0.)], &[(0.,360.),(400.,360.)]],
        'G' => &[&[(560.,560.),(380.,700.),(160.,640.),(40.,420.),(40.,280.),(160.,60.),(380.,0.),(560.,120.),(560.,300.),(360.,300.)]],
        'H' => &[&[(0.,0.),(0.,700.)], &[(600.,0.),(600.,700.)], &[(0.,350.),(600.,350.)]],
        'I' => &[&[(300.,0.),(300.,700.)], &[(120.,700.),(480.,700.)], &[(120.,0.),(480.,0.)]],
        'J' => &[&[(520.,700.),(520.,160.),(400.,20.),(180.,0.),(60.,120.)]],
        'K' => &[&[(0.,0.),(0.,700.)], &[(560.,700.),(60.,340.)], &[(180.,440.),(580.,0.)]],
        'L' => &[&[(0.,700.),(0.,0.),(540.,0.)]],
        'M' => &[&[(0.,0.),(0.,700.),(300.,300.),(600.,700.),(600.,0.)]],
        'N' => &[&[(0.,0.),(0.,700.),(600.,0.),(600.,700.)]],
        'O' => &[&[(300.,700.),(520.,620.),(600.,420.),(600.,280.),(520.,80.),(300.,0.),(80.,80.),(0.,280.),(0.,420.),(80.,620.),(300.,700.)]],
        'P' => &[&[(0.,0.),(0.,700.),(420.,700.),(560.,540.),(420.,380.),(0.,380.)]],
        'Q' => &[&[(300.,700.),(520.,620.),(600.,420.),(600.,280.),(520.,80.),(300.,0.),(80.,80.),(0.,280.),(0.,420.),(80.,620.),(300.,700.)], &[(400.,180.),(620.,-40.)]],
        'R' => &[&[(0.,0.),(0.,700.),(420.,700.),(560.,540.),(420.,380.),(0.,380.)], &[(320.,380.),(580.,0.)]],
        'S' => &[&[(540.,580.),(400.,700.),(180.,660.),(60.,520.),(120.,400.),(480.,300.),(540.,180.),(420.,40.),(180.,0.),(40.,120.)]],
        'T' => &[&[(0.,700.),(600.,700.)], &[(300.,700.),(300.,0.)]],
        'U' => &[&[(0.,700.),(0.,200.),(120.,40.),(300.,0.),(480.,40.),(600.,200.),(600.,700.)]],
        'V' => &[&[(0.,700.),(300.,0.),(600.,700.)]],
        'W' => &[&[(0.,700.),(140.,0.),(300.,460.),(460.,0.),(600.,700.)]],
        'X' => &[&[(0.,700.),(600.,0.)], &[(0.,0.),(600.,700.)]],
        'Y' => &[&[(0.,700.),(300.,380.),(600.,700.)], &[(300.,380.),(300.,0.)]],
        'Z' => &[&[(20.,700.),(580.,700.),(20.,0.),(580.,0.)]],
        'a' => &[&[(520.,0.),(520.,480.),(360.,540.),(140.,500.),(40.,320.),(60.,120.),(220.,0.),(420.,40.),(520.,160.)]],
        'b' => &[&[(60.,700.),(60.,0.)], &[(60.,120.),(220.,0.),(420.,40.),(540.,220.),(500.,440.),(320.,540.),(120.,480.),(60.,380.)]],
        'c' => &[&[(500.,420.),(360.,540.),(160.,500.),(50.,330.),(60.,150.),(200.,10.),(400.,20.),(510.,140.)]],
        'd' => &[&[(540.,700.),(540.,0.)], &[(540.,120.),(380.,0.),(180.,40.),(60.,220.),(100.,440.),(280.,540.),(480.,480.),(540.,380.)]],
        'e' => &[&[(60.,300.),(540.,300.),(500.,460.),(320.,540.),(140.,480.),(50.,300.),(90.,120.),(280.,0.),(480.,60.),(540.,160.)]],
        'f' => &[&[(520.,700.),(360.,720.),(240.,620.),(240.,0.)], &[(80.,480.),(420.,480.)]],
        'g' => &[&[(540.,480.),(540.,-80.),(420.,-220.),(180.,-240.),(60.,-120.)], &[(540.,120.),(380.,0.),(180.,40.),(60.,220.),(100.,440.),(280.,540.),(480.,480.),(540.,380.)]],
        'h' => &[&[(60.,700.),(60.,0.)], &[(60.,360.),(220.,520.),(420.,500.),(540.,340.),(540.,0.)]],
        'i' => &[&[(300.,480.),(300.,0.)], &[(300.,660.),(300.,700.)]],
        'j' => &[&[(420.,480.),(420.,-80.),(300.,-220.),(100.,-200.)], &[(420.,660.),(420.,700.)]],
        'k' => &[&[(60.,700.),(60.,0.)], &[(520.,500.),(100.,240.)], &[(220.,360.),(540.,0.)]],
        'l' => &[&[(300.,700.),(300.,0.)]],
        'm' => &[&[(40.,500.),(40.,0.)], &[(40.,380.),(180.,520.),(320.,460.),(340.,300.),(340.,0.)], &[(340.,380.),(470.,520.),(580.,440.),(600.,260.),(600.,0.)]],
        'n' => &[&[(60.,500.),(60.,0.)], &[(60.,380.),(220.,520.),(420.,500.),(540.,340.),(540.,0.)]],
        'o' => &[&[(300.,540.),(480.,480.),(560.,300.),(500.,100.),(300.,0.),(100.,100.),(40.,300.),(120.,480.),(300.,540.)]],
        'p' => &[&[(60.,500.),(60.,-240.)], &[(60.,120.),(220.,0.),(420.,40.),(540.,220.),(500.,440.),(320.,540.),(120.,480.),(60.,380.)]],
        'q' => &[&[(540.,500.),(540.,-240.)], &[(540.,120.),(380.,0.),(180.,40.),(60.,220.),(100.,440.),(280.,540.),(480.,480.),(540.,380.)]],
        'r' => &[&[(60.,500.),(60.,0.)], &[(60.,360.),(220.,520.),(420.,500.)]],
        's' => &[&[(500.,440.),(360.,540.),(160.,500.),(70.,380.),(160.,280.),(460.,200.),(520.,100.),(380.,0.),(160.,10.),(50.,110.)]],
        't' => &[&[(300.,640.),(300.,120.),(420.,0.),(540.,40.)], &[(100.,480.),(500.,480.)]],
        'u' => &[&[(60.,500.),(60.,160.),(180.,20.),(380.,10.),(540.,140.),(540.,500.)], &[(540.,140.),(540.,0.)]],
        'v' => &[&[(20.,500.),(300.,0.),(580.,500.)]],
        'w' => &[&[(0.,500.),(130.,0.),(300.,380.),(470.,0.),(600.,500.)]],
        'x' => &[&[(40.,500.),(560.,0.)], &[(40.,0.),(560.,500.)]],
        'y' => &[&[(20.,500.),(300.,140.),(580.,500.)], &[(300.,140.),(220.,-160.),(80.,-240.)]],
        'z' => &[&[(60.,500.),(540.,500.),(60.,0.),(540.,0.)]],
        '0' => &[&[(300.,700.),(500.,600.),(560.,400.),(560.,300.),(500.,100.),(300.,0.),(100.,100.),(40.,300.),(40.,400.),(100.,600.),(300.,700.)]],
        '1' => &[&[(160.,560.),(340.,700.),(340.,0.)], &[(140.,0.),(540.,0.)]],
        '2' => &[&[(80.,560.),(220.,700.),(440.,660.),(540.,500.),(440.,320.),(60.,0.),(560.,0.)]],
        '3' => &[&[(80.,600.),(280.,700.),(460.,620.),(480.,460.),(340.,360.),(180.,360.)], &[(340.,360.),(500.,260.),(480.,100.),(300.,0.),(100.,60.),(60.,160.)]],
        '4' => &[&[(420.,0.),(420.,700.),(40.,220.),(580.,220.)]],
        '5' => &[&[(540.,700.),(80.,700.),(60.,420.),(320.,480.),(520.,360.),(540.,160.),(400.,20.),(160.,0.),(60.,120.)]],
        '6' => &[&[(500.,600.),(320.,700.),(140.,560.),(50.,320.),(80.,120.),(260.,0.),(460.,60.),(550.,240.),(460.,420.),(260.,460.),(90.,360.)]],
        '7' => &[&[(40.,700.),(580.,700.),(300.,0.)]],
        '8' => &[&[(300.,700.),(480.,620.),(500.,480.),(380.,370.),(220.,370.),(100.,480.),(120.,620.),(300.,700.)], &[(220.,370.),(90.,260.),(110.,100.),(300.,0.),(490.,100.),(510.,260.),(380.,370.)]],
        '9' => &[&[(100.,100.),(280.,0.),(460.,140.),(550.,380.),(520.,580.),(340.,700.),(140.,640.),(50.,460.),(140.,280.),(340.,240.),(510.,340.)]],
        '.' => &[&[(280.,20.),(320.,20.)]],
        ',' => &[&[(320.,60.),(260.,-80.)]],
        '!' => &[&[(300.,700.),(300.,180.)], &[(300.,20.),(300.,60.)]],
        '?' => &[&[(100.,580.),(260.,700.),(460.,640.),(520.,480.),(300.,320.),(300.,180.)], &[(300.,20.),(300.,60.)]],
        '-' => &[&[(80.,300.),(520.,300.)]],
        '\'' => &[&[(300.,700.),(260.,540.)]],
        _ => return None,
    };
    Some(g.iter().map(|p| p.to_vec()).collect())
}

// Convert a polyline to a filled contour (offset both sides).
fn esc(s: &str) -> String { s.replace('&', "&amp;").replace('<', "&lt;") }
fn stroke_contour(pts: &[(f64, f64)], half: f64) -> Vec<(i16, i16)> {
    let mut left: Vec<(f64, f64)> = Vec::new();
    let mut right: Vec<(f64, f64)> = Vec::new();
    for i in 0..pts.len() {
        let (dx, dy) = if i == 0 { (pts[1].0 - pts[0].0, pts[1].1 - pts[0].1) }
            else if i == pts.len() - 1 { (pts[i].0 - pts[i - 1].0, pts[i].1 - pts[i - 1].1) }
            else { (pts[i + 1].0 - pts[i - 1].0, pts[i + 1].1 - pts[i - 1].1) };
        let len = (dx * dx + dy * dy).sqrt().max(1.0);
        let (nx, ny) = (-dy / len * half, dx / len * half);
        left.push((pts[i].0 + nx, pts[i].1 + ny));
        right.push((pts[i].0 - nx, pts[i].1 - ny));
    }
    let mut contour: Vec<(i16, i16)> = left.iter().map(|p| (p.0.round() as i16, p.1.round() as i16)).collect();
    contour.extend(right.iter().rev().map(|p| (p.0.round() as i16, p.1.round() as i16)));
    contour
}

struct Glyph { code: u32, advance: u16, contours: Vec<Vec<(i16, i16)>> }

fn build_glyphs(weight: f64) -> Vec<Glyph> {
    let mut glyphs = vec![Glyph { code: 0, advance: 600, contours: vec![] }]; // .notdef
    let chars: Vec<char> = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?-' ".chars().collect();
    for c in chars {
        if c == ' ' { glyphs.push(Glyph { code: 32, advance: 320, contours: vec![] }); continue; }
        let strokes = glyph_strokes(c).unwrap_or_default();
        let contours = strokes.iter().filter(|p| p.len() >= 2)
            .map(|p| stroke_contour(p, weight / 2.0)).collect();
        glyphs.push(Glyph { code: c as u32, advance: 680, contours });
    }
    glyphs
}

// ---- TTF writer ----
fn u16b(v: &mut Vec<u8>, x: u16) { v.extend_from_slice(&x.to_be_bytes()); }
fn i16b(v: &mut Vec<u8>, x: i16) { v.extend_from_slice(&x.to_be_bytes()); }
fn u32b(v: &mut Vec<u8>, x: u32) { v.extend_from_slice(&x.to_be_bytes()); }
fn checksum(data: &[u8]) -> u32 {
    let mut sum: u32 = 0;
    let mut i = 0;
    while i < data.len() {
        let mut word = [0u8; 4];
        for j in 0..4 { if i + j < data.len() { word[j] = data[i + j]; } }
        sum = sum.wrapping_add(u32::from_be_bytes(word));
        i += 4;
    }
    sum
}
fn pad4(v: &mut Vec<u8>) { while v.len() % 4 != 0 { v.push(0); } }

fn glyf_table(glyphs: &[Glyph]) -> (Vec<u8>, Vec<u32>) {
    let mut data = Vec::new();
    let mut offsets = Vec::new();
    for g in glyphs {
        offsets.push(data.len() as u32);
        if g.contours.is_empty() { continue; }
        let all: Vec<&(i16, i16)> = g.contours.iter().flatten().collect();
        let xmin = all.iter().map(|p| p.0).min().unwrap();
        let ymin = all.iter().map(|p| p.1).min().unwrap();
        let xmax = all.iter().map(|p| p.0).max().unwrap();
        let ymax = all.iter().map(|p| p.1).max().unwrap();
        i16b(&mut data, g.contours.len() as i16);
        i16b(&mut data, xmin); i16b(&mut data, ymin); i16b(&mut data, xmax); i16b(&mut data, ymax);
        let mut end = 0u16;
        for c in &g.contours { end += c.len() as u16; u16b(&mut data, end - 1); }
        u16b(&mut data, 0); // instruction length
        for c in &g.contours { for _ in c { data.push(0x01); } } // on-curve, int16 deltas
        let mut prev = 0i16;
        for c in &g.contours { for p in c { i16b(&mut data, p.0 - prev); prev = p.0; } }
        let mut prev = 0i16;
        for c in &g.contours { for p in c { i16b(&mut data, p.1 - prev); prev = p.1; } }
        pad4(&mut data);
    }
    offsets.push(data.len() as u32);
    (data, offsets)
}

fn write_ttf(name: &str, weight: f64) -> Vec<u8> {
    let glyphs = build_glyphs(weight);
    let n = glyphs.len() as u16;
    let (glyf, offsets) = glyf_table(&glyphs);

    let mut head = Vec::new();
    u32b(&mut head, 0x00010000); u32b(&mut head, 0x00010000);
    u32b(&mut head, 0); // checkSumAdjustment placeholder
    u32b(&mut head, 0x5F0F3CF5);
    u16b(&mut head, 0x000B); u16b(&mut head, 1000); // flags, unitsPerEm
    head.extend_from_slice(&[0u8; 16]); // created/modified
    i16b(&mut head, 0); i16b(&mut head, -300); i16b(&mut head, 700); i16b(&mut head, 800);
    u16b(&mut head, 0); u16b(&mut head, 2); i16b(&mut head, 2);
    i16b(&mut head, 0); i16b(&mut head, 1); // indexToLocFormat=long? set below
    // fix: indexToLocFormat is second-last i16 = 1 (long), glyphDataFormat 0
    let l = head.len(); head[l - 4] = 0; head[l - 3] = 1; head[l - 2] = 0; head[l - 1] = 0;

    let mut hhea = Vec::new();
    u32b(&mut hhea, 0x00010000);
    i16b(&mut hhea, 800); i16b(&mut hhea, -300); i16b(&mut hhea, 0);
    u16b(&mut hhea, 680); i16b(&mut hhea, 0); i16b(&mut hhea, 0); i16b(&mut hhea, 700);
    i16b(&mut hhea, 1); i16b(&mut hhea, 0);
    i16b(&mut hhea, 0); i16b(&mut hhea, 0); i16b(&mut hhea, 0); i16b(&mut hhea, 0);
    i16b(&mut hhea, 0); i16b(&mut hhea, 0); u16b(&mut hhea, n);

    let mut maxp = Vec::new();
    u32b(&mut maxp, 0x00010000); u16b(&mut maxp, n);
    for _ in 0..13 { u16b(&mut maxp, 0); }
    let max_points = glyphs.iter().map(|g| g.contours.iter().map(|c| c.len()).sum::<usize>()).max().unwrap_or(0) as u16;
    maxp[6] = (max_points >> 8) as u8; maxp[7] = max_points as u8;

    let mut hmtx = Vec::new();
    for g in &glyphs { u16b(&mut hmtx, g.advance); i16b(&mut hmtx, 0); }

    // cmap format 4
    let mut mapped: Vec<(u16, u16)> = glyphs.iter().enumerate().skip(1)
        .map(|(i, g)| (g.code as u16, i as u16)).collect();
    mapped.sort();
    let seg = mapped.len() + 1;
    let mut cmap4 = Vec::new();
    u16b(&mut cmap4, 4); u16b(&mut cmap4, 16 + 8 * seg as u16); u16b(&mut cmap4, 0);
    u16b(&mut cmap4, 2 * seg as u16);
    let pow = (seg as f64).log2().floor() as u16;
    u16b(&mut cmap4, 2 * (1 << pow)); u16b(&mut cmap4, pow); u16b(&mut cmap4, 2 * seg as u16 - 2 * (1 << pow));
    for (code, _) in &mapped { u16b(&mut cmap4, *code); }
    u16b(&mut cmap4, 0xFFFF);
    u16b(&mut cmap4, 0);
    for (code, _) in &mapped { u16b(&mut cmap4, *code); }
    u16b(&mut cmap4, 0xFFFF);
    for (code, gid) in &mapped { i16b(&mut cmap4, (*gid as i32 - *code as i32) as i16); }
    i16b(&mut cmap4, 1);
    for _ in 0..seg { u16b(&mut cmap4, 0); }
    let mut cmap = Vec::new();
    u16b(&mut cmap, 0); u16b(&mut cmap, 1); u16b(&mut cmap, 3); u16b(&mut cmap, 1); u32b(&mut cmap, 12);
    cmap.extend_from_slice(&cmap4);

    let mut loca = Vec::new();
    for o in &offsets { u32b(&mut loca, *o); }

    // name table
    let records: Vec<(u16, String)> = vec![
        (1, name.to_string()), (2, "Regular".into()), (4, format!("{} Regular", name)),
        (6, format!("{}-Regular", name.replace(' ', ""))), (16, name.to_string()),
    ];
    let mut name_tab = Vec::new();
    u16b(&mut name_tab, 0); u16b(&mut name_tab, records.len() as u16);
    u16b(&mut name_tab, 6 + 12 * records.len() as u16);
    let mut storage = Vec::new();
    for (id, text) in &records {
        let utf16: Vec<u8> = text.encode_utf16().flat_map(|u| u.to_be_bytes()).collect();
        u16b(&mut name_tab, 3); u16b(&mut name_tab, 1); u16b(&mut name_tab, 0x0409);
        u16b(&mut name_tab, *id); u16b(&mut name_tab, utf16.len() as u16);
        u16b(&mut name_tab, storage.len() as u16);
        storage.extend_from_slice(&utf16);
    }
    name_tab.extend_from_slice(&storage);

    let mut post = Vec::new();
    u32b(&mut post, 0x00030000); u32b(&mut post, 0);
    i16b(&mut post, -100); i16b(&mut post, 50);
    u32b(&mut post, 0); u32b(&mut post, 0); u32b(&mut post, 0); u32b(&mut post, 0); u32b(&mut post, 0);

    let mut os2 = vec![0u8; 96];
    os2[0] = 0; os2[1] = 4; // version 4
    let avg = 600i16; os2[2] = (avg >> 8) as u8; os2[3] = avg as u8;
    let wclass = ((weight / 10.0) as u16).clamp(100, 900);
    os2[4] = (wclass >> 8) as u8; os2[5] = wclass as u8;
    os2[6] = 0; os2[7] = 5; // width class
    os2[68] = 0x02; // fsSelection regular (offset 62 in v4? set both safe bits)
    os2[62] = 0x00; os2[63] = 0x40;
    let asc = 800i16; os2[68] = (asc >> 8) as u8; os2[69] = asc as u8;
    let desc = (-300i16) as u16; os2[70] = (desc >> 8) as u8; os2[71] = desc as u8;

    let tables: Vec<(&str, Vec<u8>)> = vec![
        ("OS/2", os2), ("cmap", cmap), ("glyf", glyf), ("head", head),
        ("hhea", hhea), ("hmtx", hmtx), ("loca", loca), ("maxp", maxp),
        ("name", name_tab), ("post", post),
    ];
    let num = tables.len();
    let mut out = Vec::new();
    u32b(&mut out, 0x00010000);
    u16b(&mut out, num as u16);
    let pow = (num as f64).log2().floor() as u16;
    u16b(&mut out, 16 * (1 << pow)); u16b(&mut out, pow); u16b(&mut out, 16 * num as u16 - 16 * (1 << pow));
    let mut offset = 12 + 16 * num;
    let mut entries = Vec::new();
    for (tag, data) in &tables {
        entries.push((tag.to_string(), checksum(data), offset as u32, data.len() as u32));
        offset += data.len();
        if offset % 4 != 0 { offset += 4 - offset % 4; }
    }
    for (tag, sum, off, len) in &entries {
        out.extend_from_slice(tag.as_bytes());
        u32b(&mut out, *sum); u32b(&mut out, *off); u32b(&mut out, *len);
    }
    for (_, data) in &tables { out.extend_from_slice(data); pad4(&mut out); }
    // checkSumAdjustment
    let total = checksum(&out);
    let adj = 0xB1B0AFBAu32.wrapping_sub(total);
    let head_off = entries.iter().find(|e| e.0 == "head").unwrap().2 as usize;
    out[head_off + 8..head_off + 12].copy_from_slice(&adj.to_be_bytes());
    out
}

fn specimen_svg(name: &str, weight: f64) -> String {
    let mut svg = String::from("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1100\" height=\"520\" font-family=\"sans-serif\"><rect width=\"1100\" height=\"520\" fill=\"#ffffff\"/>");
    svg += &format!("<text x=\"40\" y=\"50\" font-size=\"28\" font-weight=\"bold\">{}</text>", esc(name));
    let lines = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz", "0123456789.,!?"];
    for (row, line) in lines.iter().enumerate() {
        let y0 = 90.0 + row as f64 * 85.0;
        for (col, c) in line.chars().enumerate() {
            let x0 = 40.0 + col as f64 * 80.0;
            if let Some(strokes) = glyph_strokes(c) {
                for poly in strokes {
                    let contour = stroke_contour(&poly, weight / 2.0);
                    let pts: Vec<String> = contour.iter()
                        .map(|p| format!("{:.1},{:.1}", x0 + p.0 as f64 * 0.09, y0 + 63.0 - p.1 as f64 * 0.09)).collect();
                    svg += &format!("<polygon points=\"{}\" fill=\"#1a1a2e\"/>", pts.join(" "));
                }
            }
        }
    }
    svg += "</svg>";
    svg
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let opt = |n: &str| args.iter().position(|a| a == n).and_then(|i| args.get(i + 1)).cloned();
    let name = opt("--name").unwrap_or_else(|| "VerdictSans".into());
    let weight: f64 = opt("--weight").and_then(|v| v.parse().ok()).unwrap_or(90.0);
    let out = opt("--out").unwrap_or_else(|| format!("{}.ttf", name.replace(' ', "")));
    if !(20.0..=220.0).contains(&weight) { eprintln!("weight must be 20..220"); exit(2); }
    let ttf = write_ttf(&name, weight);
    fs::write(&out, &ttf).unwrap_or_else(|e| { eprintln!("{}", e); exit(2); });
    let mut specimen = String::new();
    if let Some(sp) = opt("--specimen") {
        fs::write(&sp, specimen_svg(&name, weight)).unwrap();
        specimen = format!(",\"specimen\":\"{}\"", sp);
    }
    println!("{{\"verdict\":\"pass\",\"font\":\"{}\",\"weight\":{},\"glyphs\":{},\"ttf\":\"{}\",\"ttfBytes\":{}{}}}",
        name, weight, build_glyphs(weight).len(), out, ttf.len(), specimen);
}
