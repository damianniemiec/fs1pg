"""UDP client for the FS1PG smart plug protocol."""
from __future__ import annotations

import socket


class Fs1pgClient:
    """Communicate with one FS1PG device over UDP."""

    _PORT = 9957
    _MESSAGE_ON = (
        "0101010180000000010000005c6c5c6c"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
        "xxxxxxxxxxxx00000000000000000000"
        "01000000000000000000000001000000"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
    )
    _MESSAGE_OFF = (
        "0101010180000000010000005c6c5c6c"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
        "xxxxxxxxxxxx00000000000000000000"
        "01000000000000000000000000000000"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
    )
    _MESSAGE_INFO = (
        "0101030138000000010000005c6c5c6c"
        "00000000000000000000000000000000"
        "00000000000000000000000000000000"
        "xxxxxxxxxxxx0000"
    )

    def __init__(self, ip: str, mac: str, broadcast: bool = False) -> None:
        self._ip = ip
        self._mac = mac.replace(":", "").replace("-", "")
        self._broadcast = broadcast

    def turn_on(self) -> None:
        """Turn the plug on."""
        self._send(self._MESSAGE_ON)

    def turn_off(self) -> None:
        """Turn the plug off."""
        self._send(self._MESSAGE_OFF)

    def get_status(self) -> bytes:
        """Request and return the current device status frame."""
        message = self._build_message(self._MESSAGE_INFO)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(5)
            sock.sendto(message, (self._ip, self._PORT))
            return sock.recv(2048)

    @staticmethod
    def get_state(data: bytes) -> bool:
        """Decode the switch state from a status frame."""
        return data.hex()[113] == "1"

    @staticmethod
    def read_power(data: bytes) -> tuple[float, float] | None:
        """Decode instantaneous power and the device energy counter."""
        if len(data) != 956:
            return None

        power_bytes = list(data[952:956])
        power = Fs1pgClient._convert_power_bytes(power_bytes) / 1000
        total_power_bytes = list(data[944:952])
        total_power = (
            Fs1pgClient._convert_total_power_bytes(total_power_bytes) / 3600000 / 1000
        )
        return power, total_power

    def _send(self, message_template: str) -> None:
        """Send a command frame without waiting for a response."""
        message = self._build_message(message_template)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            if self._broadcast:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(message, (self._ip, self._PORT))

    def _build_message(self, message_template: str) -> bytearray:
        return bytearray.fromhex(message_template.replace("xxxxxxxxxxxx", self._mac))

    @staticmethod
    def _convert_power_bytes(power_bytes: list[int]) -> int:
        return (
            power_bytes[3] << 24 & 0xFF000000
            | power_bytes[0] & 0xFF
            | power_bytes[1] << 8 & 0xFF00
            | power_bytes[2] << 16 & 0xFF0000
        )

    @staticmethod
    def _convert_total_power_bytes(power_bytes: list[int]) -> int:
        return (
            power_bytes[0] & 0xFF
            | (power_bytes[1] & 0xFF) << 8
            | (power_bytes[2] & 0xFF) << 16
            | (power_bytes[3] & 0xFF) << 24
            | (power_bytes[4] & 0xFF) << 32
            | (power_bytes[5] & 0xFF) << 40
            | (power_bytes[6] & 0xFF) << 48
            | (power_bytes[7] & 0xFF) << 56
        )
