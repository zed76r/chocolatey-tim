"""Update the package from Tencent's official Windows release metadata.

The scheduled job must run on Windows for Authenticode verification. It never
executes the installer or publishes to Chocolatey.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
METADATA_URL = (
    "https://jsonschema.qpic.cn/99c2de7e3c0daa2e1eb6fa548bbf0c88/"
    "d80bde56620e0c005f06232ef2582bfc/versions"
)
VERSION = r"(?:0|[1-9]\d{0,5})"
DOWNLOAD_PATTERN = re.compile(
    rf"https://qqdl\.gtimg\.cn/qqfile/qq/TIM/TIM"
    rf"(?P<series>{VERSION}\.{VERSION}\.{VERSION})/"
    rf"TIM(?P<version>{VERSION}\.{VERSION}\.{VERSION}\.{VERSION})\.exe"
)
NUSPEC = "TIM.nuspec"
INSTALL = "tools/chocolateyInstall.ps1"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect from the verified Tencent endpoint")


def open_url(url):
    return urllib.request.build_opener(NoRedirect()).open(url, timeout=45)


def parse_download(url):
    if not isinstance(url, str):
        raise ValueError("The Windows download URL is missing")
    match = DOWNLOAD_PATTERN.fullmatch(url)
    if not match or match["version"].rsplit(".", 1)[0] != match["series"]:
        raise ValueError("Unexpected Tencent Windows installer URL or version")
    return match["version"]


def version_tuple(version):
    return tuple(int(part) for part in version.split("."))


def official_download():
    with open_url(METADATA_URL) as response:
        data = response.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise ValueError("Unexpected metadata size")
    url = json.loads(data)["download_link"]["windows"]
    return parse_download(url), url


def read_package(root):
    spec = (root / NUSPEC).read_bytes().decode("utf-8")
    script = (root / INSTALL).read_bytes().decode("utf-8")
    version = ET.fromstring(spec).find(
        "{*}metadata/{*}version"
    ).text
    urls = re.findall(r"(?m)^\$url = '([^'\r\n]+)'[ \t]*\r?$", script)
    hashes = re.findall(
        r"(?m)^\$checksum = '([A-Fa-f0-9]{64})';[ \t]*\r?$", script
    )
    if len(urls) != 1 or len(hashes) != 1:
        raise ValueError("Expected exactly one URL and SHA-256 in the package")
    if parse_download(urls[0]) != version:
        raise ValueError("Nuspec version and installer URL disagree")
    return spec, script, version, urls[0], hashes[0]


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Expected exactly one occurrence in package metadata")
    return text.replace(old, new, 1)


def apply_update(root, current, version, url, checksum):
    spec, script, old_version, old_url, old_hash = current
    updated_spec = replace_once(
        spec, f"<version>{old_version}</version>", f"<version>{version}</version>"
    )
    updated_script = replace_once(script, f"$url = '{old_url}'", f"$url = '{url}'")
    updated_script = replace_once(
        updated_script, f"$checksum = '{old_hash}'", f"$checksum = '{checksum}'"
    )
    # Byte-level reads/writes preserve existing line endings and unrelated content.
    (root / NUSPEC).write_bytes(updated_spec.encode("utf-8"))
    (root / INSTALL).write_bytes(updated_script.encode("utf-8"))


def verify_signature(path):
    if os.name != "nt":
        raise RuntimeError("Authenticode validation requires Windows")
    env = {**os.environ, "TIM_INSTALLER_TO_VERIFY": str(path)}
    command = r"""
$ErrorActionPreference = 'Stop'
$sig = Get-AuthenticodeSignature -LiteralPath $env:TIM_INSTALLER_TO_VERIFY
if ($sig.Status -ne 'Valid' -or $null -eq $sig.SignerCertificate) {
    throw "Authenticode validation failed: $($sig.Status)"
}
$signer = $sig.SignerCertificate.GetNameInfo(
    [System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false
)
if ($signer -cne 'Tencent Technology (Shenzhen) Company Limited') {
    throw "Unexpected Authenticode publisher: $signer"
}
Write-Host "Verified Tencent Authenticode signature"
"""
    subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
        env=env, check=True, timeout=120
    )


def download_and_verify(url):
    parse_download(url)
    digest = hashlib.sha256()
    size = 0
    with tempfile.TemporaryDirectory(prefix="tim-update-") as temp:
        path = Path(temp) / "TIM.exe"
        with open_url(url) as response, path.open("wb") as dest:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 512 * 1024 * 1024:
                    raise ValueError("Unexpected installer size")
                digest.update(chunk)
                dest.write(chunk)
        if not size:
            raise ValueError("Empty installer")
        verify_signature(path)
    return digest.hexdigest().upper()


def run(root=ROOT, verify_package=False, check_only=False):
    current = read_package(root)
    _, _, old_version, old_url, old_hash = current
    version, url = official_download()
    if verify_package:
        if version != old_version or url != old_url:
            raise ValueError("Package no longer matches Tencent's current release")
        if download_and_verify(url) != old_hash.upper():
            raise ValueError("Installer SHA-256 differs from the package")
        print(f"Verified official TIM {version}: signature and SHA-256")
        return False
    if version_tuple(version) < version_tuple(old_version):
        raise ValueError("Refusing a downgrade")
    if version == old_version:
        if url != old_url:
            raise ValueError("Same version with changed URL; review manually")
        print(f"TIM {version} is already current")
        return False
    print(f"New official release: {old_version} -> {version}")
    if check_only:
        return True
    checksum = download_and_verify(url)
    apply_update(root, current, version, url, checksum)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify-package", action="store_true")
    mode.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    run(verify_package=args.verify_package, check_only=args.check_only)
