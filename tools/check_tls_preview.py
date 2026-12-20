"""Run with python3 tools/check_tls_preview.py /path/to/MMVII. No external data required."""

import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


def write_scan(path, channel):
    props = {"xyz": "", "rgb": "property uchar red\nproperty uchar green\nproperty uchar blue\n",
             "constant": "property float intensity\n", "varying": "property float intensity\n"}
    with path.open("wb") as stream:
        stream.write(("ply\nformat binary_little_endian 1.0\nelement vertex 10201\n"
                      "property double x\nproperty double y\nproperty double z\n"
                      + props[channel] + "end_header\n").encode("ascii"))
        for col in range(-50, 51):
            theta = col * math.pi / 200
            radius = 5 + .2 * theta
            for row in range(-50, 51):
                phi = row * math.pi / 200
                horizontal = radius * math.cos(phi)
                stream.write(struct.pack("<ddd", horizontal * math.cos(theta),
                                         horizontal * math.sin(theta), radius * math.sin(phi)))
                if channel == "rgb":
                    stream.write(bytes((25, 120, 230)))
                elif channel in ("constant", "varying"):
                    stream.write(struct.pack("<f", .5 if channel == "constant" else .5 + row / 125))


def check(binary, channel):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        write_scan(root / "scan.ply", channel)
        subprocess.run([binary, "ImportTLS", "scan.ply", "St1", "Sc1", "Structured=true"],
                       cwd=root, check=True, timeout=60)
        preview = root / "St1-Sc1.tsl.gif"
        if not preview.read_bytes().startswith(b"GIF"):
            raise RuntimeError(f"Missing GIF preview for {channel}")
        subprocess.run([binary, "InitTLS", preview.name, "Check", "PoseId=true", "NbPatches=20"],
                       cwd=root, check=True, timeout=60)
        print(f"Passed {channel}", flush=True)


if __name__ == "__main__":
    for mode in ("xyz", "rgb", "constant", "varying"):
        check(Path(sys.argv[1]).resolve(), mode)
