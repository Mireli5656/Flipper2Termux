"""Parse Flipper .ir files and send them through the phone's IR blaster."""
import subprocess

# header mark, header space, bit mark, zero space, one space (microseconds)
TIMINGS = {
    "NEC": (9000, 4500, 560, 560, 1690),
    "NECext": (9000, 4500, 560, 560, 1690),
    "Samsung32": (4500, 4500, 550, 550, 1650),
}


def parse(text):
    signals = []
    for line in text.splitlines():
        key, separator, value = line.partition(":")
        if not separator or line.startswith("#"):
            continue
        key, value = key.strip(), value.strip()
        if key == "name":
            signals.append({"name": value})
        elif signals:
            signals[-1][key] = value
    return signals


def encode(signal):
    """Return (carrier frequency in Hz, on/off pattern in microseconds)."""
    if signal.get("type") == "raw":
        return int(signal["frequency"]), [int(x) for x in signal["data"].split()]
    protocol = signal.get("protocol")
    if protocol not in TIMINGS:
        raise ValueError(f"unsupported protocol: {protocol}")
    address = bytes.fromhex(signal["address"])
    command = bytes.fromhex(signal["command"])
    a, c = address[0], command[0]
    if protocol == "NEC":
        payload = [a, a ^ 0xFF, c, c ^ 0xFF]
    elif protocol == "NECext":
        payload = [a, address[1], c, command[1]]
    else:
        payload = [a, a, c, c ^ 0xFF]
    head_mark, head_space, mark, zero, one = TIMINGS[protocol]
    pattern = [head_mark, head_space]
    for byte in payload:
        for bit in range(8):  # least significant bit first
            pattern += [mark, one if byte >> bit & 1 else zero]
    return 38000, pattern + [mark]


def transmit(signal):
    frequency, pattern = encode(signal)
    subprocess.run(
        ["termux-infrared-transmit", "-f", str(frequency),
         ",".join(map(str, pattern))],
        check=True, timeout=15)
