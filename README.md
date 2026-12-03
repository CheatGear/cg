# CheatGear

CheatGear is a memory-editing and reverse-engineering toolkit for legitimate game research,
modding and tool development.

- Website: <https://cheatgear.com>
- Releases: <https://github.com/CheatGear/cg/releases>
- Community support: [Discord](https://discord.gg/P9Pddgz)

## Requirements

- Windows 10 or newer, or a 64-bit Linux distribution.
- The game must already be running; CheatGear attaches to it and never starts it.

## Install

### Windows

winget:

```powershell
winget install --id CheatGear.CheatGear -e
```

Chocolatey:

```powershell
choco install cheatgear
```

Scoop:

```powershell
scoop bucket add cheatgear https://github.com/CheatGear/cg
scoop install cheatgear
```

Or use the installer (`cheatgear_<version>_x64-setup.exe`) or the portable archive
(`cheatgear-v<version>-x86_64-pc-windows-msvc-portable.zip`) from
[Releases](https://github.com/CheatGear/cg/releases).

### Arch Linux

AUR:

```bash
yay -S cheatgear-bin   # or any AUR helper
```

### Ubuntu / Debian

```bash
sudo curl -fsSL https://raw.githubusercontent.com/CheatGear/cg/gh-pages/cheatgear.gpg \
  -o /usr/share/keyrings/cheatgear.gpg
echo "deb [signed-by=/usr/share/keyrings/cheatgear.gpg] https://raw.githubusercontent.com/CheatGear/cg/gh-pages stable main" \
  | sudo tee /etc/apt/sources.list.d/cheatgear.list
sudo apt update
sudo apt install cheatgear
```

### Fedora / RHEL

```bash
sudo rpm --import https://raw.githubusercontent.com/CheatGear/cg/gh-pages/RPM-GPG-KEY-cheatgear
sudo tee /etc/yum.repos.d/cheatgear.repo >/dev/null <<'EOF'
[cheatgear]
name=CheatGear
baseurl=https://raw.githubusercontent.com/CheatGear/cg/gh-pages/fedora/x86_64/
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://raw.githubusercontent.com/CheatGear/cg/gh-pages/RPM-GPG-KEY-cheatgear
EOF
sudo dnf install cheatgear
```

### openSUSE

```bash
sudo rpm --import https://raw.githubusercontent.com/CheatGear/cg/gh-pages/RPM-GPG-KEY-cheatgear
sudo zypper addrepo --refresh https://raw.githubusercontent.com/CheatGear/cg/gh-pages/fedora/x86_64/ cheatgear
sudo zypper install cheatgear
```

### AppImage or direct package

```bash
# Arch Linux package (from AUR)
git clone https://aur.archlinux.org/cheatgear-bin.git
cd cheatgear-bin
makepkg -s
sudo pacman -U cheatgear-bin-*.pkg.tar.zst

# Debian/Ubuntu package
sudo apt install ./cheatgear_<version>_amd64.deb

# Fedora/RHEL package
sudo dnf install ./cheatgear-<version>-1.x86_64.rpm

# AppImage
chmod +x cheatgear-<version>_x86_64.AppImage
./cheatgear-<version>_x86_64.AppImage
```

## Updates

Installations from AUR, winget, Chocolatey, Scoop, apt, dnf and zypper are managed by the package
manager and do not self-update; use the package manager to upgrade. The AppImage and the installer
from the Releases page keep the built-in updater.

## Linux read capability

The AUR, `.deb` and `.rpm` packages give `/usr/bin/cheatgear` the `cap_sys_ptrace=ep` capability at
install time, which is what lets it read a game you started without root. The AppImage cannot carry
that capability; use a package if you need to attach to a running game.

## Verify the download

The package repositories are GPG-signed. Import the key shown in the install steps and let
apt/dnf/zypper verify the signature; releases also carry minisign `.sig` files for the downloaded
artefacts.
