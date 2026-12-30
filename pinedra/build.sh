#!/bin/bash
# build.sh [make arguments]   pinedra/build/outrun2, the game for the MiSTer
set -e
cd "$(dirname "$0")"
bash kos.sh
[ -e src ] || ln -s .. src
[ -d inc ] || bash inc.sh
export PATH=$PATH:$HOME/gcc-arm-10.2-2020.11-x86_64-arm-none-linux-gnueabihf/bin
make -j"$(nproc)" O=obj "$@"
