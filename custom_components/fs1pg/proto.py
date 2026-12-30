import socket
import struct
import time
from dataclasses import dataclass
from typing import TypeAlias

PORT = 9957
Address: TypeAlias = tuple[str, int]

def to_hex_str(b: bytes | bytearray) -> str:
    return "".join([f"{x:02x}" for x in b])

def make_addr(ip: str) -> Address:
    return ip, PORT

@dataclass
class Power:
    status: int
    current_w: float
    total_kwh: float


class Proto:
    _ver: int
    _sndtype: int
    _cmd: int
    _bdytype: int
    _length: bytes
    _lengthi: int
    _seq: bytes
    _seqi: int
    _magic: bytes
    _magici: int
    _md5: bytes
    _mac: bytes
    _pad: bytes
    _rest: bytearray

    def __init__(self) -> None:
        self._ver = 1
        self._seqi = 100
        self._magici = 0x6c5c6c5c
        self._md5 = bytes(32)
        self._mac = bytes(6)
        self._pad = bytes(2)

    def parse(self, b: bytes) -> "Proto":
        self._ver     = b[0] # =1
        self._sndtype = b[1]
        self._cmd     = b[2]
        self._bdytype = b[3]
        self._length  = b[4:8]
        self._seq     = b[8:12]
        self._magic   = b[12:16]
        self._md5     = b[16:48] # =0
        self._mac     = b[48:54]
        self._pad     = b[54:56] # =0

        self._lengthi, = struct.unpack("<I", self._length)
        self._seqi,    = struct.unpack("<I", self._seq)
        self._magici,  = struct.unpack("<I", self._magic)

        self._rest = bytearray(b[56:self._lengthi])

        return self

    def check_magic_and_mac(self) -> bool:
        return self._magici == 0x6c5c6c5c and self._mac != bytes([0] * 6)

    def _common(self, cmd: int, length: int) -> None:
        self._sndtype = 2
        self._cmd = cmd
        self._bdytype = 1
        self._lengthi = length
        self._seqi += 1

    def switch_set(self, value: int) -> "Proto":
        assert 0 <= value <= 1

        self._common(1, 128)

        self._rest = bytearray(72)
        self._rest[8:12]  = struct.pack("<I", 1)
        self._rest[20:24] = struct.pack("<I", value)

        return self

    def connect(self, ssid: str, pwd: str) -> "Proto":
        assert len(ssid) <= 32
        assert len(pwd) <= 32

        self._common(2, 144)

        self._rest = bytearray(88)
        self._rest[0:2]   = struct.pack("<H", 1)
        self._rest[7]     = 1
        self._rest[8:40]  = ssid.encode('utf-8').ljust(32, b'\x00')
        self._rest[40:72] = pwd.encode('utf-8').ljust(32, b'\x00')

        return self

    def query(self) -> "Proto":
        self._common(3, 56)
        self._rest = bytearray(0)
        return self

    def find(self) -> "Proto":
        self._common(9, 56)
        self._rest = bytearray(0)
        return self

    def pack(self) -> bytearray:
        self._length = struct.pack("<I", self._lengthi)
        self._seq = struct.pack("<I", self._seqi)
        self._magic = struct.pack("<I", self._magici)

        b = bytearray(56)

        b[0]     = self._ver
        b[1]     = self._sndtype
        b[2]     = self._cmd
        b[3]     = self._bdytype
        b[4:8]   = self._length
        b[8:12]  = self._seq
        b[12:16] = self._magic
        b[16:48] = self._md5
        b[48:54] = self._mac
        b[54:56] = self._pad

        return b + self._rest

    def power(self) -> Power:
        status, = struct.unpack("<I", self._rest[0:4])
        _i1, total_raw, current_raw = struct.unpack("<IQI", self._rest[884:])

        return Power(
            status = status,
            current_w = current_raw / 1000.0,
            total_kwh = round(total_raw / 3600000000.0, 6),
        )

    def __repr__(self) -> str:
        mac = to_hex_str(self._mac)
        rest = to_hex_str(self._rest)
        return f"sndtype={self._sndtype}, cmd={self._cmd}, bdytype={self._bdytype}, len={self._lengthi}, seq={self._seqi}, magic={hex(self._magici)}, mac={mac}, rest={rest}"


def discover() -> set[Address]:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('', PORT))

    sock.settimeout(0.5)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.sendto(Proto().find().pack(), ("255.255.255.255", PORT))

    plugs = set()

    timeout = time.monotonic() + 6
    while time.monotonic() < timeout:
        try:
            addr: Address
            raw_data, addr = sock.recvfrom(1024)
            if len(raw_data) < 56:
                continue

            data = Proto().parse(raw_data)
            if not data.check_magic_and_mac():
                continue

            if addr in plugs:
                continue

            print(f"plug discovered at {addr}")
            plugs.add(addr)

        except socket.timeout:
            pass

    return plugs

def socket_connect(addr: Address) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect(addr)
    return sock

def communicate_sock(sock: socket.socket, req: Proto) -> Proto:
    raw_req = req.pack()
    sock.send(raw_req)

    raw_resp = sock.recv(1024)
    resp = Proto().parse(raw_resp)

    return resp

def communicate_addr(addr: Address, req: Proto) -> Proto:
    sock = socket_connect(addr)
    return communicate_sock(sock, req)