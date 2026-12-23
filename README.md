# home_plc

Current state and next steps: [docs/status.md](docs/status.md).

A small 24 V PLC in the Siemens S7-1200 style: an I/O board at the bottom and a CPU board stacked on top, for DIN-rail mounting in a cabinet. KiCad 10.

## Boards

| Folder | Board | Contents |
|---|---|---|
| `io-board/` | IO-24 | 24 V field side: 8 DI (DI1/DI2 also as fast inputs straight to the CPU), 8 DO (own 24 V load supply terminals), 2 universal analog in (4–20 mA, thermocouple, Pt100/Pt1000), 1 × 4–20 mA out, isolated RS-485, output watchdog, expansion connector, and the whole isolation barrier |
| `io-lite/` | IO-LITE | Simple teaching version of the I/O board, 24 V or 12 V: 8 DI (optocouplers, 2 fast), 8 DO + 2 fast DO (TBD62783A, sourcing), 4 AI (0–10 V / 4–20 mA), 2 AO (0–10 V), isolated SPI. See [docs/io-lite.md](docs/io-lite.md) |
| `cpu-c6/` | CPU-C6 | ESP32-C6-DevKitC-1 socket, RTC, RUN/ERR LEDs and RUN/STOP switch on an I2C expander |
| `cpu-p4/` | CPU-P4 | Waveshare ESP32-P4-ETH-M socket, ESP32-C6-DevKitC-1 socket (Wi-Fi coprocessor), RTC, optional GPS breakout header (UART + PPS), RUN/ERR LEDs and RUN/STOP switch on an I2C expander |

Either CPU board plugs onto either I/O board through one connector: see [docs/stacking-connector.md](docs/stacking-connector.md).
Expansion modules chain from the side of the I/O board: see [docs/expansion-bus.md](docs/expansion-bus.md).
GPIO use on both CPU boards: [docs/pin-budget.md](docs/pin-budget.md).

## Other folders

- `lib/`: symbols and footprints shared by the projects
- `tools/schgen/`: the I/O board schematics are generated from `io_board.py` and `io_lite.py`; `build.sh io-board` or `build.sh io-lite` regenerates one, converts it to KiCad 10 format and checks every pin against the description. Edit the script, not the schematic, until this note is removed
- `case/`: enclosure
- `docs/`: specs, the LCSC sourcing brief, datasheets

## Target envelope

Case about 105 mm wide, 110 mm tall, 60 mm deep. No PCB may exceed 100 mm in either direction.
