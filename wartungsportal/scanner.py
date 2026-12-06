"""Virus scan of uploads through clamd (ClamAV's INSTREAM command)."""

import socket
import struct

from . import config

CHUNK = 8192


def is_clean(data: bytes) -> bool:
    with socket.create_connection((config.CLAMD_HOST, config.CLAMD_PORT), timeout=30) as s:
        s.sendall(b"zINSTREAM\0")
        for i in range(0, len(data), CHUNK):
            chunk = data[i : i + CHUNK]
            s.sendall(struct.pack("!I", len(chunk)) + chunk)
        s.sendall(struct.pack("!I", 0))
        reply = s.recv(4096)
    return reply.rstrip(b"\0").endswith(b"OK")
