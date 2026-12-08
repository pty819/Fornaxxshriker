use serde::Serialize;
use std::f64::consts::TAU;

#[derive(Clone, Copy, Serialize)]
struct Root {
    re: f64,
    im: f64,
}

#[derive(Serialize)]
pub struct Analysis {
    sample_rate: u32,
    poles: Vec<Root>,
    zeros: Vec<Root>,
    max_pole_radius: f64,
    hz: Vec<f64>,
    delay_ms: Vec<Option<f64>>,
    impulse: Vec<f64>,
}

fn roots(polynomial: &[f64]) -> Vec<Root> {
    let Some(first) = polynomial.iter().position(|&value| value != 0.0) else {
        return Vec::new();
    };
    match polynomial[first..] {
        [a, b, c] => {
            let discriminant = b * b - 4.0 * a * c;
            if discriminant < 0.0 {
                let re = -b / (2.0 * a);
                let im = (-discriminant).sqrt() / (2.0 * a);
                return vec![Root { re, im }, Root { re, im: -im }];
            }
            // Avoid cancellation when the two real roots differ greatly in size.
            let q = -0.5 * (b + discriminant.sqrt().copysign(b));
            let (r1, r2) = if q == 0.0 { (0.0, 0.0) } else { (q / a, c / q) };
            vec![Root { re: r1, im: 0.0 }, Root { re: r2, im: 0.0 }]
        }
        [a, b] => vec![Root {
            re: -b / a,
            im: 0.0,
        }],
        _ => Vec::new(),
    }
}

fn phase_slope(coef: [f64; 3], angle: f64) -> Option<f64> {
    let [a, b, c] = coef;
    let (s1, c1) = angle.sin_cos();
    let (s2, c2) = (angle * 2.0).sin_cos();
    let real = a + b * c1 + c * c2;
    let imag = -b * s1 - c * s2;
    let dr = -b * s1 - 2.0 * c * s2;
    let di = -b * c1 - 2.0 * c * c2;
    let power = real * real + imag * imag;
    // At a response zero, group delay has no meaningful value.
    (power > 1e-14).then(|| (real * di - imag * dr) / power)
}

fn impulse_response(chain: &[[f32; 5]], samples: usize) -> Vec<f64> {
    let mut state = vec![[0.0; 2]; chain.len()];
    (0..samples)
        .map(|i| {
            let mut sample = if i == 0 { 1.0 } else { 0.0 };
            for (coef, [w1, w2]) in chain.iter().zip(&mut state) {
                let [b0, b1, b2, a1, a2] = coef.map(f64::from);
                let w0 = sample - a1 * *w1 - a2 * *w2;
                sample = b0 * w0 + b1 * *w1 + b2 * *w2;
                *w2 = *w1;
                *w1 = w0;
            }
            sample
        })
        .collect()
}

pub fn analyze(chain: &[[f32; 5]], sample_rate: u32) -> Analysis {
    let mut poles = Vec::new();
    let mut zeros = Vec::new();
    for coef in chain {
        let [b0, b1, b2, a1, a2] = coef.map(f64::from);
        let num = [b0, b1, b2];
        let den = [1.0, a1, a2];
        // First-order sections are stored in a biquad array. Drop shared
        // origin factors so the plot does not invent an extra pole and zero.
        let mut degree = 2;
        while degree > 0 && num[degree] == 0.0 && den[degree] == 0.0 {
            degree -= 1;
        }
        poles.extend(roots(&den[..=degree]));
        zeros.extend(roots(&num[..=degree]));
    }
    let max_pole_radius = poles
        .iter()
        .map(|root| root.re.hypot(root.im))
        .fold(0.0, f64::max);
    let hz: Vec<_> = (0..400)
        .map(|i| 10.0 * 2000.0_f64.powf(f64::from(i) / 399.0))
        .collect();
    let delay_ms = hz
        .iter()
        .map(|f| {
            let angle = TAU * f / f64::from(sample_rate);
            let mut slope = 0.0;
            for coef in chain {
                let [b0, b1, b2, a1, a2] = coef.map(f64::from);
                slope += phase_slope([b0, b1, b2], angle)? - phase_slope([1.0, a1, a2], angle)?;
            }
            Some(-1000.0 * slope / f64::from(sample_rate))
        })
        .collect();
    let impulse = impulse_response(chain, (sample_rate / 20) as usize);
    Analysis {
        sample_rate,
        poles,
        zeros,
        max_pole_radius,
        hz,
        delay_ms,
        impulse,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_sample_delay_has_one_pole_and_known_group_delay() {
        let result = analyze(&[[0.0, 1.0, 0.0, 0.0, 0.0]], 48_000);
        assert!(result.zeros.is_empty());
        assert_eq!(result.poles.len(), 1);
        assert_eq!(result.poles[0].re, 0.0);
        assert!(result
            .delay_ms
            .iter()
            .all(|d| (d.unwrap() - 1000.0 / 48_000.0).abs() < 1e-10));
        assert_eq!(&result.impulse[..3], &[0.0, 1.0, 0.0]);
    }

    #[test]
    fn conjugate_poles_use_runtime_coefficients() {
        let result = analyze(&[[1.0, 0.0, 0.0, -0.6, 0.25]], 48_000);
        assert_eq!(result.poles.len(), 2);
        assert!((result.poles[0].re - 0.3).abs() < 1e-7);
        assert!((result.poles[0].im.abs() - 0.4).abs() < 1e-7);
        assert!((result.max_pole_radius - 0.5).abs() < 1e-7);
        assert!((result.impulse[1] - 0.6).abs() < 1e-7);
    }
}
