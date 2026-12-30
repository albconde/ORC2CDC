#!/bin/bash
# kos.sh   kos/: the few files of KallistiOS that the build uses, at a fixed commit, their contents checked
set -e
cd "$(dirname "$0")"
C=d81aa3fda0520b6ca64098ce9d1d43e7562142d9
SUM=072a1534f5063e3c9abfa837750de2c73b83dbeb57d297f13aa0edac1ab0b70d
[ "$(cat kos/.commit 2> /dev/null)" = $C ] && exit
D=KallistiOS-$C K=KallistiOS-$C/kernel/arch/dreamcast
rm -rf kos.new kos
mkdir kos.new
curl -fsSL -m 300 https://codeload.github.com/KallistiOS/KallistiOS/tar.gz/$C |
    tar xz -C kos.new --strip-components=1 $D/include $D/addons/include/kos/img.h $K/include $K/hardware/pvr $K/util/vmu_pkg.c
s=$(cd kos.new; find . -type f | LC_ALL=C sort | xargs sha256sum | sha256sum)
[ "${s%% *}" = $SUM ] || { echo "kos.sh: not the files expected (${s%% *})"; exit 1; }
echo $C > kos.new/.commit
mv kos.new kos
