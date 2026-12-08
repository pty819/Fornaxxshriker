use crate::profile::Profile;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use serialport::{SerialPort, SerialPortType};
use std::{
    io::{BufRead, BufReader, ErrorKind, Read, Write},
    sync::atomic::{AtomicU32, Ordering},
    time::{Duration, Instant},
};

const VID: u16 = 0x303a;
const PID: u16 = 0x8000;
const MAX_LINE: u64 = 8192;
static NEXT_ID: AtomicU32 = AtomicU32::new(1);

#[derive(Serialize)]
pub struct Port {
    path: String,
    name: String,
}

#[derive(Serialize, Deserialize)]
pub struct Status {
    pub profile: Profile,
    revision: u32,
    active_revision: u32,
    saved_revision: u32,
    sample_rate: u32,
    #[serde(default)]
    required_sample_rate: u32,
    #[serde(default)]
    iir_design: u32,
    #[serde(default)]
    dynamics: bool,
    #[serde(default)]
    gain_reduction_db: f64,
    storage_available: bool,
}

pub fn ports() -> Result<Vec<Port>, String> {
    let mut result: Vec<_> = serialport::available_ports()
        .map_err(|e| e.to_string())?
        .into_iter()
        .filter_map(|port| {
            let SerialPortType::UsbPort(info) = port.port_type else {
                return None;
            };
            (info.vid == VID
                && info.pid == PID
                && (!cfg!(target_os = "macos") || port.port_name.starts_with("/dev/cu.")))
            .then(|| Port {
                path: port.port_name,
                name: info.product.unwrap_or("Fornaxxshriker".into()),
            })
        })
        .collect();
    result.sort_by(|a, b| a.path.cmp(&b.path));
    Ok(result)
}

pub struct Device(BufReader<Box<dyn SerialPort>>);

impl Device {
    pub fn open(path: &str) -> Result<(Self, Status), String> {
        if !ports()?.iter().any(|port| port.path == path) {
            return Err("Fornaxxshriker USB control port is unavailable.".into());
        }
        let mut port = serialport::new(path, 115_200)
            .timeout(Duration::from_millis(120))
            .open()
            .map_err(|e| e.to_string())?;
        port.clear(serialport::ClearBuffer::Input)
            .map_err(|e| e.to_string())?;
        port.write_data_terminal_ready(true)
            .map_err(|e| e.to_string())?;
        let mut device = Self(BufReader::new(port));
        let status = device.request(serde_json::json!({"op":"status"}))?;
        Ok((device, status))
    }

    pub fn request(&mut self, mut packet: Value) -> Result<Status, String> {
        let id = NEXT_ID.fetch_add(1, Ordering::Relaxed);
        packet["id"] = id.into();
        let mut encoded = serde_json::to_vec(&packet).map_err(|e| e.to_string())?;
        if encoded.len() as u64 >= MAX_LINE {
            return Err("DSP profile exceeds the USB control protocol limit.".into());
        }
        encoded.push(b'\n');
        let port = self.0.get_mut();
        port.write_all(&encoded)
            .and_then(|_| port.flush())
            .map_err(|e| e.to_string())?;

        let end = Instant::now() + Duration::from_secs(3);
        let mut line = Vec::new();
        while Instant::now() < end {
            match self
                .0
                .by_ref()
                .take(MAX_LINE - line.len() as u64)
                .read_until(b'\n', &mut line)
            {
                Ok(0) => continue,
                Ok(_) if line.last() == Some(&b'\n') => {
                    let decoded = serde_json::from_slice::<Value>(&line);
                    line.clear();
                    let Ok(reply) = decoded else { continue };
                    if reply["id"] != id {
                        continue;
                    }
                    if reply["protocol"] != 1 || reply["device"] != "Fornaxxshriker" {
                        return Err("Unexpected device or protocol version.".into());
                    }
                    if reply["ok"] != true {
                        return Err(reply["error"]
                            .as_str()
                            .unwrap_or("Device rejected request.")
                            .into());
                    }
                    return serde_json::from_value(reply).map_err(|e| e.to_string());
                }
                Ok(_) => {}
                Err(error)
                    if matches!(error.kind(), ErrorKind::TimedOut | ErrorKind::WouldBlock) => {}
                Err(error) => return Err(error.to_string()),
            }
            if line.len() as u64 >= MAX_LINE {
                return Err("USB control response was too long.".into());
            }
        }
        Err("Fornaxxshriker did not respond over USB.".into())
    }
}
