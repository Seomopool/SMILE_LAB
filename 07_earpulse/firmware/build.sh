#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${NRFX:?path to nrfx v3.9.0}"
: "${CMSIS:?path to CMSIS_5 5.9.0 CMSIS/Core/Include}"
MDK="$NRFX/mdk"
mkdir -p build
for name in BUILD_NFC BUILD_SOLAR BUILD_CAPTURE FACTORY_FTM; do
    arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Os -g2 "-Wa,--debug-prefix-map,$PWD=firmware" "-Wa,--debug-prefix-map,$NRFX=nrfx" "-ffile-prefix-map=$PWD=firmware" "-ffile-prefix-map=$NRFX=nrfx" "-ffile-prefix-map=$CMSIS=CMSIS" -ffreestanding -fno-builtin -std=gnu11 -Wall -Wextra -Werror -Wno-unused-function -ffunction-sections -fdata-sections \
        -DNRF52832_XXAA -D__START=main -D__STARTUP_CLEAR_BSS -D"$name" -I"$MDK" -I"$CMSIS" \
        "$MDK/gcc_startup_nrf52.S" "$MDK/system_nrf52.c" snn.c transport.c main.c runtime.c -nostdlib \
        -L"$MDK" -T"$MDK/nrf52832_xxaa.ld" \
        -Wl,--gc-sections -Wl,--build-id=none -o "build/$name.elf"
    arm-none-eabi-objcopy -O ihex "build/$name.elf" "build/$name.hex"
    arm-none-eabi-size "build/$name.elf"
done
