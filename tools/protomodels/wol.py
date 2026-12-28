"""Reference model of a Wake-on-LAN listener (AMD Magic Packet).

Written from the sources, not from ``firmware/eth_wol.loom``:

- AMD, "Magic Packet Technology", white paper, publication 20213 Rev A
  Amendment/0, November 1995 (read from the copy archived at
  web.archive.org, 2010-06-01). Page 1, "Magic Packet Frame Detection": in
  Magic Packet mode the controller "scans all incoming frames addressed to
  the node"; the frame must meet the LAN's basic requirements (source
  address, destination address, CRC); the destination "may be the receiving
  station's IEEE address or a MULTICAST address which includes the
  BROADCAST address". Page 2 (same section, continued): the sequence is 16
  duplications of the node's IEEE address "with no breaks or
  interruptions", located anywhere within the packet but preceded by a
  synchronization stream of 6 bytes of FFh; the figure shows it after the
  DESTINATION, SOURCE and MISC fields, before MISC and CRC. Page 2, "Silicon
  Implementation": a counter counts the 16 duplications, and is reset when
  the data does not match. Page 3, "Bridges": the 16 duplications are
  "carried in the data portion of the frame"; "Routers": the frame is
  protocol independent.
- Wireshark, ``epan/dissectors/packet-wol.c`` (master, commit a76a5729,
  read 2026-12-28): lines 26-31, the white paper allows the pattern
  anywhere, but in practice ether-wake sends EtherType 0x0842 frames and
  other tools UDP datagrams, both with the payload only the Magic Packet;
  line 92, the smallest packet is 102 bytes; line 109, 16 copies of the
  MAC; lines 117-126, the SecureOn password, 4 or 6 bytes after the 16th
  copy (the 6-byte form is printed as a MAC address, the ether-wake way).
  The UDP ports 7 and 9 of the brief are not in either source (the
  dissector finds UDP by a heuristic, line 323): this model takes any port.

The listener's rules, as this model applies them:

1. The FCS must be good (CRC-32, ``zlib``); a frame with a bad FCS is ignored.
2. The destination address must be the station's MAC or a multicast address
   (bit 0 of its first octet, the I/G bit, set; broadcast is one).
3. The pattern (``sync + mac * 16``, then the password if one is set) is
   searched in the data portion: from octet 14 (after destination, source
   and type/length) to the end of the frame without its four FCS octets.
   The earliest occurrence counts; its offset in the frame is reported.

The password is this model's option (SecureOn is not in AMD's paper): when
set, the 6 bytes must follow the 16th copy at once.
"""

from __future__ import annotations

import zlib
from typing import Optional

from tools.protomodels import ethping as P

SYNC = b"\xff" * 6                  # AMD 20213 p. 2: 6 bytes of FFh
COPIES = 16                         # AMD 20213 p. 2: 16 duplications
DATA_AT = 14                        # destination 6, source 6, type/length 2
ETHERTYPE_WOL = 0x0842              # packet-wol.c line 29
PW_LEN = 6                          # packet-wol.c lines 122-126, the 6-byte form


def pattern(mac: bytes, password: bytes = b"") -> bytes:
    """The magic sequence: sync, 16 copies of the MAC, then the password."""
    assert len(mac) == 6 and len(password) in (0, PW_LEN)
    return SYNC + bytes(mac) * COPIES + bytes(password)


def fcs_ok(frame: bytes) -> bool:
    return len(frame) >= 18 and zlib.crc32(frame[:-4]).to_bytes(4, "little") == frame[-4:]


def addressed(frame: bytes, mac: bytes) -> bool:
    """AMD p. 1: the station's own address, or multicast (broadcast too)."""
    return frame[:6] == bytes(mac) or bool(frame[0] & 1)


def find(frame: bytes, mac: bytes, password: bytes = b"") -> Optional[int]:
    """Offset in ``frame`` (FCS included) of the pattern's first octet when
    the frame wakes the station, else None."""
    if not fcs_ok(frame) or not addressed(frame, mac):
        return None
    at = frame[DATA_AT:-4].find(pattern(mac, password))
    return None if at < 0 else DATA_AT + at


# ------------------------------------------------------------ frame builders
def udp(src_ip: bytes, dst_ip: bytes, sport: int, dport: int, data: bytes) -> bytes:
    """A UDP datagram with its RFC 768 checksum (pseudo-header), in IPv4."""
    length = 8 + len(data)
    pseudo = src_ip + dst_ip + bytes([0, 17]) + length.to_bytes(2, "big")
    hdr = sport.to_bytes(2, "big") + dport.to_bytes(2, "big") + length.to_bytes(2, "big")
    c = P.checksum(pseudo + hdr + b"\0\0" + data + b"\0" * (len(data) & 1)) or 0xFFFF
    return P.ipv4(src_ip, dst_ip, hdr + c.to_bytes(2, "big") + data, proto=17)


def udp_frame(dst: bytes, src: bytes, data: bytes, *, port: int = 9,
              src_ip: bytes = bytes([192, 168, 7, 1]),
              dst_ip: bytes = bytes([192, 168, 7, 255])) -> bytes:
    """An Ethernet frame (FCS included) carrying ``data`` in UDP to ``port``,
    as the subnet-directed broadcast of AMD p. 4 arrives on the last hop."""
    body = dst + src + P.ETH_IPV4.to_bytes(2, "big") + udp(src_ip, dst_ip, 40000, port, data)
    return P.with_fcs(body)


def ether_frame(dst: bytes, src: bytes, data: bytes, ltype: int = ETHERTYPE_WOL) -> bytes:
    """An Ethernet frame (FCS included) of EtherType ``ltype`` (ether-wake's)."""
    return P.with_fcs(dst + src + ltype.to_bytes(2, "big") + data)
