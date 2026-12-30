"""TCP client for the FS1PG smart plug protocol."""
from __future__ import annotations

import socket
import struct
import threading

from .proto import Power, Proto, communicate_sock, make_addr


class Fs1pgClient:
    """Communicate with one FS1PG device over TCP."""

    _TIMEOUT = 5.0

    def __init__(self, ip: str, mac: str, broadcast: bool = False) -> None:
        self._addr = make_addr(ip)
        self._proto = Proto()
        self._lock = threading.Lock()

    def turn_on(self) -> None:
        """Turn the plug on."""
        with self._lock:
            self._send(self._proto.switch_set(1))

    def turn_off(self) -> None:
        """Turn the plug off."""
        with self._lock:
            self._send(self._proto.switch_set(0))

    def get_status(self) -> Power:
        """Request and return the current device state and power readings."""
        with self._lock:
            resp = self._send(self._proto.query())
        try:
            return resp.power()
        except struct.error as err:
            raise ValueError(f"Invalid status frame: {err}") from err

    def _send(self, req: Proto) -> Proto:
        with socket.create_connection(self._addr, timeout=self._TIMEOUT) as sock:
            try:
                return communicate_sock(sock, req)
            except (struct.error, IndexError) as err:
                raise ValueError(f"Invalid response frame: {err}") from err
