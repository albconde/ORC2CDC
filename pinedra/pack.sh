#!/bin/sh
# pack.sh PROGRAM NAME VERSION OUTDIR   the package Pinedra Collection installs: OUTDIR/NAME-mister-VERSION.tar.gz with
# NAME (PROGRAM), prepare.py, PORT.txt and licenses/ (what the program is made of); with OutRun 2, extras/ps2make
# too, which lies beside PROGRAM and makes what the converted disc lacks. Nothing of the disc: it works on the player's own images.
# The same files give the same archive (names in order, no owners, one date).
set -e
[ $# -eq 4 ] || { echo "usage: mister/pack.sh PROGRAM outrun2 VERSION OUTDIR"; exit 1; }
PROG=$1 N=$2 V=$3 OUT=$4
HERE=$(cd "$(dirname "$0")" && pwd)
case $N in
outrun2) T_NAME="OutRun 2" ;;
*) echo "pack.sh: outrun2, not $N"; exit 1 ;;
esac
[ -f "$PROG" ] || { echo "pack.sh: $PROG is not there"; exit 1; }
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
install -m 755 "$PROG" "$T/$N"
PATH=$PATH:$HOME/gcc-arm-10.2-2020.11-x86_64-arm-none-linux-gnueabihf/bin
"${STRIP:-arm-none-linux-gnueabihf-strip}" -s "$T/$N"         # no paths of the builder's folders
install -m 755 "$HERE/prepare.py" "$T/prepare.py"
if [ $N = outrun2 ]; then
    mkdir "$T/extras"
    install -m 755 "$(dirname "$PROG")/ps2make" "$T/extras/"
fi
mkdir "$T/licenses"
install -m 644 "$HERE"/licenses/* "$T/licenses/"
cat > "$T/PORT.txt" <<TXT
$T_NAME for the MiSTer with the Pinedra SPEC VR2 core. Version $V.
ORC2CDC by ArkRetro (PORT BY ARKRETRO), built for the MiSTer's ARM.
Installed and started by Pinedra Collection. It needs the GD-ROM image that ArkRetro's converter made from your game.
TXT
mkdir -p "$OUT"
tar -C "$T" --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-01-01 00:00:00Z' -cf - . |
    gzip -9 -n > "$OUT/$N-mister-$V.tar.gz"
sha256sum "$OUT/$N-mister-$V.tar.gz"
wc -c < "$OUT/$N-mister-$V.tar.gz"
