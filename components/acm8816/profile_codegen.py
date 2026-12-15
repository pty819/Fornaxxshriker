"""Parse vendor C tables as data. Never compile or redistribute the supplied source."""
import argparse
import re
from pathlib import Path


def load_profile(path):
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.S)
    address_match = re.search(r"(?m)^\s*#define\s+ACM86xx_IIC_ADDR\s+(0x[0-9a-fA-F]+)", source)
    if not address_match:
        raise ValueError(f"{path}: missing 8-bit I2C write address")
    write_address = int(address_match[1], 16)
    if write_address not in (0x80, 0x82, 0x84, 0x86):
        raise ValueError(f"{path}: unsupported I2C write address {write_address:#x}")

    def table(name):
        declaration = re.search(r"\b" + name + r"\s*\[\s*\]\s*=\s*\{(.*?)\}\s*;", source, re.S)
        if not declaration:
            raise ValueError(f"{path}: missing {name}")
        entry = r"\{\s*(0x[0-9a-fA-F]{1,2})\s*,\s*(0x[0-9a-fA-F]{1,2})\s*\}"
        pairs = [(int(reg, 16), int(value, 16)) for reg, value in re.findall(entry, declaration[1])]
        if not pairs or re.sub(entry, "", declaration[1]).strip(" \t\r\n,"):
            raise ValueError(f"{path}: unsupported entry in {name}")
        return pairs

    if table("m_reg_play_tab") != [(0, 0), (4, 3)]:
        raise ValueError(f"{path}: unexpected Play sequence")
    return write_address >> 1, table("m_reg_tab_initialization"), table("m_reg_tab")


def generate(left, right, directory):
    fixture = []
    profiles = []
    for channel in ("left", "right"):
        address, initialization, dsp = load_profile(left if channel == "left" else right)
        for kind, entries in (("init", initialization), ("dsp", dsp)):
            fixture.append(f"static const acm8816_reg_t {channel}_{kind}[] = {{")
            fixture.extend(f"    {{0x{reg:02x}, 0x{value:02x}}}," for reg, value in entries)
            fixture.append("};")
        profiles.append(
            f"    {{0x{address:02x}, {channel}_init, {len(initialization)}, "
            f"{channel}_dsp, {len(dsp)}}},"
        )
        print(f"{channel}: {address:#04x}, {len(initialization)} initialization and {len(dsp)} DSP writes", flush=True)
    fixture.extend(["static const acm8816_profile_t profiles[] = {", *profiles, "};"])
    (directory / "profiles.h").write_text("\n".join(fixture) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if (load_profile(args.left)[0], load_profile(args.right)[0]) != (0x40, 0x41):
        parser.error("R4.2/R4.3 require L=0x40 and R=0x41 (7-bit)")
    generate(args.left, args.right, args.output)
