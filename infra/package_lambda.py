import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "infra" / ".local"


def snapshot(output):
    manifest = json.loads((ROOT / "skill" / "manifest.json").read_text(encoding="utf-8"))
    arn = manifest["manifest"]["apis"]["smartHome"]["endpoint"]["uri"]
    region = arn.split(":")[3]
    detail = subprocess.check_output(
        [
            "aws", "lambda", "get-function", "--region", region,
            "--function-name", arn, "--query",
            "{url:Code.Location,hash:Configuration.CodeSha256}", "--output", "json",
            "--no-cli-pager",
        ],
        text=True,
    )
    function = json.loads(detail)
    if urlsplit(function["url"]).scheme != "https":
        raise SystemExit("Expected an HTTPS deployment package URL from Lambda")
    try:
        with urlopen(function["url"], timeout=30) as response:
            data = response.read()
    except OSError:
        raise SystemExit("Could not download the Lambda deployment package") from None
    digest = base64.b64encode(hashlib.sha256(data).digest()).decode("ascii")
    if digest != function["hash"]:
        raise SystemExit("Downloaded ZIP does not match the live Lambda hash")
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() is not None or "haaska.py" not in archive.namelist():
            raise SystemExit("Live Lambda ZIP failed integrity checks")
    if output.exists():
        if output.read_bytes() != data:
            raise SystemExit("Snapshot already exists with different bytes. Choose --output.")
        return digest
    with output.open("xb") as file:
        file.write(data)
    return digest


def build(output, config_path):
    if output.exists():
        raise SystemExit("Release ZIP already exists. Choose a new --output for this build.")
    if config_path.suffix.lower() == ".zip":
        with ZipFile(config_path) as archive:
            config = json.loads(archive.read("config.json"))
    else:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    url = urlsplit(config.get("url") or config.get("ha_url") or "")
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise SystemExit("Expected a Home Assistant HTTPS URL without credentials")
    if not config.get("bearer_token"):
        raise SystemExit("Private configuration needs a Home Assistant bearer token")
    config["debug"] = False
    config["ssl_verify"] = True
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_lambda.py")], check=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "smoke_test.py")], check=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        artifact = Path(temp) / "haaska.zip"
        with ZipFile(ROOT / "dist" / "haaska.zip") as source, ZipFile(artifact, "w", allowZip64=False) as target:
            for entry in source.infolist():
                target.writestr(entry, source.read(entry), compress_type=ZIP_DEFLATED)
            private_config = ZipInfo("config.json")
            private_config.create_system = 3
            private_config.external_attr = 0o100644 << 16
            target.writestr(private_config, json.dumps(config).encode("utf-8"), compress_type=ZIP_DEFLATED)
        with ZipFile(artifact) as archive:
            if archive.testzip() is not None:
                raise SystemExit("Release ZIP failed integrity checks")
        os.replace(artifact, output)


def main():
    parser = argparse.ArgumentParser(description="Prepare private ZIPs for Terraform.")
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("snapshot", help="Download and verify the current AWS package.")
    capture.add_argument("--output", type=Path, default=PRIVATE / "haaska-live.zip")
    release = commands.add_parser("build", help="Build and test a release using private HA settings.")
    release.add_argument("--config", type=Path, required=True, help="Private config.json or Lambda ZIP.")
    release.add_argument("--output", type=Path, default=PRIVATE / "haaska-release.zip")
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if args.command == "snapshot":
        print(f"Verified live code hash {snapshot(output)}")
    else:
        if output == args.config.resolve() or output == PRIVATE / "haaska-live.zip":
            parser.error("Choose an output path separate from the source config and baseline ZIP")
        build(output, args.config)
    print(output)


if __name__ == "__main__":
    main()
