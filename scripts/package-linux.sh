#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
version="$(python scripts/release.py version)"
name="DAWSync-$version-Linux-x86_64"
mkdir -p release
tar -C dist -czf "release/$name.tar.gz" DAWSync
tar -tzf "release/$name.tar.gz" >/dev/null

pkg="$(mktemp -d)"
trap 'rm -rf "$pkg"' EXIT
mkdir -p "$pkg"/{DEBIAN,opt,usr/bin,usr/share/applications}
cp -a dist/DAWSync "$pkg/opt/"
ln -s /opt/DAWSync/DAWSync "$pkg/usr/bin/dawsync"
install -Dm644 build/DAWSync.png "$pkg/usr/share/icons/hicolor/256x256/apps/dawsync.png"
cat > "$pkg/usr/share/applications/dawsync.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=DAWSync
Comment=Exchange audio projects across DAWs
Exec=/opt/DAWSync/DAWSync
Icon=dawsync
Terminal=false
Categories=AudioVideo;Audio;
DESKTOP
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: dawsync
Version: $version
Architecture: amd64
Maintainer: DAWSync <manthan787@users.noreply.github.com>
Homepage: https://manthan.io/dawsync/
Section: sound
Priority: optional
Depends: libc6 (>= 2.35), libgl1, libegl1, libdbus-1-3, libfontconfig1, libglib2.0-0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xinerama0, libx11-xcb1, libsm6, libice6
Description: Versioned audio exchange for Ableton Live, Logic Pro and REAPER
CONTROL
dpkg-deb --root-owner-group --build "$pkg" "release/$name.deb"
dpkg-deb --info "release/$name.deb"
