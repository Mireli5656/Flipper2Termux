"""Read NDEF tags with the phone's NFC reader."""
import subprocess


def read():
    print("Hold an NFC tag to the back of the phone...", flush=True)
    subprocess.run(["termux-nfc", "-r", "full"], check=True, timeout=60)
