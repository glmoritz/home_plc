# IO-LITE: the simple I/O board

Status: **schematic draft**, not laid out, not built. Last updated 2026-12-22.

A teaching version of the I/O board for driving a didactic plant. Common parts, hand soldering, the parts that die in sockets. It plugs onto the same CPU-C6 and CPU-P4 boards as IO-24.

It follows the basic ideas of IEC 61131-2 (input levels, isolation, terminal protection). It is **not** a compliant or safety-rated product.

| | IO-LITE | IO-24 (`io-board/`) |
|---|---|---|
| Inputs | 8, zener + optocoupler; DI1/DI2 fast | 8, MAX22190; DI1/DI2 fast |
| Outputs | 8 + 2 fast, TBD62783A, high side (sourcing), 200 mA | 8, IPS4140HQ, high side (sourcing), 0.6 A |
| Supply | 24 V or 12 V, separate load supply 2L+ | 24 V, separate load supply 2L+ |
| Analog in | 4, 0–10 V or 0/4–20 mA by jumper, 12 bit | 2 universal (4–20 mA, thermocouple, RTD), 24 bit |
| Analog out | 2, 0–10 V, 12 bit | 1, 4–20 mA |
| RS-485, expansion bus | none | yes |

## How it works

```
        CPU side (3.3 V)   |  field side (5 V)
SCK, MOSI, LATCH  ---> ISO7741 ---> 74HC595 ---> 2 x TBD62783A --> DO1-DO8
MISO              <--- ISO7741 <--- 74HC165 <--- 6 x PC817  <----- DI3-DI8
                                           ^---- 2 x 6N137  <----- DI1, DI2
IO_FAST1/2        <--- ISO7742 <-----------'
IO_FQ1/2          ---> ISO7742 ---> 74HC08  ---> TBD62783A   ---> FQ1, FQ2
CS_ADC, CS_DAC    ---> ISO7741 ---> MCP3208  <--- divider or shunt <--- AI1-AI4
                              `---> MCP4922  ---> LM358           ---> AO1, AO2
IO_FAULT          <--- ISO7741 <--- high when the field side has no power
```

- **Input channel**: terminal, SMBJ TVS, resistor, zener, LED, optocoupler. The zener sets the switching threshold. The LED carries the same current as the optocoupler, so it shows what the PLC sees. A 1N4148W protects against reversed polarity.
- **Input common (1M)** is separate from the board's 0 V. Wire it to the sensor supply's 0 V. Inputs take PNP (sourcing) sensors and dry contacts to +.
- **Output channel**: the load goes between the terminal and 0 V, the usual PLC wiring. The TBD62783A has a diode to 0 V on each output, so a coil freewheels when it turns off. The TVS on each output takes surges from the cable.
- **Load supply (2L+)** has its own terminal, fuse, TVS and reverse-polarity diode. An emergency stop can cut 2L+ and leave the PLC running.
- **Analog input**: TVS, 50 mA PTC, then a 2.5:1 divider into the ADC. A jumper adds a 100 Ω shunt for current signals. The PTC protects the shunt from a 24 V wiring mistake.
- **Analog output**: DAC and LM358 with a gain of 2.5. ADC and DAC share one 4.096 V reference.
- **One SPI bus**: the 74HC08 stops the clock to the 74HC registers while the ADC or DAC is selected, so analog traffic cannot disturb the digital outputs. The 74HC165 drives MISO through 4k7, so the ADC overrides it.
- **Watchdog**: a 74HC123 restarted by each latch pulse. If the CPU stops scanning for about 0.1 s, all outputs turn off, including FQ1/FQ2, and AO1/AO2 go to 0 V. No heartbeat signal is needed.
- **Start-up**: a 10 ms reset clears the output shift register, and the outputs stay off until the first latch pulse.

## Changing between 24 V and 12 V

The 16 parts that must change are through-hole. The schematic holds both values: the normal value is for 24 V, the field `Value_12V` is for 12 V.

| Part | Qty | 24 V | 12 V | |
|---|---:|---|---|---|
| Input resistor | 8 | 1k8, 0.6 W | 680R, 0.6 W | must change |
| Input zener | 8 | BZX55C5V1 | BZX55C2V4 | must change |
| TVS | 26 | SMBJ30CA | SMBJ15CA | recommended: the 30 V type works at 12 V but clamps higher |

Nothing else changes, but with a 12 V supply AO1/AO2 stop at about 7.5 V. Never put 24 V on a board fitted with SMBJ15CA.

Calculated input behaviour (LED 2.0 V, optocoupler 1.2 V to 1.4 V):

| | 24 V set | 12 V set |
|---|---|---|
| No current below about | 8 V | 5.5 V |
| Current at nominal | 8.7 mA at 24 V | 9.4 mA at 12 V |
| Current at maximum | 12.1 mA at 30 V | 13.8 mA at 15 V |
| IEC Type 1 point | 3.7 mA at 15 V (needs 2 to 15 mA) | no 12 V reference used |
| DI1/DI2 guaranteed on (5 mA in the 6N137) from | 17.5 V | 9.2 V |

Use input LEDs with 2 V forward voltage (yellow-green, yellow, red). Pure green and blue types drop about 3 V.

BOM with both columns:

```sh
kicad-cli sch export bom io-lite/io-lite.kicad_sch -o bom.csv \
  --fields 'Reference,Value,Value_12V,Footprint,${QUANTITY}' \
  --labels 'Ref,Value 24V,Value 12V,Footprint,Qty' \
  --group-by 'Value,Value_12V,Footprint'
```

## Stacking connector

Same positions as in [stacking-connector.md](stacking-connector.md), so the CPU boards need no change. These pins have another meaning:

| Pin | IO-24 | IO-LITE |
|---:|---|---|
| 9, 10 | IO_A0, IO_A1 | IO_FQ1, IO_FQ2: fast outputs, high = on |
| 11 | IO_CS_N | IO_LATCH: idles high, see below |
| 12 | IO_HEARTBEAT | IO_CS_ADC_N |
| 18 | IO_A2 | IO_CS_DAC_N |
| 19, 20 | IO_FAST1/2, high = on | IO_FAST1/2, **low = on** (CPU-P4 only) |

Pins 15 to 17 (RS-485) are not connected.

## Firmware

One scan, SPI mode 0, MSB first, 1 MHz or less:

1. Pulse LATCH low for at least 1 µs, then high. This samples the inputs.
2. Transfer 8 bits with LATCH high: send the outputs (bit 0 = DO1, 1 = on), receive the inputs (bit 0 = DI1, **0 = on**, so invert the byte).
3. Pulse LATCH again. This applies the outputs.

- LATCH is a plain GPIO, not the SPI peripheral's chip select: it must be high while the clock runs.
- Scan at least every 50 ms or the watchdog turns the outputs off.
- Drive LATCH from the control loop itself, never from a timer or DMA, or the watchdog proves nothing.
- FQ1/FQ2 suit LEDC PWM. The TBD62783A turns off in about 2 µs, so keep the PWM at 10 kHz or less.
- With the field side unpowered, IO_FAULT is high and all digital inputs read off.

### Analog

Use the same bus, SPI mode 0, 1 MHz or less, LATCH high. IO_CS_ADC_N and IO_CS_DAC_N can be normal SPI chip selects. Never pull both low together.

| Signal | Chip and channel | Scale (nominal) |
|---|---|---|
| AI1–AI4, voltage | MCP3208 CH0–CH3, single-ended | 400 counts per volt, 10 V = 4000 |
| AI1–AI4, current | same, jumper fitted | 39.9 counts per mA, 4 mA = 160, 20 mA = 798 |
| Board supply | MCP3208 CH4 | 99 counts per volt |
| AO1, AO2 | MCP4922 DAC A, DAC B, gain 1x, SHDN bit = 1 | 400 counts per volt |

- 4–20 mA below about 3.6 mA (144 counts) means a broken wire.
- Firmware cannot read the jumpers: the channel mode in the configuration must match.
- After a watchdog trip the DAC still holds its old value. Write both DAC channels before restarting the scan.
- Expect about 1 to 2 % error from the resistors; calibrate per channel if you need better.

## Limits

- **200 mA per output** with all ten on, up to 50 °C around the board. A single output can carry up to 400 mA. Two chips carry five outputs each; worst case is about 0.85 W per chip, against 1.18 W allowed for the DIP package at 50 °C.
- **About 0.9 V is lost** between 2L+ and an output at 200 mA (series diode plus driver).
- **No short-circuit protection on the outputs.** A shorted load destroys the TBD62783A; replace it in its socket. The 2.5 A fuse limits the damage, it does not save the chip.
- **Analog is not isolated from the field 0 V.** Current in the shared 0 V shows up as error. Return the loads straight to the 0 V of the power supply, not through the board, and the sensors to the M terminals next to AI.
- **Analog inputs load a 0–10 V source with 50 kΩ.** That is fine for normal transmitters, not for a bare high-value potentiometer (use 1 kΩ to 5 kΩ).
- **Never connect a supply to an output terminal.** It feeds 2L+ backwards through the driver and can power the other loads.
- The 5 V regulator runs at about 1.0 W at 24 V with everything on. Give its tab copper, or fit a pin-compatible switching module (K7805-500R3). Check the module's input range: an R-78E5.0-0.5 stops at 28 V.
- The M terminal next to 2L+ must be wired to the supply 0 V: the coils freewheel through it.

## Open

- PCB layout: 33 terminal positions: supply + DI + AI on one edge (18, 91 mm), DO + AO on the other (15, 76 mm). With 224 parts, small SMD parts may have to go on the bottom side. Use wide copper (2 A) for 2L+. Keep the ADC and its filters away from the output drivers. Keep the isolators, PS1 and C10 as the only parts across the barrier.
- A distributor listed the TBD62783APG (DIP) as no longer manufactured. Check stock before layout. The surface-mount TBD62783AFWG has the same pinout but a different footprint.
- To build a board without analog, leave out the `analog_in` and `analog_out` sheets but keep U5: it holds the chip selects high, which the register clock needs.
- The PS1 footprint comes from the Mornsun drawing. Print it 1:1 and check it against the real part before ordering boards.
