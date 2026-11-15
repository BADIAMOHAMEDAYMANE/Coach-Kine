"""Contrôle d'une vidéo reçue (contrat C1) : MP4 ou MOV, 50 Mo au plus, 60 s au plus.

La durée est lue dans l'en-tête du fichier (boîte « mvhd » des formats MP4 et QuickTime), en mémoire :
ni OpenCV ni fichier temporaire. L'IA refait ses propres contrôles au moment de l'analyse (contrat C4).
"""

import struct
from collections.abc import Iterator
from pathlib import PurePath
from typing import BinaryIO

from coach_contracts.conventions import ACCEPTED_VIDEO_EXTENSIONS, MAX_VIDEO_MB, MAX_VIDEO_SECONDS

MAX_BYTES = MAX_VIDEO_MB * 1024 * 1024
CONTENT_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime"}
_CHUNK = 1024 * 1024
_UNKNOWN_DURATIONS = (0, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF)


def video_extension(filename: str | None) -> str | None:
    """Extension en minuscules si elle est acceptée (.mp4, .mov), sinon None."""
    extension = PurePath(filename or "").suffix.lower()
    return extension if extension in ACCEPTED_VIDEO_EXTENSIONS else None


def read_at_most(stream: BinaryIO, max_bytes: int) -> bytes | None:
    """Lit le fichier par morceaux ; None dès qu'il dépasse max_bytes (sans tout charger)."""
    chunks, total = [], 0
    while chunk := stream.read(_CHUNK):
        total += len(chunk)
        if total > max_bytes:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def is_too_long(duration_s: float) -> bool:
    # Même arrondi que le contrôle de l'IA (ai/core/analyze.py)
    return round(duration_s, 1) > MAX_VIDEO_SECONDS


def mp4_duration_s(data: bytes) -> float | None:
    """Durée en secondes lue dans moov/mvhd ; None si le fichier n'est pas un MP4 ou MOV lisible."""
    for kind, start, end in _boxes(data, 0, len(data)):
        if kind == b"moov":
            for sub_kind, sub_start, sub_end in _boxes(data, start, end):
                if sub_kind == b"mvhd":
                    return _mvhd_duration(data, sub_start, sub_end)
    return None


def _boxes(data: bytes, start: int, end: int) -> Iterator[tuple[bytes, int, int]]:
    """Boîtes ISO BMFF / QuickTime entre start et end : (type, début du contenu, fin de la boîte)."""
    position = start
    while position + 8 <= end:
        size, kind = struct.unpack_from(">I4s", data, position)
        header = 8
        if size == 1:  # taille sur 64 bits
            if position + 16 > end:
                return
            size = struct.unpack_from(">Q", data, position + 8)[0]
            header = 16
        elif size == 0:  # jusqu'à la fin du fichier
            size = end - position
        if size < header or position + size > end:
            return
        yield kind, position + header, position + size
        position += size


def _mvhd_duration(data: bytes, start: int, end: int) -> float | None:
    if start >= end:
        return None
    # version 0 : dates sur 4 octets, durée sur 4 ; version 1 : dates sur 8 octets, durée sur 8
    layout, offset = (">IQ", start + 4 + 16) if data[start] == 1 else (">II", start + 4 + 8)
    if offset + struct.calcsize(layout) > end:
        return None
    timescale, duration = struct.unpack_from(layout, data, offset)
    if timescale == 0 or duration in _UNKNOWN_DURATIONS:
        return None
    return duration / timescale
