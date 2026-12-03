#!/bin/sh
# One-line installer for CheatGear on x86_64 Linux.
#
#   curl -fsSL https://raw.githubusercontent.com/CheatGear/cg/main/install.sh | sh
#
# Picks the package for the running distribution, installs it, and grants the
# installed binary the read capability. Runs sudo only for the install step.
set -eu

REPO="CheatGear/cg"
DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN=1
fi

die() {
    printf 'cheatgear: %s\n' "$*" >&2
    exit 1
}

command -v curl >/dev/null 2>&1 || die "curl is required"
[ "$(uname -s)" = "Linux" ] || die "this installer supports Linux only"
[ "$(uname -m)" = "x86_64" ] || die "only x86_64 Linux is published"

json=$(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest") \
    || die "cannot read the latest release"
tag=$(printf '%s\n' "$json" | sed -n 's/^ *"tag_name": *"v\([^"]*\)".*/\1/p' | head -n 1)
[ -n "$tag" ] || die "the latest release has no tag"
names=$(printf '%s\n' "$json" | sed -n 's/^ *"name": *"\([^"]*\)".*/\1/p')

pick() {
    printf '%s\n' "$names" | grep -E "$1" | head -n 1 || true
}

as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    else
        sudo -- "$@"
    fi
}

run() {
    if [ "$DRY_RUN" -eq 1 ]; then
        printf 'would run:'
        printf ' %s' "$@"
        printf '\n'
    else
        "$@"
    fi
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Fetches the named asset into $tmp. In a dry run it only reports the name.
install_file() {
    name=$1
    printf 'cheatgear: %s\n' "$name"
    if [ "$DRY_RUN" -eq 1 ]; then
        printf 'would download: %s\n' "$name"
        return
    fi
    curl -fL --retry 3 -o "$tmp/$name" \
        "https://github.com/$REPO/releases/download/v$tag/$name" \
        || die "download failed: $name"
}

pkg=
if command -v pacman >/dev/null 2>&1; then
    pkg=$(pick "^cheatgear-bin-${tag}-[0-9]+-x86_64\.pkg\.tar\.zst$")
    [ -n "$pkg" ] || die "the $tag release has no Arch package"
    install_file "$pkg"
    run as_root pacman -U --noconfirm "$tmp/$pkg"
elif command -v apt-get >/dev/null 2>&1; then
    pkg="cheatgear_${tag}_amd64.deb"
    [ -n "$(pick "^${pkg}$")" ] || die "the $tag release has no .deb"
    install_file "$pkg"
    run as_root apt-get install -y "$tmp/$pkg"
elif command -v dnf >/dev/null 2>&1; then
    pkg=$(pick "^cheatgear-${tag}-[0-9]+\.x86_64\.rpm$")
    [ -n "$pkg" ] || die "the $tag release has no .rpm"
    install_file "$pkg"
    run as_root dnf install -y "$tmp/$pkg"
elif command -v zypper >/dev/null 2>&1; then
    pkg=$(pick "^cheatgear-${tag}-[0-9]+\.x86_64\.rpm$")
    [ -n "$pkg" ] || die "the $tag release has no .rpm"
    install_file "$pkg"
    run as_root zypper --non-interactive install --allow-unsigned-rpm "$tmp/$pkg"
else
    # No recognised package manager: the release archive carries the same install tree.
    pkg="cheatgear-v${tag}-x86_64-unknown-linux-gnu.tar.gz"
    [ -n "$(pick "^${pkg}$")" ] || die "the $tag release has no Linux archive"
    install_file "$pkg"
    run as_root tar -xzf "$tmp/$pkg" -C /
fi

# The packages apply this themselves; repeating it also covers the archive path and repairs a
# binary the self-updater replaced.
if command -v setcap >/dev/null 2>&1; then
    run as_root setcap cap_sys_ptrace=ep /usr/bin/cheatgear
else
    printf 'cheatgear: setcap is missing; install libcap to read another process\n' >&2
fi

if [ "$DRY_RUN" -eq 1 ]; then
    printf 'cheatgear: dry run complete\n'
else
    printf 'cheatgear: %s installed\n' "$tag"
fi
