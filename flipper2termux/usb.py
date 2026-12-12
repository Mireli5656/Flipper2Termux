"""Talk to a Flipper Zero over USB OTG without root.

termux-usb asks for permission and passes an open file descriptor to a new
process; libusb wraps that descriptor.
"""
import ctypes as C
import json
import os
import shutil
import subprocess
import time

FLIPPER_ID = (0x0483, 0x5740)


def run(command):
    devices = json.loads(
        subprocess.check_output(["termux-usb", "-l"], timeout=15))
    if len(devices) != 1:
        raise RuntimeError("connect exactly one USB device (the Flipper)")
    program = shutil.which("f2t")
    if not program:
        raise RuntimeError("run 'pip install .' first")
    subprocess.run(["termux-usb", "-r", "-e", program, devices[0]],
                   env=dict(os.environ, F2T_COMMAND=command), check=True)


def find_cdc(desc):
    """Return (control iface, data iface, IN endpoint, OUT endpoint)."""
    control = data = ep_in = ep_out = None
    in_data = False
    i = 0
    while i + 1 < len(desc) and desc[i]:
        length, kind = desc[i], desc[i + 1]
        if kind == 4:  # interface descriptor
            if ep_in and ep_out:
                break
            if desc[i + 5] == 0x02 and control is None:
                control = desc[i + 2]
            in_data = desc[i + 5] == 0x0A
            if in_data:
                data = desc[i + 2]
        elif kind == 5 and in_data and desc[i + 3] & 3 == 2:  # bulk endpoint
            if desc[i + 2] & 0x80:
                ep_in = desc[i + 2]
            else:
                ep_out = desc[i + 2]
        i += length
    if None in (control, data, ep_in, ep_out):
        raise RuntimeError("serial interface not found")
    return control, data, ep_in, ep_out


def session(fd, command):
    lib = C.CDLL("libusb-1.0.so")
    lib.libusb_set_option(None, 2)  # NO_DEVICE_DISCOVERY, required on Android
    context, handle = C.c_void_p(), C.c_void_p()
    if lib.libusb_init(C.byref(context)):
        raise RuntimeError("libusb init failed")
    if lib.libusb_wrap_sys_device(context, C.c_ssize_t(fd), C.byref(handle)):
        raise RuntimeError("cannot open USB device")

    def control(request_type, request, value, index, size=0):
        buffer = C.create_string_buffer(size) if size else None
        count = lib.libusb_control_transfer(
            handle, request_type, request, value, index, buffer, size, 1000)
        if count < 0:
            raise RuntimeError(f"USB control transfer failed ({count})")
        return buffer.raw[:count] if buffer else b""

    device = control(0x80, 6, 0x0100, 0, 18)
    found = (int.from_bytes(device[8:10], "little"),
             int.from_bytes(device[10:12], "little"))
    if found != FLIPPER_ID:
        raise RuntimeError("this USB device is not a Flipper Zero")
    ctl, data, ep_in, ep_out = find_cdc(control(0x80, 6, 0x0200, 0, 512))
    lib.libusb_set_auto_detach_kernel_driver(handle, 1)
    for interface in (ctl, data):
        if lib.libusb_claim_interface(handle, interface):
            raise RuntimeError("USB interface is busy")

    def read_prompt(seconds=10):
        output, buffer, count = b"", C.create_string_buffer(512), C.c_int()
        deadline = time.time() + seconds
        while time.time() < deadline:
            lib.libusb_bulk_transfer(
                handle, ep_in, buffer, 512, C.byref(count), 500)
            output += buffer.raw[:count.value]
            if output.rstrip().endswith(b">:"):
                return output
        raise RuntimeError("no reply from Flipper")

    control(0x21, 0x22, 0x03, ctl)  # set DTR/RTS: opens the CLI
    try:
        read_prompt()
        line = C.create_string_buffer(command.encode() + b"\r")
        sent = C.c_int()
        if lib.libusb_bulk_transfer(
                handle, ep_out, line, len(line) - 1, C.byref(sent), 1000):
            raise RuntimeError("write failed")
        reply = read_prompt().decode(errors="replace")
        print(reply.rstrip().removesuffix(">:").strip())
    finally:
        control(0x21, 0x22, 0, ctl)
        lib.libusb_close(handle)
        lib.libusb_exit(context)
