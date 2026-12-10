#!/usr/bin/env python3
"""Check a release's package-manager bundle against the release's own assets.

The bundle is generated beside the protected artefacts, so this answers one question: does every
manifest point at a file this release carries, at the digest that file has? A mismatch means the
bundle and the assets were not produced together, and nothing may be pushed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import yaml


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def asset_for(dist: Path, url: str) -> Path:
    name = url.rsplit("/", 1)[-1]
    path = dist / name
    if not path.is_file():
        raise SystemExit(f"verify: {url} names no file in {dist} ({name})")
    return path


def expect(actual, wanted, what: str) -> None:
    if actual != wanted:
        raise SystemExit(f"verify: {what}: {actual!r} != {wanted!r}")


def check_winget(dist: Path, pm: Path, version: str) -> None:
    docs = [yaml.safe_load(path.read_text()) for path in sorted((pm / "winget").glob("*.yaml"))]
    version_docs = [doc for doc in docs if doc.get("ManifestType") == "version"]
    installer_docs = [doc for doc in docs if doc.get("ManifestType") == "installer"]
    if not version_docs or not installer_docs:
        raise SystemExit("verify: the winget manifests are incomplete (version and installer are required)")
    for doc in version_docs:
        expect(doc.get("PackageVersion"), version, "winget PackageVersion")
    for doc in installer_docs:
        for installer in doc.get("Installers", []):
            path = asset_for(dist, installer["InstallerUrl"])
            expect(installer["InstallerSha256"].lower(), sha256(path), f"winget {path.name} sha256")
            switches = installer.get("InstallerSwitches", {})
            if "/PACKAGED" not in switches.get("Custom", ""):
                raise SystemExit("verify: the winget installer does not pass /PACKAGED, so the install would self-update")
    print("winget: version, URL and sha256 match the release")


def check_scoop(dist: Path, pm: Path, version: str) -> None:
    manifest = json.loads((pm / "scoop" / "cheatgear.json").read_text())
    expect(manifest["version"], version, "scoop version")
    for architecture in manifest["architecture"].values():
        path = asset_for(dist, architecture["url"])
        expect(architecture["hash"], sha256(path), f"scoop {path.name} hash")
    print("scoop: version, URL and hash match the release")


def check_chocolatey(dist: Path, pm: Path, version: str) -> None:
    nuspec = (pm / "chocolatey" / "cheatgear.nuspec").read_text()
    expect(re.search(r"<version>([^<]+)</version>", nuspec).group(1), version, "chocolatey version")
    package = pm / "chocolatey" / f"cheatgear.{version}.nupkg"
    if not package.is_file():
        raise SystemExit(f"verify: the bundle carries no {package.name}")
    script = (pm / "chocolatey" / "tools" / "chocolateyinstall.ps1").read_text()
    url = re.search(r"url64bit\s*=\s*'([^']+)'", script)
    checksum = re.search(r"checksum64\s*=\s*'([0-9a-fA-F]+)'", script)
    silent = re.search(r"silentArgs\s*=\s*'([^']*)'", script)
    if not url or not checksum or not silent:
        raise SystemExit("verify: chocolateyinstall.ps1 does not declare url64bit, checksum64 and silentArgs")
    path = asset_for(dist, url.group(1))
    expect(checksum.group(1).lower(), sha256(path), f"chocolatey {path.name} checksum")
    if "/PACKAGED" not in silent.group(1):
        raise SystemExit("verify: the Chocolatey install does not pass /PACKAGED, so the install would self-update")
    print("chocolatey: version, URL, checksum and /PACKAGED match the release")


def check_aur(dist: Path, pm: Path, version: str) -> None:
    pkgbuild = (pm / "aur" / "PKGBUILD").read_text()
    srcinfo = (pm / "aur" / ".SRCINFO").read_text()
    expect(re.search(r"^pkgver=(.+)$", pkgbuild, re.M).group(1), version, "AUR pkgver")
    source = re.search(r"^source=\((.+)\)$", pkgbuild, re.M).group(1)
    url = re.search(r"https?://\S+", source).group(0).rstrip('"')
    digest = re.search(r"^sha256sums=\('([0-9a-f]{64})'\)", pkgbuild, re.M).group(1)
    path = asset_for(dist, url)
    expect(digest, sha256(path), f"AUR {path.name} sha256sums")
    expect(re.search(r"^\s*pkgver = (.+)$", srcinfo, re.M).group(1), version, "AUR .SRCINFO pkgver")
    expect(re.search(r"^\s*sha256sums = ([0-9a-f]{64})$", srcinfo, re.M).group(1), digest, "AUR .SRCINFO sha256sums")
    # The meta package joined the bundle after the 1.8.1 release asset was published, so an older
    # bundle legitimately carries only the binary package.
    if not (pm / "aur" / "meta" / "PKGBUILD").is_file():
        print("aur: pkgver, source URL and sha256sums match the release (no meta package in this bundle)")
        return
    meta_pkgbuild = (pm / "aur" / "meta" / "PKGBUILD").read_text()
    meta_srcinfo = (pm / "aur" / "meta" / ".SRCINFO").read_text()
    expect(re.search(r"^pkgver=(.+)$", meta_pkgbuild, re.M).group(1), version, "meta AUR pkgver")
    expect(
        re.search(r"^\s*pkgver = (.+)$", meta_srcinfo, re.M).group(1), version, "meta AUR .SRCINFO pkgver"
    )
    # The meta package must depend on the real one; an empty PKGBUILD would install nothing.
    if "depends=('cheatgear-bin')" not in meta_pkgbuild:
        raise SystemExit("verify: the meta AUR PKGBUILD does not depend on cheatgear-bin")
    print("aur: pkgver, source URL and sha256sums match the release; the meta package tracks it")


def check_apt(dist: Path, pm: Path) -> None:
    packages = (pm / "apt" / "Packages").read_text()
    stanza = next(
        (part for part in packages.split("\n\n") if re.search(r"^Package: cheatgear$", part, re.M)),
        None,
    )
    if stanza is None:
        raise SystemExit("verify: apt/Packages carries no cheatgear stanza")
    filename = re.search(r"^Filename: (.+)$", stanza, re.M).group(1)
    digest = re.search(r"^SHA256: ([0-9a-f]+)$", stanza, re.M).group(1)
    size = int(re.search(r"^Size: (\d+)$", stanza, re.M).group(1))
    path = asset_for(dist, filename)
    expect(size, path.stat().st_size, f"apt {path.name} size")
    expect(digest, sha256(path), f"apt {path.name} SHA256")
    print("apt: filename, size and SHA256 match the release")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="release version without the leading v")
    parser.add_argument("--dist", required=True, type=Path, help="directory holding the release assets")
    parser.add_argument("--pm", required=True, type=Path, help="unpacked package-managers bundle")
    args = parser.parse_args()

    if not (args.dist / "latest.json").is_file():
        raise SystemExit(f"verify: {args.dist} carries no latest.json; it is not the release's asset directory")

    channels = {
        "winget": check_winget,
        "scoop": check_scoop,
        "chocolatey": check_chocolatey,
        "aur": check_aur,
    }
    ran = 0
    for name, check in channels.items():
        if (args.pm / name).is_dir():
            check(args.dist, args.pm, args.version)
            ran += 1
    if (args.pm / "apt").is_dir():
        check_apt(args.dist, args.pm)
        ran += 1
    if ran == 0:
        raise SystemExit(f"verify: {args.pm} carries no package-manager channel")
    print(f"verified {ran} channel(s) against the release assets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
