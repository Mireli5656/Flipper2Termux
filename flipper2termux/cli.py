import argparse
import os
import subprocess
import sys

from . import ir, nfc, usb


def main():
    try:
        command = os.environ.pop("F2T_COMMAND", None)
        if command is not None:  # relaunched by termux-usb with an open device
            usb.session(int(sys.argv[-1]), command)
        else:
            run(sys.argv[1:])
    except (OSError, RuntimeError, ValueError, KeyError, IndexError,
            subprocess.SubprocessError) as error:
        sys.exit(f"error: {error}")


def run(argv):
    parser = argparse.ArgumentParser(prog="f2t")
    sub = parser.add_subparsers(dest="action", required=True)
    remote = sub.add_parser("ir", help="work with Flipper .ir files")
    remote.add_argument("mode", choices=["list", "send"])
    remote.add_argument("file")
    remote.add_argument("name", nargs="?")
    sub.add_parser("info", help="show info of a connected Flipper")
    sub.add_parser("cli", help="run a Flipper CLI command").add_argument("command")
    reader = sub.add_parser("nfc", help="read NFC tags (NDEF)")
    reader.add_argument("mode", choices=["read"])
    args = parser.parse_args(argv)

    if args.action == "nfc":
        nfc.read()
    elif args.action == "info":
        usb.run("info device")
    elif args.action == "cli":
        usb.run(args.command)
    else:
        with open(args.file, encoding="utf-8") as handle:
            signals = ir.parse(handle.read())
        if args.mode == "list":
            for signal in signals:
                print(signal["name"], signal.get("protocol", signal.get("type")))
            return
        match = next((s for s in signals if s["name"] == args.name), None)
        if match is None:
            raise ValueError(f"signal not found: {args.name}")
        ir.transmit(match)
