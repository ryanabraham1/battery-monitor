// Pin map and fixed constants for the IR node, PCB rev C.
// Must match tools/design.py (the schematic source).
#pragma once
#include <Arduino.h>

// The same PCB is built two ways; they differ in the shunt (R1), the fuse and the load resistor.
// Must match BUILD in tools/design.py.
#define BUILD_A  120      // 120 = 0.5 mOhm shunt, 40 A fuse, 0.1 ohm load bank;  12 = 1 mOhm shunt, 30 A fuse, 1 ohm resistor

// ---- GPIO ----
#define PIN_NTC_FET    1   // ADC1, MOSFET drain copper (TH1)
#define PIN_NTC_BATT   2   // ADC1, BATT+ stud and fuse joint (TH3)
#define PIN_NTC_CHG    9   // ADC1, charger fuse and relay (TH4)
#define PIN_NTC_SHUNT  10  // ADC1, shunt (TH2)
#define PIN_CAN_RX     11
#define PIN_CAN_TX     12
#define PIN_NFC_SDA    13  // PN532 on its own bus
#define PIN_NFC_SCL    14
#define PIN_RELAY_EN   21  // high = relay energised = charger DISCONNECTED (NC contact opens)
#define PIN_LOAD_EN    47  // high = request pulse (one-shot caps it at ~220 ms in hardware)
#define PIN_LOAD_FB    48  // one-shot output readback, high while the gate driver is enabled
#define PIN_NFC_IRQ    35  // GPIO35-37 are free on N4/N8/N16 modules, but not on the octal-PSRAM R8/R16V ones
#define PIN_NFC_RST    36
#define PIN_I2C0_SDA   38  // INA226
#define PIN_I2C0_SCL   39
#define PIN_INA_ALERT  40
#define PIN_LED_R      5   // three separate 0603 LEDs, active low
#define PIN_LED_G      6
#define PIN_LED_B      7

// ---- measurement ----
#define INA_ADDR         0x40
#define PULSE_MS         100     // firmware pulse length
#define PULSE_SKIP_MS    40      // ignore samples before this (lead inductance, driver rise, averaging window)
#define BASELINE_SAMPLES 16
#define MIN_TEST_VOLTS   10.5f
#define BATT_PRESENT_V   9.0f
#if BUILD_A == 120
#define SHUNT_OHMS       0.0005f // INA226 full scale = 163 A
#define FUSE_MOHM        1.3f    // the voltage tap is after the MIDI fuse: default for the "lead" setting (Littelfuse 498, 40 A)
#define MIN_TEST_GAP_MS  30000   // duty limit for the load resistors and the fuse
#define DI_MIN_A         60.0f   // below this the load bank / thermostat is open or a lug is loose
#define DI_MAX_A         155.0f
#define STUCK_A          3.0f    // load current still flowing 60 ms after the pulse = stuck MOSFET
#define PULSE_A_SCALE    1.0f    // result frame: pulse current in whole amps (the hub reads FLAG_120A to know)
#elif BUILD_A == 12
#define SHUNT_OHMS       0.001f  // INA226 full scale = 81 A
#define FUSE_MOHM        2.1f    // the voltage tap is after the MIDI fuse: default for the "lead" setting (Littelfuse 498, 30 A)
#define MIN_TEST_GAP_MS  10000
#define DI_MIN_A         5.0f
#define DI_MAX_A         20.0f
#define STUCK_A          1.0f
#define PULSE_A_SCALE    10.0f   // result frame: pulse current in 0.1 A
#else
#error "BUILD_A must be 120 or 12"
#endif

// ---- temperature limits ----
#define MAX_FET_TEMP_C   80      // no pulse above this
#define MAX_COPPER_C     85      // shunt, battery stud, charger fuse/relay: no pulse, and the charger is disconnected ...
#define COPPER_OK_C      65      // ... until every one of them is below this again

// ---- CAN (250 kbit/s, 11-bit IDs, little-endian payloads) ----
#define CAN_ID_CMD     0x080   // + node id, or exactly 0x080 for "all nodes"
#define CAN_ID_STATUS  0x100   // + node id, 1 Hz
#define CAN_ID_UID     0x180   // + node id, on change and every 5 s
#define CAN_ID_RESULT  0x200   // + node id, sent 3x after each test

enum Cmd : uint8_t { CMD_TEST = 1, CMD_CHARGER = 2, CMD_IDENTIFY = 3, CMD_CLEAR_FAULT = 4 };

enum State : uint8_t {
  ST_NO_BATT = 0,
  ST_IDLE = 1,       // battery present, not charging
  ST_CHARGING = 2,
  ST_SETTLE = 3,     // charger disconnected, waiting before the pulse
  ST_TEST = 4,
  ST_FAULT_STUCK = 0x80,  // load current did not stop after the pulse (latched)
};

enum Err : uint8_t {
  ERR_NONE = 0,
  ERR_LOW_VOLTAGE = 1,
  ERR_HOT = 2,
  ERR_NO_PULSE = 3,    // one-shot / driver never turned on
  ERR_LOAD_OPEN = 4,   // pulse current too low: resistor missing, thermostat open, bad lug
  ERR_OVERCURRENT = 5,
  ERR_INA = 6,         // no samples from the INA226
  ERR_STUCK = 7,
  ERR_SENSOR = 8,      // a temperature sensor is open: no pulses until it is repaired
};

// status flags
#define FLAG_TAG        0x01
#define FLAG_CHG_CONN   0x02
#define FLAG_NFC_OK     0x04
#define FLAG_INA_OK     0x08
#define FLAG_RESULT_OK  0x10
#define FLAG_HOT        0x20   // charger held off because a high-current joint is hot
#define FLAG_SENSOR     0x40   // a temperature sensor is open
#define FLAG_120A       0x80   // 120 A build: tells the hub how the result frame's pulse current is scaled
