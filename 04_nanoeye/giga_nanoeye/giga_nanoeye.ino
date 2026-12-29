// NanoEye 16-channel sampler for Arduino GIGA R1 WiFi (main core).
// Samples OUT1-OUT16 with the ADC and streams every sample over USB. Pins are only ever inputs.
// The 1.2 V pulses are too low for the GIGA's 3.3 V digital inputs, so analog inputs are used.
// Sends channels in pin order A0-A13, D2, D3. Which sensor is on which pin is set in giga.py; see WIRING.txt.
#include <Arduino.h>
#include <mbed.h>
#include "stm32h7xx_hal.h"

constexpr int NCH = 16, NSCAN = 50, NBLK = 64;          // 64 blocks = 1.6 s of buffer if the PC is slow
constexpr uint32_t RATE = 2000;                         // scans/s of all 16; pulses are ~1.7 ms, so 3+ samples each

const PinName PINS[NCH] = {PC_4, PC_5, PB_0, PB_1, PC_3, PC_2, PC_0, PA_0,      // A0-A7
                           PC_2C, PC_3C, PA_1C, PA_0C, PA_4, PA_5,              // A8-A13
                           PA_3, PA_2};                                         // D2, D3
mbed::AnalogIn *adc[NCH];

struct __attribute__((packed)) Block {
  char magic[4];
  uint32_t seq, scan0, t_us;
  uint16_t nscan, nch;
  uint32_t missed;                                      // sample ticks skipped since power-up
  uint16_t scan_us, rate;                               // longest scan in this block, scans/s
  uint32_t sum;                                         // byte sum of data[]
  uint16_t data[NSCAN][NCH];                            // 0-65535 = 0-3.3 V
};
static Block ring[NBLK];
volatile uint32_t head = 0, tail = 0, ticks = 0;
rtos::EventFlags tickFlag;
rtos::Thread sampler(osPriorityRealtime, 4096);
mbed::Ticker ticker;

void onTick() { ticks++; tickFlag.set(1); }

void sampleLoop() {
  uint32_t seq = 0, scan = 0, missed = 0, seen = ticks;
  for (;;) {
    Block &b = ring[head % NBLK];
    uint16_t worst = 0;
    uint32_t sum = 0;
    b.scan0 = scan;
    for (int s = 0; s < NSCAN; s++, scan++) {
      tickFlag.wait_any(1);
      uint32_t now = ticks;
      missed += now - seen - 1;
      seen = now;
      uint32_t t0 = micros();
      if (!s) b.t_us = t0;
      for (int c = 0; c < NCH; c++) {
        uint16_t v = adc[c]->read_u16();
        b.data[s][c] = v;
        sum += (v & 255) + (v >> 8);
      }
      uint32_t d = micros() - t0;
      if (d > worst) worst = d > 65535 ? 65535 : d;
    }
    memcpy(b.magic, "NEY1", 4);
    b.seq = seq++; b.nscan = NSCAN; b.nch = NCH; b.missed = missed; b.scan_us = worst; b.rate = RATE; b.sum = sum;
    __DMB();
    if (head - tail < NBLK - 1) head = head + 1;        // full: block is overwritten, PC sees the gap in seq
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LEDG, OUTPUT);
  for (int c = 0; c < NCH; c++) adc[c] = new mbed::AnalogIn(PINS[c]);
  // A4/A9, A5/A8 and A7/A11 are paired pads: open the internal switches so neighbours stay separate
  __HAL_RCC_SYSCFG_CLK_ENABLE();
  HAL_SYSCFG_AnalogSwitchConfig(SYSCFG_SWITCH_PA0, SYSCFG_SWITCH_PA0_OPEN);
  HAL_SYSCFG_AnalogSwitchConfig(SYSCFG_SWITCH_PA1, SYSCFG_SWITCH_PA1_OPEN);
  HAL_SYSCFG_AnalogSwitchConfig(SYSCFG_SWITCH_PC2, SYSCFG_SWITCH_PC2_OPEN);
  HAL_SYSCFG_AnalogSwitchConfig(SYSCFG_SWITCH_PC3, SYSCFG_SWITCH_PC3_OPEN);
  sampler.start(sampleLoop);
  ticker.attach(&onTick, std::chrono::microseconds(1000000 / RATE));
}

void loop() {
  // The core's USB serial can wedge if the PC closes the port mid-transfer, so start fresh after every session.
  // 1200 baud is the upload request: leave that to the core, which restarts into the bootloader.
  static bool streamed = false;
  if (streamed && !Serial && Serial.baud() != 1200) { delay(50); NVIC_SystemReset(); }
  if (tail == head) { delay(1); return; }
  if (!Serial) { tail = head; return; }                 // nobody listening: drop, stay current
  Serial.write((const uint8_t *)&ring[tail % NBLK], sizeof(Block));
  tail = tail + 1;
  streamed = true;
  digitalWrite(LEDG, (tail / 20) & 1);                  // green blink = streaming
}
