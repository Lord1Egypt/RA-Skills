// floorverdict — floor plan engine, pure Rust, zero crates.
// Usage: floorverdict --brief "3bed 2bath 1200sqft 2floor" [out.svg]
// Brief -> dimensioned SVG plan + DXF + JSON verdict/BOQ report.
use std::env;
use std::fs;
use std::process::exit;

#[derive(Clone)]
struct Room { name: String, x: f64, y: f64, w: f64, h: f64 }
#[derive(Clone)]
struct Opening { room: String, wall: String, at: f64, width: f64, kind: String }

fn esc(s: &str) -> String { s.replace('&', "&amp;").replace('<', "&lt;") }
fn num_before(s: &str, keys: &[&str], default: f64) -> f64 {
    let low = s.to_lowercase();
    for k in keys {
        if let Some(i) = low.find(k) {
            let before: String = low[..i].chars().rev().take_while(|c| c.is_ascii_digit() || *c == ' ').collect();
            let digits: String = before.chars().rev().filter(|c| c.is_ascii_digit()).collect();
            if let Ok(v) = digits.parse() { return v; }
        }
    }
    default
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if args.first().map(|s| s.as_str()) != Some("--brief") || args.len() < 2 {
        eprintln!("usage: floorverdict --brief \"3bed 2bath 1200sqft 2floor\" [out.svg]");
        exit(2);
    }
    let brief = &args[1];
    let out_svg = args.get(2).cloned();
    let bed = num_before(brief, &["bed"], 2.0) as usize;
    let bath = num_before(brief, &["bath"], 1.0) as usize;
    let sqft = num_before(brief, &["sqft", "sq ft", "sf"], 1000.0);
    let floors = num_before(brief, &["floor", "storey", "tala"], 1.0) as usize;

    let w_total = (sqft * 1.4).sqrt().round();
    let h_total = (sqft / w_total).round();
    let top_h = 13.0; let hall_h = 4.0; let bot_h = h_total - top_h - hall_h;
    let liv_w = (w_total * 0.58).round();
    let stair_w = if floors > 1 { 7.0 } else { 0.0 };
    let mut rooms: Vec<Room> = vec![
        Room { name: "Living".into(), x: 0.0, y: 0.0, w: liv_w, h: top_h },
        Room { name: "Kitchen".into(), x: liv_w, y: 0.0, w: w_total - liv_w - stair_w, h: top_h },
        Room { name: "Hallway".into(), x: 0.0, y: top_h, w: w_total, h: hall_h },
    ];
    let mut doors: Vec<Opening> = vec![
        Opening { room: "Living".into(), wall: "south".into(), at: 2.0, width: 3.0, kind: "door".into() },
        Opening { room: "Kitchen".into(), wall: "south".into(), at: 2.0, width: 3.0, kind: "door".into() },
        Opening { room: "Hallway".into(), wall: "north".into(), at: 2.0, width: 3.0, kind: "door".into() },
    ];
    let mut windows: Vec<Opening> = vec![
        Opening { room: "Living".into(), wall: "north".into(), at: 2.0, width: (liv_w - 4.0).min(10.0), kind: "window".into() },
        Opening { room: "Living".into(), wall: "west".into(), at: 3.0, width: 6.0, kind: "window".into() },
        Opening { room: "Kitchen".into(), wall: "north".into(), at: 2.0, width: 6.0, kind: "window".into() },
    ];
    if floors > 1 {
        rooms.push(Room { name: "Stair".into(), x: w_total - 7.0, y: 0.0, w: 7.0, h: 13.0 });
        doors.push(Opening { room: "Stair".into(), wall: "south".into(), at: 2.0, width: 3.0, kind: "door".into() });
        windows.push(Opening { room: "Stair".into(), wall: "east".into(), at: 4.0, width: 3.0, kind: "window".into() });
    }
    let bath_w = 5.0;
    let bed_total = w_total - bath as f64 * bath_w;
    let bed_w = (bed_total / bed as f64).floor();
    let mut x = 0.0;
    for i in 0..bed {
        let w = if i == bed - 1 { bed_total - bed_w * (bed - 1) as f64 } else { bed_w };
        let name = format!("Bedroom {}", i + 1);
        rooms.push(Room { name: name.clone(), x, y: top_h + hall_h, w, h: bot_h });
        doors.push(Opening { room: name.clone(), wall: "north".into(), at: 2.0, width: 3.0, kind: "door".into() });
        windows.push(Opening { room: name, wall: "south".into(), at: 2.0, width: (w - 3.0).min(6.0), kind: "window".into() });
        x += w;
    }
    for i in 0..bath {
        let bath_h = bot_h.min(8.0);
        let name = format!("Bathroom {}", i + 1);
        rooms.push(Room { name: name.clone(), x, y: top_h + hall_h, w: bath_w, h: bath_h });
        doors.push(Opening { room: name.clone(), wall: "north".into(), at: 1.0, width: 2.5, kind: "door".into() });
        windows.push(Opening { room: name, wall: "east".into(), at: 2.0, width: 2.0, kind: "window".into() });
        if bot_h > bath_h + 2.0 {
            let sname = format!("Store {}", i + 1);
            rooms.push(Room { name: sname.clone(), x, y: top_h + hall_h + bath_h, w: bath_w, h: bot_h - bath_h });
            doors.push(Opening { room: sname, wall: "north".into(), at: 1.0, width: 2.5, kind: "door".into() });
        }
        x += bath_w;
    }

    // ---- checks ----
    let mut findings: Vec<String> = Vec::new();
    let mut add = |level: &str, rule: &str, msg: String, f: &mut Vec<String>| {
        f.push(format!("{{\"level\":\"{}\",\"rule\":\"{}\",\"message\":\"{}\"}}", level, rule, msg.replace('"', "'")));
    };
    for i in 0..rooms.len() { for j in i + 1..rooms.len() {
        let (a, b) = (&rooms[i], &rooms[j]);
        let ox = (a.x + a.w).min(b.x + b.w) - a.x.max(b.x);
        let oy = (a.y + a.h).min(b.y + b.h) - a.y.max(b.y);
        if ox > 0.01 && oy > 0.01 { add("fail", "room-overlap", format!("{} overlaps {} by {:.1} sqft", a.name, b.name, ox * oy), &mut findings); }
    } }
    for r in &rooms {
        let area = r.w * r.h;
        let habitable = r.name.contains("Bedroom") || r.name.contains("Living");
        if habitable && area < 102.0 { add("warn", "bnbc-habitable-area", format!("{} is {} sqft; BNBC 2020 habitable rooms want >=102 sqft", r.name, area), &mut findings); }
        if habitable && r.w.min(r.h) < 9.5 { add("warn", "bnbc-habitable-width", format!("{} narrow side {}ft; BNBC wants >=9.5ft", r.name, r.w.min(r.h)), &mut findings); }
        if !r.name.contains("Bathroom") && !r.name.contains("Store") && !r.name.contains("Hallway") {
            let win_w: f64 = windows.iter().filter(|w| w.room == r.name).map(|w| w.width).sum();
            if win_w * 4.0 < area * 0.08 { add("warn", "low-light-ventilation", format!("{} window area under 8% of floor area", r.name), &mut findings); }
        }
        if !r.name.contains("Hallway") && r.w.max(r.h) > 20.0 {
            add("warn", "long-span", format!("{} spans {}ft; over 20ft needs a beam/column line", r.name, r.w.max(r.h)), &mut findings);
        }
        if !doors.iter().any(|d| d.room == r.name) { add("warn", "room-no-door", format!("{} has no door", r.name), &mut findings); }
    }
    let aspect = w_total.max(h_total) / w_total.min(h_total);
    if aspect > 3.0 { add("warn", "seismic-aspect-ratio", format!("Plan aspect {:.1}:1 exceeds 3:1; long thin plans twist in earthquakes", aspect), &mut findings); }
    let wall_len: f64 = rooms.iter().map(|r| 2.0 * (r.w + r.h)).sum();
    add("info", "structural-estimate", format!("Wall length ~{}ft. Column grid every 10-12ft at wall junctions, continuous floor to roof", wall_len.round()), &mut findings);
    add("info", "seismic-note", "Symmetric plan, shear walls both directions, tie beams at lintel level, no soft ground floor without engineering. Flags plan-shape risk only; not a structural engineer or soil test".into(), &mut findings);
    if floors > 1 {
        add("info", "stair-design", "Stair: 10ft floor height, 18 risers at 6.7in, 10in treads, dog-legged in 7x13ft room".into(), &mut findings);
        add("info", "future-floor", "Foundation and columns sized for final floor count from day one".into(), &mut findings);
    }
    add("info", "roof-drainage", "Roof slope 1:100 to outlets, waterproof + insulation, overflow spouts".into(), &mut findings);
    add("info", "foundation", "Foundation follows soil test; plinth at least 450mm above road centre (BNBC)".into(), &mut findings);

    let total_area: f64 = rooms.iter().map(|r| r.w * r.h).sum();

    // ---- SVG ----
    let (s, pad) = (28.0, 58.0);
    let (w_px, h_px) = (w_total * s + pad * 2.0, h_total * s + pad * 2.0 + 30.0);
    let fills = ["#eef2ff", "#fef3c7", "#dcfce7", "#fce7f3", "#e0f2fe", "#f3e8ff", "#ffedd5", "#ecfccb"];
    let mut svg = format!("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{:.0}\" height=\"{:.0}\" viewBox=\"0 0 {:.0} {:.0}\" font-family=\"sans-serif\"><rect width=\"{:.0}\" height=\"{:.0}\" fill=\"#ffffff\"/>", w_px, h_px, w_px, h_px, w_px, h_px);
    svg += &format!("<text x=\"{}\" y=\"26\" font-size=\"17\" font-weight=\"bold\" fill=\"#1a1a2e\">{} bed {} bath ~{} sqft{} — {} sqft</text>", pad, bed, bath, sqft, if floors > 1 { format!(", {} floors", floors) } else { String::new() }, total_area);
    for (i, r) in rooms.iter().enumerate() {
        let (x, y, w, h) = (pad + r.x * s, pad + 10.0 + r.y * s, r.w * s, r.h * s);
        svg += &format!("<rect x=\"{:.0}\" y=\"{:.0}\" width=\"{:.0}\" height=\"{:.0}\" fill=\"{}\" stroke=\"#1a1a2e\" stroke-width=\"3\"/>", x, y, w, h, fills[i % fills.len()]);
        svg += &format!("<text x=\"{:.0}\" y=\"{:.0}\" font-size=\"13\" font-weight=\"bold\" text-anchor=\"middle\" fill=\"#1a1a2e\">{}</text>", x + w / 2.0, y + h / 2.0 - 4.0, esc(&r.name));
        svg += &format!("<text x=\"{:.0}\" y=\"{:.0}\" font-size=\"11\" text-anchor=\"middle\" fill=\"#555\">{}' x {}' · {} sqft</text>", x + w / 2.0, y + h / 2.0 + 13.0, r.w, r.h, r.w * r.h);
    }
    // furniture
    let furn: Vec<(&str, Vec<(&str, f64, f64)>)> = vec![
        ("Bedroom", vec![("Bed", 5.0, 6.5), ("Wardrobe", 4.0, 2.0)]),
        ("Living", vec![("Sofa", 7.0, 3.0), ("TV", 4.0, 1.0)]),
        ("Kitchen", vec![("Counter", 6.0, 2.0), ("Stove", 2.5, 2.0)]),
        ("Bathroom", vec![("WC", 1.5, 2.5), ("Sink", 2.0, 1.5), ("Shower", 3.0, 3.0)]),
    ];
    for r in &rooms {
        if let Some((_, items)) = furn.iter().find(|(k, _)| r.name.contains(k)) {
            let mut fx = r.x + 0.4;
            for (label, fw, fh) in items {
                if fx + fw > r.x + r.w - 0.2 || *fh > r.h - 1.0 { continue; }
                let (x, y) = (pad + fx * s, pad + 10.0 + (r.y + 0.4) * s);
                svg += &format!("<rect x=\"{:.0}\" y=\"{:.0}\" width=\"{:.0}\" height=\"{:.0}\" fill=\"#ffffff\" fill-opacity=\"0.65\" stroke=\"#94a3b8\" stroke-dasharray=\"4 3\"/>", x, y, fw * s, fh * s);
                svg += &format!("<text x=\"{:.0}\" y=\"{:.0}\" font-size=\"9\" text-anchor=\"middle\" fill=\"#64748b\">{}</text>", x + fw * s / 2.0, y + fh * s / 2.0 + 3.0, label);
                fx += fw + 0.4;
            }
        }
    }
    // openings + door swings
    let by_name = |n: &str| rooms.iter().find(|r| r.name == n);
    for o in doors.iter().chain(windows.iter()) {
        if let Some(r) = by_name(&o.room) {
            let wid = o.width * s;
            let (x, y, w, h) = match o.wall.as_str() {
                "north" => (pad + (r.x + o.at) * s, pad + 10.0 + r.y * s - 3.0, wid, 6.0),
                "south" => (pad + (r.x + o.at) * s, pad + 10.0 + (r.y + r.h) * s - 3.0, wid, 6.0),
                "west" => (pad + r.x * s - 3.0, pad + 10.0 + (r.y + o.at) * s, 6.0, wid),
                _ => (pad + (r.x + r.w) * s - 3.0, pad + 10.0 + (r.y + o.at) * s, 6.0, wid),
            };
            let (fill, stroke) = if o.kind == "door" { ("#ffffff", "#b45309") } else { ("#7dd3fc", "#0369a1") };
            svg += &format!("<rect x=\"{:.0}\" y=\"{:.0}\" width=\"{:.0}\" height=\"{:.0}\" fill=\"{}\" stroke=\"{}\" stroke-width=\"1.5\"/>", x, y, w, h, fill, stroke);
            if o.kind == "door" {
                let (hx, hy) = match o.wall.as_str() {
                    "north" => (pad + (r.x + o.at) * s, pad + 10.0 + r.y * s),
                    "south" => (pad + (r.x + o.at) * s, pad + 10.0 + (r.y + r.h) * s),
                    "west" => (pad + r.x * s, pad + 10.0 + (r.y + o.at) * s),
                    _ => (pad + (r.x + r.w) * s, pad + 10.0 + (r.y + o.at) * s),
                };
                svg += &format!("<path d=\"M {:.0} {:.0} A {:.0} {:.0} 0 0 1 {:.0} {:.0}\" fill=\"none\" stroke=\"#b45309\" stroke-dasharray=\"3 3\"/>", hx + wid, hy, wid, wid, hx, hy + wid);
            }
        }
    }
    // column markers
    let mut col_xs: Vec<f64> = vec![0.0, w_total];
    let mut col_ys: Vec<f64> = vec![0.0, h_total];
    for r in &rooms { col_xs.push(r.x); col_xs.push(r.x + r.w); col_ys.push(r.y); col_ys.push(r.y + r.h); }
    col_xs.sort_by(|a, b| a.partial_cmp(b).unwrap()); col_xs.dedup();
    col_ys.sort_by(|a, b| a.partial_cmp(b).unwrap()); col_ys.dedup();
    let mut col_count = 0;
    for cx in &col_xs { for cy in &col_ys {
        svg += &format!("<rect x=\"{:.0}\" y=\"{:.0}\" width=\"10\" height=\"10\" fill=\"#dc2626\" fill-opacity=\"0.85\"/>", pad + cx * s - 5.0, pad + 10.0 + cy * s - 5.0);
        col_count += 1;
    } }
    // dimensions, north, scale bar
    svg += &format!("<line x1=\"{}\" y1=\"{}\" x2=\"{:.0}\" y2=\"{}\" stroke=\"#334155\"/><text x=\"{:.0}\" y=\"{}\" font-size=\"11\" text-anchor=\"middle\" fill=\"#334155\">{}'-0\"</text>", pad, pad - 14.0, pad + w_total * s, pad - 14.0, pad + w_total * s / 2.0, pad - 18.0, w_total);
    svg += &format!("<text x=\"{:.0}\" y=\"{}\" font-size=\"11\" fill=\"#334155\">■ column positions ({}, verify with structural engineer)</text>", pad, h_px - 30.0, col_count);
    let (nx, ny) = (w_px - 34.0, 34.0);
    svg += &format!("<circle cx=\"{:.0}\" cy=\"{}\" r=\"15\" fill=\"none\" stroke=\"#334155\"/><text x=\"{:.0}\" y=\"{}\" font-size=\"11\" font-weight=\"bold\" text-anchor=\"middle\" fill=\"#1a1a2e\">N</text>", nx, ny, nx, ny - 19.0);
    for i in 0..4 {
        svg += &format!("<rect x=\"{:.0}\" y=\"{:.0}\" width=\"{:.0}\" height=\"6\" fill=\"{}\" stroke=\"#1a1a2e\"/>", pad + i as f64 * 5.0 * s, h_px - 16.0, 5.0 * s, if i % 2 == 1 { "#ffffff" } else { "#1a1a2e" });
    }
    svg += "</svg>";
    // DXF
    let mut dxf = String::from("0\nSECTION\n2\nENTITIES\n");
    for r in &rooms {
        for (x1, y1, x2, y2) in [(r.x, r.y, r.x + r.w, r.y), (r.x + r.w, r.y, r.x + r.w, r.y + r.h), (r.x + r.w, r.y + r.h, r.x, r.y + r.h), (r.x, r.y + r.h, r.x, r.y)] {
            dxf += &format!("0\nLINE\n8\nWALLS\n10\n{}\n20\n{}\n30\n0\n11\n{}\n21\n{}\n31\n0\n", x1, -y1, x2, -y2);
        }
    }
    dxf += "0\nENDSEC\n0\nEOF\n";
    if let Some(ref o) = out_svg {
        let _ = fs::write(o, &svg);
        let _ = fs::write(o.replace(".svg", ".dxf"), &dxf);
    }
    let verdict = if findings.iter().any(|f| f.contains("\"fail\"")) { "fail" }
        else if findings.iter().any(|f| f.contains("\"warn\"")) { "warn" } else { "pass" };
    println!("{{\"verdict\":\"{}\",\"rooms\":{},\"totalAreaSqft\":{},\"boq\":{{\"note\":\"Estimate only (Bangladesh 2026 thumb rules, checked 2026-12-16). Excludes land, approvals, VAT.\",\"rodKg\":{},\"cementBags\":{},\"bricks\":{},\"totalBDT\":{{\"greyStructure\":[{},{}],\"standardFinish\":[{},{}]}}}},\"findings\":[{}],\"svg\":{},\"svgBytes\":{}}}",
        verdict, rooms.len(), total_area,
        (total_area * 4.5).round(), (total_area * 0.4).round(), (total_area * 10.0).round(),
        (total_area * 1750.0).round(), (total_area * 2350.0).round(),
        (total_area * 2200.0).round(), (total_area * 3600.0).round(),
        findings.join(","), out_svg.map(|o| format!("\"{}\"", o)).unwrap_or("null".into()), svg.len());
    if verdict == "fail" { exit(1); }
}
