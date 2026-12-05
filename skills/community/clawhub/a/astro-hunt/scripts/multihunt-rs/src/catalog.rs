use std::collections::{HashMap, HashSet};
use std::fs::File;
use std::io::{BufRead, BufReader};
use std::path::Path;

use anyhow::Result;
use serde::Deserialize;

#[derive(Debug, Clone, Default)]
pub struct StarMeta {
    pub tmag: Option<f64>,
    pub teff: Option<f64>,
    pub rad: Option<f64>,
    pub ra: Option<f64>,
    pub dec: Option<f64>,
    pub crowd: Option<f64>,
    pub sig_bin: Option<f64>,
    pub cams: HashMap<u8, u8>,
}

#[derive(Deserialize)]
struct ResultLine {
    tic: Option<u64>,
    status: Option<String>,
    tmag: Option<f64>,
    teff: Option<f64>,
    rad: Option<f64>,
    ra: Option<f64>,
    dec: Option<f64>,
    crowd: Option<f64>,
    sig_bin: Option<f64>,
    cam: Option<u8>,
    events: Option<Vec<EventStub>>,
}

#[derive(Deserialize)]
struct EventStub {
    t: f64,
    snr_red: Option<f64>,
}

pub struct KnownCatalogs {
    pub toi: HashSet<u64>,
    pub ctoi: HashSet<u64>,
    pub tce: HashSet<u64>,
    pub eb: HashSet<u64>,
}

impl KnownCatalogs {
    pub fn load(data_dir: &Path) -> Result<Self> {
        let toi_path = if data_dir.join("toi_new.csv").exists() {
            data_dir.join("toi_new.csv")
        } else {
            data_dir.join("toi.csv")
        };
        let ctoi_path = if data_dir.join("ctoi_new.csv").exists() {
            data_dir.join("ctoi_new.csv")
        } else {
            data_dir.join("ctoi.csv")
        };
        let eb_path = if data_dir.join("prsa22_full.csv").exists() {
            data_dir.join("prsa22_full.csv")
        } else {
            data_dir.join("prsa22_eb.csv")
        };

        Ok(Self {
            toi: load_tic_csv(&toi_path, &["TIC ID", "tic_id", "TIC"])?,
            ctoi: load_tic_csv(&ctoi_path, &["TIC ID", "tic_id", "TIC"])?,
            tce: load_tic_csv(
                &data_dir.join("tce_all.csv"),
                &["ticid", "TIC", "tic", "tic_id"],
            )?,
            eb: load_tic_csv(&eb_path, &["TIC", "tic", "TIC ID"])?,
        })
    }

    pub fn flags(&self, tic: u64) -> String {
        let mut s = String::new();
        if self.toi.contains(&tic) {
            s.push('T');
        }
        if self.ctoi.contains(&tic) {
            s.push('C');
        }
        if self.tce.contains(&tic) {
            s.push('E');
        }
        if self.eb.contains(&tic) {
            s.push('P');
        }
        s
    }
}

fn load_tic_csv(path: &Path, candidates: &[&str]) -> Result<HashSet<u64>> {
    let mut set = HashSet::new();
    if !path.exists() {
        return Ok(set);
    }
    let file = File::open(path)?;
    let reader = BufReader::new(file);
    let mut lines = reader.lines();
    let Some(Ok(header)) = lines.next() else {
        return Ok(set);
    };
    let cols: Vec<&str> = header
        .split(',')
        .map(|s| s.trim().trim_matches('"'))
        .collect();
    let Some(idx) = cols.iter().position(|c| candidates.contains(c)) else {
        return Ok(set);
    };
    for line in lines.map_while(Result::ok) {
        if let Some(field) = line.split(',').nth(idx) {
            let clean = field.trim().trim_matches('"');
            if let Ok(v) = clean.parse::<u64>() {
                set.insert(v);
            } else if let Ok(vf) = clean.parse::<f64>()
                && vf.is_finite()
                && vf > 0.0
            {
                set.insert(vf as u64);
            }
        }
    }
    Ok(set)
}

pub struct SystematicsMap {
    times: HashMap<(u8, u8), Vec<f64>>,
    base: HashMap<(u8, u8), f64>,
}

impl SystematicsMap {
    pub fn is_systematic_epoch(&self, sector_idx: u8, cam: u8, t: f64) -> bool {
        let Some(arr) = self.times.get(&(sector_idx, cam)) else {
            return false;
        };
        let lo = arr.partition_point(|&x| x < t - 0.08);
        let hi = arr.partition_point(|&x| x <= t + 0.08);
        let cc = (hi - lo) as f64;
        let b = self
            .base
            .get(&(sector_idx, cam))
            .copied()
            .unwrap_or(1.0)
            .max(1.0);
        cc > 4.0 * b + 3.0
    }
}

/// Lists the per-sector result directories (`sNNN`) under `results_dir`, sorted by sector.
///
/// Set `MULTIHUNT_SECTORS` (comma-separated, e.g. `106,107,108`) to restrict the search.
pub fn discover_sectors(results_dir: &Path) -> Result<Vec<(u8, String)>> {
    let wanted: Option<HashSet<u8>> = std::env::var("MULTIHUNT_SECTORS")
        .ok()
        .map(|v| v.split(',').filter_map(|x| x.trim().parse().ok()).collect());
    let mut out = Vec::new();
    for entry in std::fs::read_dir(results_dir)? {
        let name = entry?.file_name().to_string_lossy().into_owned();
        let Some(num) = name.strip_prefix('s') else {
            continue;
        };
        if num.len() != 3 || !num.bytes().all(|b| b.is_ascii_digit()) {
            continue;
        }
        let Ok(sector) = num.parse::<u8>() else {
            continue;
        };
        if wanted.as_ref().is_none_or(|w| w.contains(&sector)) {
            out.push((sector, name));
        }
    }
    out.sort_unstable();
    Ok(out)
}

/// Loads star metadata and per-(sector, camera) systematic event times from `sNNN/results.jsonl`.
pub fn load_metadata_and_sys(
    results_dir: &Path,
) -> Result<(HashMap<u64, StarMeta>, SystematicsMap)> {
    let sectors = discover_sectors(results_dir)?;
    let mut meta: HashMap<u64, StarMeta> = HashMap::new();
    let mut times: HashMap<(u8, u8), Vec<f64>> = HashMap::new();

    for (s_num, s_name) in sectors {
        let path = results_dir.join(&s_name).join("results.jsonl");
        if !path.exists() {
            continue;
        }
        let reader = BufReader::new(File::open(&path)?);
        for line in reader.lines().map_while(Result::ok) {
            let Ok(row) = serde_json::from_str::<ResultLine>(&line) else {
                continue;
            };
            let Some(tic) = row.tic else {
                continue;
            };
            if matches!(row.status.as_deref(), Some(st) if st != "ok") {
                continue;
            }
            let entry = meta.entry(tic).or_default();
            if entry.tmag.is_none() {
                entry.tmag = row.tmag;
            }
            if entry.teff.is_none() {
                entry.teff = row.teff;
            }
            if entry.rad.is_none() {
                entry.rad = row.rad;
            }
            if entry.ra.is_none() {
                entry.ra = row.ra;
            }
            if entry.dec.is_none() {
                entry.dec = row.dec;
            }
            if let Some(cr) = row.crowd {
                entry.crowd = Some(entry.crowd.map_or(cr, |old| old.min(cr)));
            }
            if let Some(sb) = row.sig_bin {
                entry.sig_bin = Some(entry.sig_bin.map_or(sb, |old| old.min(sb)));
            }
            if let Some(cam) = row.cam {
                entry.cams.insert(s_num, cam);
                if let Some(evs) = row.events {
                    let vec = times.entry((s_num, cam)).or_default();
                    for ev in evs {
                        if ev.snr_red.unwrap_or(0.0) > 5.0 && ev.t.is_finite() {
                            vec.push(ev.t);
                        }
                    }
                }
            }
        }
    }

    let mut base: HashMap<(u8, u8), f64> = HashMap::new();
    for (&k, v) in &mut times {
        v.sort_by(f64::total_cmp);
        if v.len() >= 10 {
            let t0 = v[0];
            let t1 = v[v.len() - 1];
            let mut counts: Vec<f64> = (0..150)
                .map(|i| {
                    let tg = t0 + (t1 - t0) * (i as f64) / 149.0;
                    let lo = v.partition_point(|&x| x < tg - 0.08);
                    let hi = v.partition_point(|&x| x <= tg + 0.08);
                    (hi - lo) as f64
                })
                .collect();
            counts.sort_by(f64::total_cmp);
            base.insert(k, counts[counts.len() / 2]);
        }
    }

    Ok((meta, SystematicsMap { times, base }))
}
