use serde::{Deserialize, Serialize};
use std::f64::consts::TAU;

const RATES: [u32; 4] = [44_100, 48_000, 88_200, 96_000];

#[derive(Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[repr(u32)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    Peak,
    LowShelf,
    HighShelf,
    LowPass,
    HighPass,
    Notch,
    BandPass,
    AllPass,
    ButterworthLowPass,
    ButterworthHighPass,
    LinkwitzRileyLowPass,
    LinkwitzRileyHighPass,
    Raw,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Band {
    #[serde(rename = "type")]
    kind: Kind,
    #[serde(default)]
    hz: f64,
    #[serde(default)]
    q: f64,
    #[serde(default)]
    db: f64,
    enabled: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    order: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    design_rate: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    coefficients: Option<[f64; 5]>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Compressor {
    enabled: bool,
    threshold_db: f64,
    ratio: f64,
    attack_ms: f64,
    release_ms: f64,
    makeup_db: f64,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Polarity {
    left: bool,
    right: bool,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Profile {
    version: u8,
    pub name: String,
    bypass: bool,
    preamp_db: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    compressor: Option<Compressor>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    polarity: Option<Polarity>,
    left: Vec<Band>,
    right: Vec<Band>,
}

#[derive(Deserialize, Clone, Copy)]
pub struct SelectedBand {
    channel: usize,
    index: usize,
}

#[derive(Serialize)]
struct BandResponse {
    magnitude: Vec<f64>,
    phase: Vec<f64>,
}

#[derive(Serialize)]
pub struct Curve {
    hz: Vec<f64>,
    left: Vec<f64>,
    right: Vec<f64>,
    left_phase: Vec<f64>,
    right_phase: Vec<f64>,
    sections: [usize; 2],
    required_sample_rate: Option<u32>,
    rate_mismatch: bool,
    isolated: Option<BandResponse>,
}

extern "C" {
    fn dsp_design_iir(
        kind: u32,
        hz: f64,
        q: f64,
        db: f64,
        order: u32,
        rate: u32,
        raw: *const f64,
        output: *mut [f32; 5],
    ) -> std::ffi::c_int;
}

impl Band {
    fn sections(&self, rate: u32) -> Result<Vec<[f32; 5]>, &'static str> {
        let rate = if self.kind == Kind::Raw {
            self.design_rate.ok_or("select a design sample rate")?
        } else {
            rate
        };
        let raw = self
            .coefficients
            .as_ref()
            .map_or(std::ptr::null(), |c| c.as_ptr());
        let mut output = [[0.0; 5]; 4];
        // The C API reads five raw values if supplied, and can write at most
        // four sections. Both buffers live for the duration of this call.
        let count = unsafe {
            dsp_design_iir(
                self.kind as u32,
                self.hz,
                self.q,
                self.db,
                self.order.unwrap_or(0),
                rate,
                raw,
                output.as_mut_ptr(),
            )
        };
        if !(1..=4).contains(&count) {
            return Err("invalid parameters or unstable float32 coefficients");
        }
        Ok(output[..count as usize].to_vec())
    }
}

type Cascade = Vec<[f32; 5]>;

impl Profile {
    fn compile(&self, rate: u32) -> Result<([Cascade; 2], Option<u32>), String> {
        let mut required_rate = None;
        let mut chains = [Vec::new(), Vec::new()];
        for (ch, bands) in [&self.left, &self.right].into_iter().enumerate() {
            let channel = if ch == 0 { "L" } else { "R" };
            if bands.len() > 15 {
                return Err(format!("{channel}: at most 15 filter rows are supported."));
            }
            for (index, band) in bands.iter().enumerate() {
                let sections = band
                    .sections(rate)
                    .map_err(|error| format!("{channel} #{}: {error}.", index + 1))?;
                if !band.enabled {
                    continue;
                }
                if band.kind == Kind::Raw {
                    if required_rate.is_some() && required_rate != band.design_rate {
                        return Err(
                            "Enabled custom biquads must use the same design sample rate.".into(),
                        );
                    }
                    required_rate = band.design_rate;
                }
                chains[ch].extend(sections);
                if chains[ch].len() > 15 {
                    return Err(format!(
                        "{channel}: {} sections exceeds the limit of 15.",
                        chains[ch].len()
                    ));
                }
            }
        }
        Ok((chains, required_rate))
    }

    pub fn validate(&self) -> Result<(), String> {
        if self.version != 1
            || self.name.trim().is_empty()
            || self.name.len() > 96
            || self.name.chars().any(|c| c.is_control())
            || !(-36.0..=0.0).contains(&self.preamp_db)
        {
            return Err("Use a profile name and a preamp value from −36 to 0 dB.".into());
        }
        if let Some(comp) = &self.compressor {
            if comp.enabled
                && (!(-60.0..=0.0).contains(&comp.threshold_db)
                    || !(1.0..=20.0).contains(&comp.ratio)
                    || !(0.1..=100.0).contains(&comp.attack_ms)
                    || !(10.0..=1000.0).contains(&comp.release_ms)
                    || !(0.0..=24.0).contains(&comp.makeup_db))
            {
                return Err("Invalid compressor parameters.".into());
            }
        }
        for rate in RATES {
            self.compile(rate)?;
        }
        Ok(())
    }

    pub fn response(&self, rate: u32, selected: Option<SelectedBand>) -> Result<Curve, String> {
        self.validate()?;
        if !RATES.contains(&rate) {
            return Err("Unsupported sample rate.".into());
        }
        let (chains, required_sample_rate) = self.compile(rate)?;
        let sections = chains.each_ref().map(Vec::len);
        let rate_mismatch =
            !self.bypass && required_sample_rate.is_some_and(|design| design != rate);
        let mut hz: Vec<_> = (0..400)
            .map(|i| 10.0 * 2000.0_f64.powf(f64::from(i) / 399.0))
            .collect();
        // Include the actual control frequencies so narrow filters are plotted at their exact centers.
        hz.extend(
            self.left
                .iter()
                .chain(&self.right)
                .filter(|band| band.kind != Kind::Raw)
                .map(|band| band.hz),
        );
        hz.sort_by(f64::total_cmp);
        hz.dedup();
        let isolated = selected
            .and_then(|selection| {
                [&self.left, &self.right]
                    .get(selection.channel)
                    .and_then(|bands| bands.get(selection.index))
            })
            .filter(|band| band.kind != Kind::Raw || band.design_rate == Some(rate))
            .map(|band| {
                let chain = band.sections(rate).map_err(str::to_owned)?;
                let (magnitude, phase) = hz
                    .iter()
                    .map(|hz| response_at(&chain, rate, *hz, 0.0))
                    .unzip();
                Ok::<_, String>(BandResponse { magnitude, phase })
            })
            .transpose()?;
        let response = |chain: &Cascade| -> (Vec<f64>, Vec<f64>) {
            if rate_mismatch {
                return (Vec::new(), Vec::new());
            }
            if self.bypass {
                return (vec![0.0; hz.len()], vec![0.0; hz.len()]);
            }
            hz.iter()
                .map(|hz| response_at(chain, rate, *hz, self.preamp_db))
                .unzip()
        };
        let (left, mut left_phase) = response(&chains[0]);
        let (right, mut right_phase) = response(&chains[1]);
        if !self.bypass {
            if let Some(polarity) = &self.polarity {
                for (inverted, phases) in [
                    (polarity.left, &mut left_phase),
                    (polarity.right, &mut right_phase),
                ] {
                    if inverted {
                        for phase in phases {
                            *phase = phase.rem_euclid(360.0) - 180.0;
                        }
                    }
                }
            }
        }
        Ok(Curve {
            hz,
            left,
            right,
            left_phase,
            right_phase,
            sections,
            required_sample_rate,
            rate_mismatch,
            isolated,
        })
    }

    pub fn analysis(
        &self,
        rate: u32,
        channel: usize,
        selected: Option<SelectedBand>,
    ) -> Result<crate::iir_analysis::Analysis, String> {
        self.validate()?;
        if !RATES.contains(&rate) || channel > 1 {
            return Err("Unsupported analysis sample rate or channel.".into());
        }
        let bands = [&self.left, &self.right];
        if let Some(selection) = selected {
            let band = bands
                .get(selection.channel)
                .and_then(|b| b.get(selection.index))
                .ok_or("Selected filter is missing.")?;
            if band.kind == Kind::Raw && band.design_rate != Some(rate) {
                return Err("Use the custom filter's design sample rate to analyze it.".into());
            }
            return Ok(crate::iir_analysis::analyze(&band.sections(rate)?, rate));
        }
        if bands[channel]
            .iter()
            .any(|band| band.enabled && band.kind == Kind::Raw && band.design_rate != Some(rate))
        {
            return Err(
                "Use the custom filters' design sample rate to analyze this channel.".into(),
            );
        }
        let (chains, _) = self.compile(rate)?;
        Ok(crate::iir_analysis::analyze(&chains[channel], rate))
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
                Some("NO") => Kind::Notch,
                Some("BP") => Kind::BandPass,
                Some("AP") => Kind::AllPass,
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
                order: None,
                design_rate: None,
                coefficients: None,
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
            compressor: None,
            polarity: None,
            left: bands.clone(),
            right: bands,
        };
        profile.validate()?;
        Ok(profile)
    }
}

fn response_at(chain: &Cascade, rate: u32, hz: f64, preamp: f64) -> (f64, f64) {
    let angle = TAU * hz / f64::from(rate);
    let (s1, c1) = angle.sin_cos();
    let (s2, c2) = (2.0 * angle).sin_cos();
    let polynomial = |b0: f64, b1: f64, b2: f64| {
        let real = b0 + b1 * c1 + b2 * c2;
        let imag = -b1 * s1 - b2 * s2;
        (real.hypot(imag), imag.atan2(real))
    };
    let (mut magnitude, mut phase) = (preamp, 0.0);
    for coef in chain {
        let [b0, b1, b2, a1, a2] = coef.map(f64::from);
        let (num, num_phase) = polynomial(b0, b1, b2);
        let (den, den_phase) = polynomial(1.0, a1, a2);
        magnitude += 20.0 * (num / den).max(1e-12).log10();
        phase += num_phase - den_phase;
    }
    (
        magnitude,
        (phase.to_degrees() + 180.0).rem_euclid(360.0) - 180.0,
    )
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
            let curve = p.response(rate, None).unwrap();
            let i = curve.hz.iter().position(|hz| *hz >= 1000.0).unwrap();
            assert!((curve.left[i] - 4.0).abs() < 0.03);
            assert_eq!(curve.left, curve.right);
        }
    }

    #[test]
    fn rejects_unsupported_or_out_of_range_filters() {
        assert!(Profile::import("Filter 1: ON XYZ Fc 50 Hz").is_err());
        assert!(Profile::import("Filter 1: ON PK Fc 50 Hz Gain 13 dB Q 1").is_err());
    }
    #[test]
    fn crossover_templates_match_cutoff_and_expected_section_count() {
        for rate in RATES {
            for (kind, orders, cutoff_db) in [
                (
                    Kind::ButterworthLowPass,
                    &[1, 2, 3, 4, 5, 6, 7, 8][..],
                    -3.0103,
                ),
                (
                    Kind::ButterworthHighPass,
                    &[1, 2, 3, 4, 5, 6, 7, 8][..],
                    -3.0103,
                ),
                (Kind::LinkwitzRileyLowPass, &[2, 4, 8][..], -6.0206),
                (Kind::LinkwitzRileyHighPass, &[2, 4, 8][..], -6.0206),
            ] {
                for &order in orders {
                    let band = Band {
                        kind,
                        order: Some(order),
                        hz: 1000.0,
                        q: 0.0,
                        db: 0.0,
                        enabled: true,
                        design_rate: None,
                        coefficients: None,
                    };
                    let cascade = band.sections(rate).unwrap();
                    let expected = if matches!(
                        kind,
                        Kind::LinkwitzRileyLowPass | Kind::LinkwitzRileyHighPass
                    ) {
                        2 * order.div_ceil(4)
                    } else {
                        order.div_ceil(2)
                    };
                    assert_eq!(cascade.len(), expected as usize);
                    assert!((response_at(&cascade, rate, 1000.0, 0.0).0 - cutoff_db).abs() < 0.002);
                    let low_pass =
                        matches!(kind, Kind::ButterworthLowPass | Kind::LinkwitzRileyLowPass);
                    let pass_frequency = if low_pass { 10.0 } else { 20_000.0 };
                    let stop_frequency = if low_pass { 16_000.0 } else { 10.0 };
                    assert!(response_at(&cascade, rate, pass_frequency, 0.0).0.abs() < 0.05);
                    assert!(response_at(&cascade, rate, stop_frequency, 0.0).0 < -20.0);
                }
            }
        }
    }

    #[test]
    fn all_pass_notch_and_band_pass_have_distinct_responses() {
        for rate in RATES {
            let filter = |kind| {
                Band {
                    kind,
                    hz: 1000.0,
                    q: 1.0,
                    db: 0.0,
                    enabled: true,
                    order: None,
                    design_rate: None,
                    coefficients: None,
                }
                .sections(rate)
                .unwrap()
            };
            let (magnitude, phase) = response_at(&filter(Kind::AllPass), rate, 800.0, 0.0);
            assert!(magnitude.abs() < 0.001 && phase.abs() > 45.0);
            assert!(response_at(&filter(Kind::Notch), rate, 1000.0, 0.0).0 < -75.0);
            assert!(
                response_at(&filter(Kind::BandPass), rate, 1000.0, 0.0)
                    .0
                    .abs()
                    < 0.002
            );
            assert!(response_at(&filter(Kind::BandPass), rate, 10.0, 0.0).0 < -30.0);
        }
    }

    #[test]
    fn raw_rate_guard_and_section_budget() {
        let raw = Band {
            kind: Kind::Raw,
            hz: 0.0,
            q: 0.0,
            db: 0.0,
            enabled: true,
            order: None,
            design_rate: Some(48000),
            coefficients: Some([1.0, 0.0, 0.0, 0.0, 0.0]),
        };
        let mut p = Profile {
            version: 1,
            name: "Custom".into(),
            bypass: false,
            preamp_db: 0.0,
            compressor: None,
            polarity: None,
            left: vec![raw.clone()],
            right: vec![],
        };
        assert!(p.response(44100, None).unwrap().rate_mismatch);
        assert!(!p.response(48000, None).unwrap().rate_mismatch);
        let mut other = raw.clone();
        other.design_rate = Some(96000);
        p.right.push(other);
        assert!(p.validate().is_err());
        p.right.clear();
        p.left[0].coefficients = Some([1.0, 0.0, 0.0, -1.99999998, 0.99999999]);
        assert!(p.validate().is_err());
        let lr = Band {
            kind: Kind::LinkwitzRileyLowPass,
            hz: 1000.0,
            order: Some(8),
            coefficients: None,
            design_rate: None,
            ..raw
        };
        p.left = vec![lr; 4];
        assert!(p.validate().is_err());
        p.left[3].enabled = false;
        assert_eq!(p.response(48000, None).unwrap().sections, [12, 0]);
    }
    #[test]
    fn selected_filter_is_independent_of_other_filters_and_preamp() {
        let p = Profile::import(
            "Preamp: -2 dB\nFilter 1: ON PK Fc 1000 Hz Gain 6 dB Q 1\nFilter 2: ON PK Fc 1000 Hz Gain -3 dB Q 2",
        ).unwrap();
        let selection = SelectedBand {
            channel: 0,
            index: 0,
        };
        let curve = p.response(48000, Some(selection)).unwrap();
        let at_center = curve.hz.iter().position(|&hz| hz == 1000.0).unwrap();
        let isolated = curve.isolated.unwrap();
        assert!((isolated.magnitude[at_center] - 6.0).abs() < 0.001);
        assert!((curve.left[at_center] - 1.0).abs() < 0.001);

        let mut bypass = p;
        bypass.bypass = true;
        let curve = bypass.response(48000, Some(selection)).unwrap();
        assert!((curve.isolated.unwrap().magnitude[at_center] - 6.0).abs() < 0.001);
        assert_eq!(curve.left[at_center], 0.0);
    }
}
