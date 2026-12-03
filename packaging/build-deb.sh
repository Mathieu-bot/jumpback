#!/bin/sh
# Build dist/jumpback.deb: the app plus its pure-Python dependencies, pinned to the tested versions.
# Debian's own python3-webview is too old (3.x), so the Python side is bundled; apt brings GTK and WebKit.
# Usage: sh packaging/build-deb.sh   (PYTHON=.venv/bin/python to use a virtual environment's pip)
set -eu
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
VERSION=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
PKG=build/deb
rm -rf "$PKG" && mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" dist

# The versions CI tests with (packaging/requirements.txt): the .deb runs exactly what was tested.
"$PYTHON" -m pip install --quiet --no-deps --no-compile --target "$PKG/usr/lib/jumpback" . \
    -r packaging/requirements.txt
rm -rf "$PKG/usr/lib/jumpback/bin" "$PKG"/usr/lib/jumpback/*.dist-info

# The path is set inside Python, not with PYTHONPATH: the terminals Jumpback opens inherit its environment.
# -I: never import from the folder it is started in (a stray json.py would replace the real one).
cat > "$PKG/usr/bin/jumpback" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 -I -c 'import sys; sys.path.insert(0, "/usr/lib/jumpback")
from jumpback.app import main; sys.exit(main())' "$@"
EOF
chmod 755 "$PKG/usr/bin/jumpback"

# The applications-menu entry and icon, written by the app's own code.
"$PYTHON" -B -c 'import sys; sys.path.insert(0, sys.argv[1])
from jumpback.shell.store import install_desktop_entry
install_desktop_entry(sys.argv[2], ["jumpback"], open(sys.argv[3], encoding="utf-8").read())' \
    "$PKG/usr/lib/jumpback" "$PKG/usr/share" jumpback/ui/icon.svg

cat > "$PKG/DEBIAN/control" <<EOF
Package: jumpback
Version: $VERSION
Architecture: all
Maintainer: Mathieu-bot <Mathieu-bot@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1
Recommends: wmctrl
Section: devel
Priority: optional
Homepage: https://mathieu-bot.github.io/jumpback/
Description: Find, reread and jump back into your Claude Code sessions
 A desktop app that searches the whole Claude Code history of every account,
 shows a session with its subagents drawn as lanes, and resumes it in your
 terminal with the right account. Read-only on Claude Code files, no server.
EOF

dpkg-deb --build --root-owner-group "$PKG" dist/jumpback.deb >/dev/null
echo "dist/jumpback.deb ($VERSION)"
