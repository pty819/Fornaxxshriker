#!/bin/sh
set -eu

cd "$(dirname "$0")/.."
root=$(pwd)
idf_path=${IDF_PATH:-"$root/.esp-idf"}
cc=${CC:-cc}
dsp_source="$root/managed_components/espressif__esp-dsp/modules/iir/biquad/dsps_biquad_f32_ansi.c"
json_dir="$idf_path/components/json/cJSON"

if [ ! -f "$dsp_source" ] || [ ! -f "$json_dir/cJSON.c" ]; then
    printf '%s\n' 'Build the firmware first and set IDF_PATH if ESP-IDF is outside the repository.' >&2
    exit 1
fi

python3 - "$cc" "$dsp_source" "$json_dir" <<'PY'
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

compiler = shlex.split(sys.argv[1])
dsp, json_dir = sys.argv[2:]
common = compiler + ["-std=c11", "-Itests/host/include", "-Icomponents/audio_dsp/include"]
flags = ["-Wall", "-Wextra", "-Werror"]
with tempfile.TemporaryDirectory(prefix="fornaxxshriker-tests-") as temporary:
    here = Path(temporary)
    volume = str(here / "volume")
    subprocess.run(common + flags + ["-Imain", "tests/host/volume.c", "-lm", "-o", volume], check=True)
    subprocess.run([volume], check=True)
    biquad, protocol, cjson = [str(here / name) for name in ("dsp", "protocol", "cJSON.o")]
    subprocess.run(common + flags + [
        "components/audio_dsp/audio_dsp.c", "components/audio_dsp/iir_design.c", dsp, "tests/host/dsp.c", "-lm", "-o", biquad,
    ], check=True)
    subprocess.run([biquad], check=True)
    subprocess.run(common + ["-Wno-deprecated-declarations", "-c", f"{json_dir}/cJSON.c", "-o", cjson], check=True)
    subprocess.run(common + flags + [
        "-Wno-unused-parameter", "-Icomponents/usb_device_uac/include", f"-I{json_dir}", "-Imain",
        "tests/host/protocol.c", cjson, "-lm", "-o", protocol,
    ], check=True)
    subprocess.run([protocol], check=True)
PY
