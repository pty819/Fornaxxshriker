use serde::{Deserialize, Serialize};
use std::f64::consts::TAU;

const RATES: [u32; 4] = [44_100, 48_000, 88_200, 96_000];

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Peak,
    LowShelf,
    HighShelf,
    LowPass,
    HighPass,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Band {
    #[serde(rename = "type")]
    kind: Kind,
    hz: f64,
    q: f64,
    db: f64,
    enabled: bool,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Profile {
    version: u8,
    pub name: String,
    bypass: bool,
    preamp_db: f64,
    left: Vec<Band>,
    right: Vec<Band>,
}

#[derive(Serialize)]
pub struct Curve {
    hz: Vec<f64>,
    left: Vec<f64>,
    right: Vec<f64>,
}

impl Band {
    // Round the preview coefficients to the same float32 representation used on-device.
    fn coefficients(&self, sample_rate: u32) -> [f64; 5] {
        let angle = TAU * self.hz / f64::from(sample_rate);
        let (s, c) = angle.sin_cos();
        let alpha = s / (2.0 * self.q);
        let a = 10.0_f64.powf(self.db / 40.0);
        let (b0, b1, b2, a0, a1, a2) = match self.kind {
            Kind::Peak => (
                1.0 + alpha * a,
                -2.0 * c,
                1.0 - alpha * a,
                1.0 + alpha / a,
                -2.0 * c,
                1.0 - alpha / a,
            ),
            Kind::LowPass | Kind::HighPass => {
                let high = matches!(self.kind, Kind::HighPass);
                let b = (1.0 + if high { c } else { -c }) / 2.0;
                (
                    b,
                    if high { -2.0 * b } else { 2.0 * b },
                    b,
                    1.0 + alpha,
                    -2.0 * c,
                    1.0 - alpha,
                )
            }
            Kind::LowShelf | Kind::HighShelf => {
                let k = 2.0 * a.sqrt() * alpha;
                let (p, m) = (a + 1.0, a - 1.0);
                if matches!(self.kind, Kind::LowShelf) {
                    (
                        a * (p - m * c + k),
                        2.0 * a * (m - p * c),
                        a * (p - m * c - k),
                        p + m * c + k,
                        -2.0 * (m + p * c),
                        p + m * c - k,
                    )
                } else {
                    (
                        a * (p + m * c + k),
                        -2.0 * a * (m + p * c),
                        a * (p + m * c - k),
                        p - m * c + k,
                        2.0 * (m - p * c),
                        p - m * c - k,
                    )
                }
            }
        };
        [b0, b1, b2, a1, a2].map(|coefficient| f64::from((coefficient / a0) as f32))
    }
}

impl Profile {
    pub fn validate(&self) -> Result<(), String> {
        if self.version != 1
            || self.name.trim().is_empty()
            || self.name.len() > 96
            || self.name.chars().any(|c| c.is_control())
            || !(-36.0..=0.0).contains(&self.preamp_db)
        {
            return Err("Use a profile name and a preamp value from −36 to 0 dB.".into());
        }
        for (channel, bands) in [("L", &self.left), ("R", &self.right)] {
            if bands.len() > 15 {
                return Err(format!("{channel}: at most 15 bands are supported."));
            }
            for (index, band) in bands.iter().enumerate() {
                if !(10.0..=20_000.0).contains(&band.hz)
                    || !(0.1..=20.0).contains(&band.q)
                    || !(-24.0..=12.0).contains(&band.db)
                {
                    return Err(format!(
                        "{channel} band {}: use 10–20,000 Hz, Q 0.1–20, and −24 to +12 dB.",
                        index + 1
                    ));
                }
                for rate in RATES {
                    let [_, _, _, a1, a2] = band.coefficients(rate);
                    if a2.abs() >= 1.0 || 1.0 + a1 + a2 <= 0.0 || 1.0 - a1 + a2 <= 0.0 {
                        return Err(format!(
                            "{channel} band {}: unstable at {rate} Hz after quantization.",
                            index + 1
                        ));
                    }
                }
            }
        }
        Ok(())
    }

    pub fn response(&self, rate: u32) -> Result<Curve, String> {
        self.validate()?;
        if !RATES.contains(&rate) {
            return Err("Unsupported sample rate.".into());
        }
        let hz: Vec<_> = (0..300)
            .map(|i| 20.0 * 1000.0_f64.powf(f64::from(i) / 299.0))
            .collect();
        let response = |bands: &[Band]| {
            if self.bypass {
                return vec![0.0; hz.len()];
            }
            let coeffs: Vec<_> = bands
                .iter()
                .filter(|b| b.enabled)
                .map(|b| b.coefficients(rate))
                .collect();
            hz.iter()
                .map(|freq| {
                    let angle = TAU * freq / f64::from(rate);
                    let (s1, c1) = angle.sin_cos();
                    let (s2, c2) = (2.0 * angle).sin_cos();
                    let power = |b0: f64, b1: f64, b2: f64| {
                        (b0 + b1 * c1 + b2 * c2).powi(2) + (b1 * s1 + b2 * s2).powi(2)
                    };
                    self.preamp_db
                        + coeffs
                            .iter()
                            .map(|&[b0, b1, b2, a1, a2]| {
                                10.0 * (power(b0, b1, b2) / power(1.0, a1, a2)).max(1e-20).log10()
                            })
                            .sum::<f64>()
                })
                .collect()
        };
        Ok(Curve {
            left: response(&self.left),
            right: response(&self.right),
            hz,
        })
    }

    pub fn import(contents: &str) -> Result<Self, String> {
        if contents.len() > 128 * 1024 {
            return Err("Profile file is too large.".into());
        }
        let trimmed = contents.trim_start_matches('\u{feff}').trim_start();
        if trimmed.starts_with('{') {
            let profile: Self = serde_json::from_str(trimmed).map_err(|e| e.to_string())?;
            profile.validate()?;
            return Ok(profile);
        }
        let mut bands = Vec::new();
        let mut preamp_db = 0.0;
        for line in trimmed.lines().map(str::trim) {
            if let Some(value) = line.strip_prefix("Preamp:") {
                preamp_db = value
                    .split_whitespace()
                    .next()
                    .and_then(|x| x.parse().ok())
                    .ok_or("Invalid REW preamp.")?;
            }
            let Some((label, definition)) = line.split_once(':') else {
                continue;
            };
            if !label.starts_with("Filter") {
                continue;
            }
            let words: Vec<_> = definition.split_whitespace().collect();
            if words.first() == Some(&"OFF") {
                continue;
            }
            if words.first() != Some(&"ON") {
                return Err(format!("Invalid REW {label}."));
            }
            let kind = match words.get(1).copied() {
                Some("PK") => Kind::Peak,
                Some("LS" | "LSC") => Kind::LowShelf,
                Some("HS" | "HSC") => Kind::HighShelf,
                Some("LP" | "LPQ") => Kind::LowPass,
                Some("HP" | "HPQ") => Kind::HighPass,
                _ => return Err(format!("Unsupported REW filter at {label}.")),
            };
            let find = |token| {
                words
                    .windows(2)
                    .find(|pair| pair[0] == token)
                    .map(|pair| {
                        pair[1]
                            .parse::<f64>()
                            .map_err(|_| format!("{label}: invalid {token}"))
                    })
                    .transpose()
            };
            let hz = find("Fc")?.ok_or_else(|| format!("{label}: missing Fc"))?;
            let needs_gain = matches!(kind, Kind::Peak | Kind::LowShelf | Kind::HighShelf);
            let db = find("Gain")?
                .or((!needs_gain).then_some(0.0))
                .ok_or_else(|| format!("{label}: missing Gain"))?;
            let q = find("Q")?
                .or((!matches!(kind, Kind::Peak)).then_some(std::f64::consts::FRAC_1_SQRT_2))
                .ok_or_else(|| format!("{label}: missing Q"))?;
            bands.push(Band {
                kind,
                hz,
                q,
                db,
                enabled: true,
            });
        }
        if bands.is_empty() {
            return Err("No enabled supported REW filters found.".into());
        }
        let profile = Self {
            version: 1,
            name: "REW import".into(),
            bypass: false,
            preamp_db,
            left: bands.clone(),
            right: bands,
        };
        profile.validate()?;
        Ok(profile)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rew_peak_stays_at_target_frequency_across_rates() {
        let p = Profile::import(
            "Preamp: -2 dB\nFilter 1: ON PK Fc 1000 Hz Gain 6 dB Q 1.00\nFilter 2: OFF PK",
        )
        .unwrap();
        assert_eq!(p.right.len(), 1);
        for rate in RATES {
            let curve = p.response(rate).unwrap();
            let i = curve.hz.iter().position(|hz| *hz >= 1000.0).unwrap();
            assert!((curve.left[i] - 4.0).abs() < 0.03);
            assert_eq!(curve.left, curve.right);
        }
    }

    #[test]
    fn rejects_unsupported_or_out_of_range_filters() {
        assert!(Profile::import("Filter 1: ON NO Fc 50 Hz").is_err());
        assert!(Profile::import("Filter 1: ON PK Fc 50 Hz Gain 13 dB Q 1").is_err());
    }
}
