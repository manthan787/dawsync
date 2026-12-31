"""Build on the target OS, then launch the packaged app with an isolated profile."""
from pathlib import Path
import os
import subprocess
import sys

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


root = Path(__file__).resolve().parent.parent
build = root / "build"


def render_icon(size):
    image = QImage(QSize(size, size), QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    QSvgRenderer(str(root / "assets/dawsync.svg")).render(painter)
    painter.end()
    return image


def icons():
    build.mkdir(exist_ok=True)
    if not render_icon(256).save(str(build / "DAWSync.png")):
        raise RuntimeError("Could not render application icon.")
    if sys.platform == "win32":
        if not render_icon(256).save(str(build / "DAWSync.ico")):
            raise RuntimeError("Could not generate Windows icon.")
    elif sys.platform == "darwin":
        iconset = build / "DAWSync.iconset"
        iconset.mkdir(exist_ok=True)
        for size in (16, 32, 128, 256, 512):
            for scale, suffix in ((1, ""), (2, "@2x")):
                render_icon(size * scale).save(str(iconset / f"icon_{size}x{size}{suffix}.png"))
        subprocess.run(["iconutil", "-c", "icns", str(iconset)], check=True)


def main():
    icons()
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(root / "DAWSync.spec")]
    env = os.environ.copy()
    env.setdefault("PYINSTALLER_CONFIG_DIR", str(build / "pyinstaller-cache"))
    if Path("/Library/Developer/CommandLineTools/usr/bin/lipo").exists():
        env.setdefault("DEVELOPER_DIR", "/Library/Developer/CommandLineTools")
    subprocess.run(args, cwd=root, check=True, env=env)
    executable = {"darwin": "DAWSync.app/Contents/MacOS/DAWSync", "win32": "DAWSync/DAWSync.exe"}.get(
        sys.platform, "DAWSync/DAWSync")
    env.update(QT_QPA_PLATFORM="offscreen", DAWSYNC_HOME=str(build / "smoke-test"))
    subprocess.run([str(root / "dist" / executable), "--smoke-test"], cwd=root, env=env, check=True, timeout=60)


if __name__ == "__main__":
    main()
