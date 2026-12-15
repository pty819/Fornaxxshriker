"""Run the host-side I2C simulation against two ACM8816 reference C profiles."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from profile_codegen import generate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    tests = Path(__file__).resolve().parent
    component = tests.parent

    with tempfile.TemporaryDirectory(prefix="acm8816-test-") as temporary:
        directory = Path(temporary)
        generate(args.left, args.right, directory)
        binary = directory / "test_acm8816"
        subprocess.run(
            [
                *shlex.split(os.environ.get("CC", "cc")),
                "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                "-I", str(component / "include"), "-I", str(directory),
                str(component / "acm8816.c"), str(tests / "test_acm8816.c"), "-o", str(binary),
            ],
            check=True,
        )
        subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()
