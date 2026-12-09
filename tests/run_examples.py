"""VYPa26 - VYPlanguage Compiler
Authors: Adar Otieno (xotiena00), Mohammed Tarek (x246661)
Official example runner

Run official VYPlanguage examples through vypcomp and vypint."""

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "Project info" / "VYPlanguage Examples-20261115.zip"
JAR = ROOT / "vypint-1.0.jar"
VYPCOMP = ROOT / "vypcomp"


def run_one(archive: zipfile.ZipFile, source_name: str) -> bool:
    names = set(archive.namelist())
    stem = source_name[: -len(".vyplang")]
    expected = 0
    ret_name = f"{stem}.ret"
    if ret_name in names:
        expected = int(archive.read(ret_name).decode("utf-8").strip())

    with tempfile.TemporaryDirectory() as temporary:
        source_path = Path(temporary) / source_name
        source_path.write_bytes(archive.read(source_name))
        output_path = Path(temporary) / "out.vc"
        compiled = subprocess.run(
            [sys.executable, str(VYPCOMP), str(source_path), str(output_path)],
            capture_output=True,
            text=True,
        )
        if compiled.returncode != expected:
            print(
                f"FAIL {source_name}: exit {compiled.returncode}, expected {expected}",
                file=sys.stderr,
            )
            if compiled.stderr:
                print(compiled.stderr, file=sys.stderr)
            return False
        if compiled.stdout:
            print(
                f"FAIL {source_name}: vypcomp wrote to stdout",
                file=sys.stderr,
            )
            return False
        if expected != 0:
            print(f"PASS {source_name}: exit {expected}")
            return True

        stdin = ""
        in_name = f"{stem}.in"
        if in_name in names:
            stdin = archive.read(in_name).decode("utf-8")
        interpreted = subprocess.run(
            ["java", "-jar", str(JAR), str(output_path)],
            input=stdin,
            text=True,
            capture_output=True,
            timeout=20,
        )
        expected_out = archive.read(f"{stem}.out").decode("utf-8")
        if interpreted.returncode != 0 or interpreted.stdout != expected_out:
            print(
                f"FAIL {source_name}: interpreter exit {interpreted.returncode}",
                file=sys.stderr,
            )
            if interpreted.stderr:
                print(interpreted.stderr, file=sys.stderr)
            print(f"got: {interpreted.stdout!r}", file=sys.stderr)
            print(f"expected: {expected_out!r}", file=sys.stderr)
            return False
        print(f"PASS {source_name}")
        return True


def main(argv: list[str]) -> int:
    if not EXAMPLES.is_file():
        print(f"Missing examples archive: {EXAMPLES}", file=sys.stderr)
        return 1
    if not JAR.is_file():
        print(f"Missing interpreter: {JAR}", file=sys.stderr)
        return 1

    wanted = set(argv)
    failures = 0
    ran = 0
    with zipfile.ZipFile(EXAMPLES) as archive:
        sources = sorted(
            name for name in archive.namelist() if name.endswith(".vyplang")
        )
        for source_name in sources:
            stem = source_name[: -len(".vyplang")]
            if wanted and stem not in wanted and source_name not in wanted:
                continue
            ran += 1
            if not run_one(archive, source_name):
                failures += 1

    if ran == 0:
        print("No matching examples.", file=sys.stderr)
        return 1
    if failures:
        print(f"{failures} example(s) failed.", file=sys.stderr)
        return 1
    print(f"All {ran} official example(s) passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
