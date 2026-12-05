use std::fs::File;
use std::io::Read;
use std::path::Path;

use anyhow::{Context, Result, bail};
use zip::ZipArchive;

/// Binned TESS light curve loaded from a `hunt.py` `.npz` archive.
pub struct BinnedLightCurve {
    pub t: Vec<f64>,
    pub f: Vec<f64>,
    pub trend: Vec<f64>,
    pub bkg: Vec<f64>,
    pub c1: Vec<f64>,
    pub c2: Vec<f64>,
}

/// Loads a `hunt.py` binned `.npz` file directly without Python overhead.
pub fn load_npz(path: &Path) -> Result<BinnedLightCurve> {
    let file = File::open(path).with_context(|| format!("opening {}", path.display()))?;
    let mut archive = ZipArchive::new(file)?;

    let t = read_npy_as_f64(&mut archive, "t.npy")?;
    let f = read_npy_as_f64(&mut archive, "f.npy")?;
    let trend = read_npy_as_f64(&mut archive, "trend.npy")?;
    let bkg = read_npy_as_f64(&mut archive, "bkg.npy")?;
    let c1 = read_npy_as_f64(&mut archive, "c1.npy")?;
    let c2 = read_npy_as_f64(&mut archive, "c2.npy")?;

    let n = t.len();
    if f.len() != n || trend.len() != n || bkg.len() != n || c1.len() != n || c2.len() != n {
        bail!("mismatched array lengths in {}", path.display());
    }
    Ok(BinnedLightCurve {
        t,
        f,
        trend,
        bkg,
        c1,
        c2,
    })
}

fn read_npy_as_f64(archive: &mut ZipArchive<File>, entry: &str) -> Result<Vec<f64>> {
    let mut buf = Vec::new();
    archive
        .by_name(entry)
        .with_context(|| format!("missing {entry}"))?
        .read_to_end(&mut buf)?;
    parse_npy_1d_f64(&buf).with_context(|| format!("parsing {entry}"))
}

/// Parses a NumPy `.npy` v1/v2/v3 1D little-endian float32 or float64 buffer.
pub fn parse_npy_1d_f64(buf: &[u8]) -> Result<Vec<f64>> {
    if buf.len() < 10 || &buf[0..6] != b"\x93NUMPY" {
        bail!("invalid npy magic");
    }
    let major = buf[6];
    let (header_len, data_start) = match major {
        1 => {
            let hl = u16::from_le_bytes([buf[8], buf[9]]) as usize;
            (hl, 10 + hl)
        }
        2 | 3 => {
            if buf.len() < 12 {
                bail!("truncated npy v2 header");
            }
            let hl = u32::from_le_bytes([buf[8], buf[9], buf[10], buf[11]]) as usize;
            (hl, 12 + hl)
        }
        _ => bail!("unsupported npy version {major}"),
    };
    if data_start > buf.len() {
        bail!("npy header exceeds buffer");
    }
    let header_slice = &buf[(data_start - header_len)..data_start];
    let header = std::str::from_utf8(header_slice).context("non-utf8 npy header")?;
    let payload = &buf[data_start..];

    if header.contains("'<f8'") || header.contains("\"<f8\"") {
        if !payload.len().is_multiple_of(8) {
            bail!("f64 payload length {} not multiple of 8", payload.len());
        }
        let mut out = Vec::with_capacity(payload.len() / 8);
        for &chunk in payload.as_chunks::<8>().0 {
            out.push(f64::from_le_bytes(chunk));
        }
        Ok(out)
    } else if header.contains("'<f4'") || header.contains("\"<f4\"") {
        if !payload.len().is_multiple_of(4) {
            bail!("f32 payload length {} not multiple of 4", payload.len());
        }
        let mut out = Vec::with_capacity(payload.len() / 4);
        for &chunk in payload.as_chunks::<4>().0 {
            out.push(f64::from(f32::from_le_bytes(chunk)));
        }
        Ok(out)
    } else {
        bail!("unsupported npy dtype in header: {header}");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_f32_and_f64_npy() {
        let mut buf = Vec::new();
        buf.extend_from_slice(b"\x93NUMPY\x01\x00");
        let hdr = b"{'descr': '<f4', 'fortran_order': False, 'shape': (2,), }  \n";
        let len = hdr.len() as u16;
        buf.extend_from_slice(&len.to_le_bytes());
        buf.extend_from_slice(hdr);
        buf.extend_from_slice(&1.5_f32.to_le_bytes());
        buf.extend_from_slice(&(-2.25_f32).to_le_bytes());
        let vals = parse_npy_1d_f64(&buf).unwrap();
        assert_eq!(vals.len(), 2);
        assert!((vals[0] - 1.5).abs() < 1e-6);
        assert!((vals[1] + 2.25).abs() < 1e-6);
    }
}
