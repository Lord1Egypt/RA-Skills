# Simulating UNIHIKER K10 firmware with esp32sim

[esp32sim](https://github.com/mikroverk/esp32sim) is a cycle-approximate ESP32-S3 emulator
written in Rust: it boots the **real** firmware images produced by `pio run`, runs the ESP32-S3
mask ROM and the Arduino/LVGL code on top, and renders the SPI display to a PNG. Nothing is
reimplemented as a mock — what you see is what the firmware drew.

Use it to check layout, colours, animation timing, and button handling without plugging in a
board, which makes it a good fit for classroom prep and for iterating on screen code.

## What is simulated, what is not

| Works | Does not work |
| --- | --- |
| Boot, app start, `setup()`/`loop()` | Camera, microphone |
| Display: ILI9341 240×320 over SPI, full LVGL/canvas output | ASR wake words, TTS, built-in AI models (no voice model flash contents) |
| Buttons A and B (through the I2C expander, independently) | RGB LED strip beyond the modelled GPIO writes |
| AHT20 temp/humidity (0x38), LTR303ALS light (0x29), SC7A20H accel/gesture (0x19) | Wi-Fi-dependent behaviour, OTA in detail |
| `millis()`, timers, I2C, SPI, UART/`printf` | Real-world electrical edge cases |
| Scripted host input (`press`, `gpio`, `stop`), injected sensor readings | Timing of real sensor conversion / I2C bus errors |

Library initialisation for missing devices prints `not found` and continues, so code that
touches several peripherals still reaches the drawing calls. Expect ASR/TTS/face-recognition
projects to verify only their UI in the simulator.

## Prerequisites

- Rust (`cargo`) — Windows also needs the MSVC build tools because cargo links with `link.exe`.
  In China, install Rust through <https://rsproxy.cn>.
- `python3` (or `python`), `curl`, `tar`, and a working PlatformIO K10 build.
- The K10 mask ROM ELF, already shipped inside PlatformIO:
  `~/.platformio/packages/tool-esp-rom-elfs/esp32s3_rev0_rom.elf`. Nothing to download.

There is no official Windows binary; building locally is the supported path (about 4 minutes,
~150 MB in `target/`). The upstream release binaries are macOS/Linux only.

## One-time setup

```bash
bash scripts/k10-sim-setup.sh                  # installs to ~/.k10-esp32sim
bash scripts/k10-sim-setup.sh /opt/esp32sim    # custom location
```

The script downloads the source, drops in the K10 board model
(`references/esp32sim/unihiker_k10.rs`), applies three small source edits, and builds.

- Direct GitHub access is often very slow from CN networks; the script tries `ghfast.top` and
  `gh-proxy.com` mirrors first and falls back to `github.com`. Force one path with
  `K10_SIM_MIRROR=direct`.
- It also points cargo at the `rsproxy.cn` crates mirror unless `.cargo/config.toml` already
  exists. `K10_SIM_CRATES_MIRROR=off` disables that.
- Re-running is safe: an existing source tree is reused and every patch is idempotent.

## Running firmware

```bash
cd my-k10-project && pio run                  # 1. build, as usual
bash /path/to/skill/scripts/k10-sim.sh . 3.0  # 2. run 3 emulated seconds, save one PNG
```

Or verify the setup end to end with the bundled probe project:

```bash
bash scripts/k10-sim.sh --demo     # builds examples/smiley, writes 3 frames to its sim/
```

`k10-sim.sh` finds `.pio/build/*/firmware.bin` automatically, passes the K10 memory geometry
(16 MB flash, 8 MB PSRAM), and saves the final frame to `sim/sim-<seconds>s.png`. Options:
`--out PNG`, `--script FILE`, `--env NAME`, `--console uart0|usb|both|none`, `--show-console`
(print the whole firmware console instead of just the verdict), plus the sensor options below.
Environment overrides: `ESP32SIM`, `ESP32SIM_ROM`, and the `K10_SIM_*` sensor variables.

**Always pass `--env` when the project has more than one environment.** The auto-discovery
takes the first `.pio/build/*/firmware.bin` in shell glob order, and `unihiker-sim/` sorts
before `unihiker/` (`-` is 0x2D, `/` is 0x2F). A project that keeps a demo or preview
environment alongside the real one therefore runs the demo firmware by default, and every
rebuild looks like it had no effect:

```bash
bash scripts/k10-sim.sh . 4.0 --env unihiker        # real firmware
bash scripts/k10-sim.sh . 4.0 --env unihiker-sim    # demo data, layout only
```

Keep the two split at the source level (`-DK10_DASH_DEMO_DATA`) rather than at build time only,
so the demo env cannot drift from the real one. The demo env is what you look at for layout; the
real env now has register-level sensor models, so its readings come from the values injected
below rather than `--`.

## Injecting sensor readings

Sensors are static for a run: the CLI writes `K10_SIM_*` variables that the board model reads
when it builds its I2C devices. Values are available from the first instruction and survive a
SoC reset.

```bash
bash scripts/k10-sim.sh . 4.0 --env unihiker \
  --light 3000 --temp 31.5 --humidity 72 --tilt left --out sim/room.png
```

| Flag | Default | What firmware sees |
| --- | --- | --- |
| `--light N` | 500 lux | `k10.readALS()` ≈ N (CH0 = round(N / 1.7743), CH1 = 0) |
| `--temp C` | 25 °C | `AHT20.getData(AHT20::eAHT20TempC)` / `eAHT20TempF` |
| `--humidity PCT` | 50 %RH | `AHT20.getData(AHT20::eAHT20HumiRH)` |
| `--tilt NAME` | none | SC7A20H gesture at 0x35; `none`/`left`/`right`/`forward`/`back`/`up`/`down` |
| `--shake` | off | one `0x01` gesture pulse; overrides `--tilt` |
| `--accel X,Y,Z` | tilt vector | raw 12-bit signed counts, overrides the vector implied by `--tilt` |
| `--sensors FILE` | — | `KEY=VALUE` lines (`light`, `temp`, `humidity`, `tilt`, `shake`, `accel`), `#` comments allowed |

`examples/sensor-probe` prints all nine values (temp, humidity, lux, X/Y/Z, and the three
gestures) on the panel. Build it once and compare two runs to see the injection take effect:

```bash
cd examples/sensor-probe && pio run
bash ../../scripts/k10-sim.sh . 3.0 --env unihiker --out sim/base.png
bash ../../scripts/k10-sim.sh . 3.0 --env unihiker --light 3000 --temp 31.5 --humidity 72 \
  --tilt left --out sim/injected.png
```

Gesture bits match what `UNIHIKER_K10::isGesture()` checks: left `0x41`, right `0x42`,
forward `0x44`, back `0x48`, screen-up `0x60`, screen-down `0x50`, shake `0x01`. The accel
vector follows the tilt (left `-1024` on X, right `+1024`, forward `-1024` on Y, back `+1024`,
up/down ±1024 on Z); `--accel` replaces it. CLI flags override values from `--sensors`, and
both override any `K10_SIM_*` already in the environment. Register-level details: the K10
library writes `0x80=0x01`/`0x85=0x03` then reads four bytes from `0x88` on the LTR303; it
triggers AHT20 with `0xAC 0x33 0x00` and reads seven bytes including CRC; it gates SC7A20H
data on status `0x27` low nibble `0x0f` and reads six bytes from `0xa8`.

To drive button and GPIO input, write a script file and pass `--script`:

```text
1.2 press btnA 200     # hold A for 200 ms starting at t = 1.2 s
0.05 gpio 5 1          # drive pad 5 high directly
3.0 stop
```

## Board model facts (hardware behaviour worth remembering)

These are the details that make the firmware behave correctly in the emulator, and they are
also handy when debugging on real hardware.

| Item | Value |
| --- | --- |
| Panel | ILI9341, 240×320, `TFT_eSPI ILI9341_DRIVER` |
| SPI pins | SCLK 12, MOSI 21, CS 14, DC 13 (no MISO) |
| Memory | 16 MB flash, 8 MB PSRAM |
| Buttons | **not on GPIO pads** — I2C GPIO expander **XL9535QF24** at address `0x20` (PCA9555/TCA9555 register map) |

The button finding matters: `digital_read()` in the K10 library addresses the expander, never a
pad. If the expander is absent the read returns all zeros, the firmware concludes that A and B
are held down from the first instruction, and any `if (button->isPressed())` branch fires
immediately. That is why the board model does three things:

1. `input_levels()` reports the two button lines high at reset, so nothing reads as pressed.
2. `gpio_input()` maps a scripted `press btnA` onto the expander's input bits.
3. `i2c_devices()` serves `0x20` with input ports defaulting to `0xff`.

A scripted `press btnA` / `press btnB` now drives only its own expander input bit: KeyA is
port 1 bit 4, KeyB is port 0 bit 2. The old model cleared both ports for either button, which
made `press btnB` look like A and B held together. Debounce timing still needs real hardware.

## Status line

Each run ends with two report lines:

```text
[emu] stop: Halted — core0 10189964 + core1 44848519 insns in 1.9s wall = 28.9 Minsn/s; emulated 3.000s (720000000 cycles)
[emu] k10 tft: 3 RAMWR, 230400 pixels, madctl=0x88 colmod=0x55 inverted=false on=true bbox=Some((0, 0, 239, 319)) top colours [(efbf, bc94), (fe66, 4e44), (3123, 126c), (d9c9, 334), (fd16, 2c8)]; gpio events 258; light=500 lux temp=25.0C humidity=50%RH accel=(0,0,1024) gesture=0x00
```

`RAMWR` counts pushes to the panel, `bbox` is the bounding box of everything written, and
`top colours` gives the dominant RGB565 values — enough to confirm that a redraw really was
partial (a small `bbox` change) rather than a full-screen flash.

## Speed

Roughly 27 M instructions per emulated second on a desktop CPU: three seconds of firmware time
take about two seconds of wall clock. Faster than flashing hardware for pure UI iteration.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `cargo not found` | Install Rust; the setup script adds `~/.cargo/bin` to `PATH` itself |
| `link.exe not found` | Install VS 2022 Build Tools with the C++ workload |
| Download stalls near 20 KB/s | Keep the default mirror order, or set `K10_SIM_MIRROR=direct` if GitHub is fast for you |
| Screen stays black | Firmware ran but wrote nothing — check `Serial`/`printf` output, and that `initScreen()`/`creatCanvas()` were called |
| Buttons act pressed at boot | Something reads the expander before the model answers; confirm the board in use is `unihiker-k10`, not `none` |
| Garbage colours or shifted image | Rotation/`madctl` mismatch — the model already undoes MADCTL, so a shift means the firmware set an orientation the panel does not support |
| Empty PNG but a full report line | `--max-seconds` ended before the first draw; raise it |
| Rebuild changes nothing on screen | Another env's `firmware.bin` was picked — pass `--env NAME`; compare `RAMWR`/pixel counts between runs to prove the image changed |
| `Serial.printf` prints nothing | `Serial` goes to USB CDC: use `--console usb`, or switch the debug line to `printf()` on uart0 |

## CI and clean-up

The emulator is a single executable plus the ROM ELF, so it can be cached between runs
(`~/.k10-esp32sim`). Delete that directory to reclaim ~150 MB; rebuilding takes a few minutes.

Verified on 2026-11 with esp32sim `main`, Rust 1.100, Windows 11 + VS 2022 Build Tools, and a
K10 PlatformIO build (`framework-arduinounihiker`): smiley rendering, 3.2 s blink timing, and
A-button expression switching all matched the source code.
