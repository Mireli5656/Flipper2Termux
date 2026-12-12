# Flipper2Termux

Flipper Zero–style tools for Android, running in Termux. No root.

This is not a firmware port: a phone cannot run Flipper firmware. Features are
adapted to the hardware a phone actually has. Not affiliated with Flipper Devices.

## Features (v0.1, experimental)

- Read Flipper `.ir` files and send signals with the phone's IR blaster
  (raw, NEC, NECext, Samsung32)
- Talk to a real Flipper Zero over USB OTG (device info, CLI commands)

## Install

Install **Termux** and **Termux:API** from F-Droid, then:

```sh
pkg install git python libusb termux-api
git clone https://github.com/Mireli5656/Flipper2Termux
cd Flipper2Termux
pip install .
```

## Usage

```sh
f2t ir list remote.ir
f2t ir send remote.ir Power
f2t info                        # Flipper connected with an OTG cable
f2t cli "storage list /ext"
```

## Limitations

- IR sending needs a phone with an IR blaster.
- Phones have no Sub-GHz or 125 kHz RFID radio.
- Bluetooth LE is not supported.

## Roadmap

- [x] Project structure and Python CLI
- [ ] USB serial and device info (needs testing on hardware)
- [ ] IR transmit (needs testing on hardware)
- [ ] NFC tag reading
- [ ] Bluetooth LE
- [ ] More IR protocols

## Responsible use

Only control devices you own or have permission to use.

## License

MIT
