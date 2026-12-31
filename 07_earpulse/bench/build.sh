#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python -m ziglang cc -target wasm32-freestanding -nostdlib -ffreestanding -fno-builtin -Oz -Ifirmware \
  -Wl,--no-entry -Wl,--export=ep_reset -Wl,--export=ep_feed -Wl,--export=ep_packet -Wl,--export=ep_membrane \
  -Wl,--strip-all firmware/snn.c firmware/runtime.c bench/web.c -o bench/snn.wasm
python bench/compile.py
