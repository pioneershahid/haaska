import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "lambda"
DIST = ROOT / "dist"


def main():
    DIST.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DIST) as temporary:
        work = Path(temporary)
        package = work / "package"
        subprocess.run(
            [
                sys.executable, "-m", "pip", "--disable-pip-version-check",
                "install", "--target", str(package), "--platform", "any",
                "--only-binary=:all:", "--no-compile", "--require-hashes",
                "-r", str(SOURCE / "requirements.txt"),
            ],
            check=True,
        )
        shutil.copyfile(SOURCE / "haaska.py", package / "haaska.py")
        shutil.copyfile(ROOT / "LICENSE", package / "LICENSE")
        artifact = work / "haaska.zip"
        with ZipFile(artifact, "w") as archive:
            for path in sorted(package.rglob("*")):
                relative = path.relative_to(package)
                if path.is_file() and relative.parts[0] != "bin":
                    entry = ZipInfo(relative.as_posix())
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
        output = DIST / artifact.name
        os.replace(artifact, output)
        print(output)


if __name__ == "__main__":
    main()
