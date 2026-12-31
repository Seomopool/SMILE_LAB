# EarPulse firmware binary notices

The four ARM images under build/ link unmodified upstream Nordic MDK startup and system code from [nrfx v3.9.0](https://github.com/NordicSemiconductor/nrfx/tree/v3.9.0/mdk) and use Arm CMSIS Core headers from [CMSIS 5.9.0](https://github.com/ARM-software/CMSIS_5/tree/5.9.0/CMSIS/Core/Include).

- Copyright (c) 2009-2024 ARM Limited. All rights reserved. The upstream system template carries a modification notice from Nordic Semiconductor ASA. Arm CMSIS headers include Arm Limited copyrights, 2009-2022.
- Copyright (c) 2010-2024 Nordic Semiconductor ASA. All rights reserved. Additional nrfx files carry Copyright (c) 2017-2024, Nordic Semiconductor ASA.
- Preserve the applicable [Apache License 2.0](notices/Apache-2.0.txt), [Nordic MDK notice](notices/Nordic-MDK.txt) and [Nordic BSD notice](notices/Nordic-BSD.txt) with copies. These terms apply to the respective third-party material.

The WebAssembly detector uses the local detector code and a minimal C runtime. It does not include the Nordic startup implementation. No radio stack, third-party device macromodel, data recording, CMSIS source tree, signing secret or commercial KiCad component model is bundled with the firmware.
