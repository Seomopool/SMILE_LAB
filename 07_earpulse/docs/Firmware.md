# Firmware, capture and receiver

[Hardware and wiring](Assembly.md) · [Bench guide](Bench.md) · [Build commands](Rebuild.md) · [Third-party notices](../firmware/NOTICE.md)

The [nRF52832 program](../firmware/main.c) is bare metal and links at address zero. The chip antenna module has its main crystal. Link supplies a 32.768 kHz crystal. There is no SoftDevice, bootloader, pairing, USB serial console, GATT service, hosted analytics or network service. The analog heads never connect to the radio directly.

## Choosing and programming one image

| File | Role | Check |
|---|---|---|
| [BUILD_CAPTURE.hex](../firmware/build/BUILD_CAPTURE.hex) | 30 s wired acquisition without NFC or BLE transmission | `ep_status = 960` and `ep_count = 960` indicate success |
| [FACTORY_FTM.hex](../firmware/build/FACTORY_FTM.hex) | One-time static mailbox configuration for a new ST tag | `ep_status = 1`. This image can change tag EEPROM. |
| [BUILD_NFC.hex](../firmware/build/BUILD_NFC.hex) | Write up to one report/s to the ST mailbox | 1 written, 0 busy, negative on I²C fault |
| [BUILD_SOLAR.hex](../firmware/build/BUILD_SOLAR.hex) | Advertise the report on three BLE channels every 2.000 to 2.010 s | 1 completed, 0 radio or HF clock timeout |

1. Use a dedicated, blank Raytac MDBT42Q-512KV2. Record the part and revision. Do not overwrite a board with required existing firmware or configuration. The supplied HEX files contain only processor flash. The factory image additionally writes the external tag when it runs.
2. Disconnect all harvest sources and remove the RF field. Power Link TP1 from the stable isolated **3.8 V** bench supply, limited to 20 mA after shorts checks. Confirm TP2 near 2.2 V. Connect SWD ground, SWDIO, SWDCLK and target-reference input from Link J3 pins 1, 2, 3 and 5. Use a probe whose I/O follows 2.2 V. Disable its power output. Leave pin 4 alone unless P0.21 has been configured as reset. No UICR change is required.
3. Use the probe's nRF52832 flash utility in SWD mode. Start at 100 to 400 kHz, select the chosen Intel HEX, program only the addressed flash and verify by readback. Use a system reset or power cycle. Avoid automatic full-chip recovery. The project cannot check probe-specific behavior. Debug mode can change power substantially.
4. To inspect variables, load the matching ELF into a debugger and attach using the probe's GDB server. From the project root, for a local server on port 2331, these commands attach to a finished capture. A probe with a different port needs its own endpoint. **Do not reset or load the image again when retrieving data.**

```sh
arm-none-eabi-gdb firmware/build/BUILD_CAPTURE.elf
```

```gdb
target remote localhost:2331
print ep_count
print ep_status
print ep_gaps
print ep_adc_faults
source firmware/capture.gdb
detach
quit
```

Allow about 32 s after startup before halting. If an early debugger attachment halts a running capture, let it run continuously through a fresh acquisition. [capture.gdb](../firmware/capture.gdb) checks the status before dumping `ear-capture.bin`. Use a fresh working filename between runs. The file is little-endian signed 16-bit words in **LT, PT, LR, PR** order, 960 frames × 8 bytes, exactly 7,680 bytes. Its nominal scale is 2.4 V / 4096. Direct import in [EarPulse](../EarPulse.html) requires the raw binary. CSV export is for further analysis.

## NFC setup on new parts only

The [ST25DV04KC](https://www.st.com/resource/en/datasheet/st25dv04kc.pdf) must permit Fast Transfer Mode (FTM). The factory utility is a separate image to keep EEPROM writes out of the measurement loop. It assumes the correct, new factory-default IC on a wired, stable supply. Do not run it on owned, provisioned, locked or unknown tags. Do not use it to change passwords or locks.

1. With no RF field and no energy harvesting, program FACTORY_FTM. Confirm the 10 kΩ pull-ups and U1 supply. Keep power stable throughout. Observe `ep_status` with the matching ELF.
2. The utility reads static FTM at system I²C address 0x57, register 0x000D. It returns success if already enabled and refuses a nonzero disabled configuration. For the fresh default it presents the documented factory value, verifies session status, writes 0x01 to FTM, waits 20 ms and reads back. It does not change credentials. A negative status requires inspection, not repeated writes.
3. On success replace the image with BUILD_NFC, verify and power down. Remove debugger and supply. Install the intended R6 path. Check the coil with [the bench procedure](Bench.md).
4. The Android reader uses addressed ISO 15693 manufacturer commands, checks the tag family and static FTM bit, then sets the volatile EH_EN through RF dynamic address 0x02. It polls RF MB_CTRL_Dyn at 0x0D and reads the full mailbox. The processor accesses dynamic MB_CTRL at **I²C 0x2006** and bytes from 0x2008 through user slave 0x53. It does not overwrite an unread message. Post-write address polling follows [ST ES0617](https://www.st.com/resource/en/errata_sheet/es0617-st25dv04kc-st25dv16kc-and-st25dv64kc-device-limitations-stmicroelectronics.pdf). Loss of field or collision can interrupt the session. Allow a fresh start and discard stale reports.

The I²C pins are P0.14 SDA and P0.15 SCL, used open drain. NFC status codes −1 through −4 distinguish status read, mailbox enable, payload write and post-write poll faults. Factory codes −1 through −6 indicate read, non-default configuration, session request, session verification, static write or readback failure. ADC startup codes −10 through −12 indicate calibration timeout, stop timeout or temporary DMA start failure. −13 means the cycle counter was unavailable. Capture −30 means a missing tick and −31 an ADC failure.

## Android receiver

[Source and signed test APK](../reader/android/) target a controlled Android 12+ bench phone. The APK uses a temporary test certificate. Each rebuild uses a different key, so replace a prior test install deliberately. No install, RF transmission or physical phone test has been performed. The manifest requests NFC and Bluetooth scan/connect permissions. It does not request Internet access.

- **NFC** requires a phone or reader supporting [NfcV](https://developer.android.com/reference/android/nfc/tech/NfcV) and a continuous field. Bring one commissioned test tag to the antenna and keep it steady. Wait at least 15 s, often longer. Closing the app or losing the field interrupts power.
- **Solar** uses foreground scanning. Grant the requested Bluetooth permissions and tap Solar again. Test one tag at a time. The app selects the first matching valid address and clears a stale estimate after 5.5 s. Stop and clear before switching devices. Some Android devices filter scan results.
- BLE uses legacy, nonconnectable, nonscannable, 1 Mbit/s advertisements at the programmed −4 dBm setting on channels 37, 38 and 39. Advertising data contains one service-data element of type 0x21 with the 128-bit service UUID `9eb74cf0-40ae-44c0-8c19-f1a87e790911` followed by 13 report bytes. The device-derived static address is trackable. Data are public, unauthenticated and unencrypted. Only use synthetic bench data. Use an appropriate RF test setting.

## Report format

Both links carry identical little-endian data from [snn_packet](../firmware/snn.c). The counter is per send attempt, wraps at 65,536 and restarts after a reset. A gap can be a lost message or a busy mailbox. Payload checks detect many errors, not replay or spoofing.

| Offset | Width | Meaning |
|---:|---:|---|
| 0 | 1 | 0xA1 type and revision |
| 1 | 1 | Flags. 0x01 alone means a rate was reported. |
| 2 | 2 | Sequence |
| 4 | 1 | bpm, zero for unavailable |
| 5 | 1 | Heuristic quality 0 to 100, not a probability |
| 6 | 2 | Latest accepted interval, milliseconds. May be zero. |
| 8 | 2 | Smoothed event drive in internal units |
| 10, 11 | 1 each | Tissue and reference mean LIGHT in 10 mV steps |
| 12 | 1 | Additive check byte. All 13 bytes sum to zero modulo 256. |

Flags are 0x02 warming, 0x04 poor DC illumination or ratio, 0x08 motion or excessive shared drive, 0x10 clipping, 0x20 unstable intervals and 0x40 gap or fault hold. A missing estimate is never zero heart rate. The reader checks the protocol, validity, rate and checksum. See [host protocol results](../validation/firmware/protocol.txt) and [ARM execution results](../validation/firmware/arm.txt).
