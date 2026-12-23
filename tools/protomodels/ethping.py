"""Reference model of an ARP and ICMP echo responder (a station a PC can ping).

Written from the specifications, not from ``firmware/eth_ping.loom``:

- RFC 826 (ARP), "Packet format": ar$hrd (16 bit), ar$pro (16), ar$hln (8),
  ar$pln (8), ar$op (16), ar$sha, ar$spa, ar$tha, ar$tpa; ares_op$REQUEST = 1,
  ares_op$REPLY = 2, ares_hrd$Ethernet = 1. "Packet Reception": if the
  station is the target and the opcode is a request, swap the hardware and
  protocol fields, put the local addresses in the sender fields, set the
  opcode to reply and send to the (new) target hardware address.
- IANA "IEEE 802 Numbers", EtherTypes (last updated 2024-11-03): 0x0800
  IPv4, 0x0806 ARP (both with reference RFC 9542). RFC 826 names the type
  ether_type$ADDRESS_RESOLUTION without a number.
- RFC 791 section 3.1: the header layout (Version and IHL, TOS, Total Length;
  Identification, Flags, Fragment Offset; TTL, Protocol, Header Checksum;
  Source; Destination), IHL in 32-bit words with 5 the minimum, MF the third
  flag bit, the checksum "the 16 bit one's complement of the one's complement
  sum of all 16 bit words in the header"; section 1.4: a datagram whose
  header checksum fails is discarded.
- RFC 792, Echo or Echo Reply Message: type 8 echo, 0 reply, code 0; the
  checksum covers the ICMP message from the type; to form the reply "the
  source and destination addresses are simply reversed, the type code
  changed to 0, and the checksum recomputed"; ICMP is IP protocol 1.
- RFC 1071 section 1 (sum, complement, verify to all ones) and 2(B) (the
  sum may be computed in either byte order).
- RFC 1624 section 3, Eqn. 3: HC' = ~(~HC + ~m + m'), which gives +0 where
  RFC 1141's Eqn. 2 gives -0 (section 3 and the example of section 4).

Two facts the responder relies on, both checked here on every reply:
swapping the source and destination IP addresses permutes 16-bit words of
the header, so its one's complement sum and checksum do not change (RFC
1071 2(A)); and the ICMP checksum after the 8 -> 0 type change is Eqn. 3
with m = 0x0800 (type 8, code 0, network order), m' = 0x0000, which equals
the full RFC 1071 sum of the reply (``respond`` asserts both).

Policy (the station's own choices, documented in the firmware's header):
a frame is answered only if its FCS is good, it is 64 to maxb bytes (512 by default) with
the FCS, and its destination is the station's MAC or broadcast. ARP: hrd 1,
pro 0x0800, hln 6, pln 4, op 1, tpa the station's IP. IPv4: version 4 with
IHL 5 (options are not handled: dropped), not a fragment (MF clear, offset
0), protocol 1, destination the station's IP, 28 <= Total Length and the
datagram inside the frame, header checksum good; ICMP type 8 code 0. The
ICMP checksum of the request is not verified: the incremental update keeps
a wrong one wrong, so the pinging host discards such a reply. The reply is
the received frame less its FCS, as long as the request (padding kept).
"""

from __future__ import annotations

import zlib

ETH_IPV4 = 0x0800              # IANA EtherTypes
ETH_ARP = 0x0806
ARP_HRD_ETHERNET = 1           # RFC 826
ARP_REQUEST, ARP_REPLY = 1, 2  # RFC 826
IP_PROTO_ICMP = 1              # RFC 792
ICMP_ECHO, ICMP_ECHO_REPLY = 8, 0
BROADCAST = b"\xff" * 6
MINB, MAXB = 64, 512           # with the FCS; MAXB is eth_echo's buffer (the default)

ANSWER_NONE, ANSWER_ARP, ANSWER_ECHO = 0, 1, 2


def ones_sum(data: bytes) -> int:
    """RFC 1071: the one's complement sum of 16-bit big-endian words, an odd
    last octet padded with zero, end-around carries folded."""
    if len(data) % 2:
        data += b"\0"
    s = 0
    for i in range(0, len(data), 2):
        s += data[i] << 8 | data[i + 1]
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s


def checksum(data: bytes) -> int:
    """RFC 1071: the complement of the sum (computed with the field zero)."""
    return ~ones_sum(data) & 0xFFFF


def eqn3(hc: int, m: int, m2: int) -> int:
    """RFC 1624 Eqn. 3: HC' = ~(~HC + ~m + m'), one's complement additions."""
    s = (~hc & 0xFFFF) + (~m & 0xFFFF) + m2
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def fcs(body: bytes) -> bytes:
    """802.3 FCS as sent: CRC-32 of the frame, low byte first (zlib)."""
    return zlib.crc32(body).to_bytes(4, "little")


def with_fcs(body: bytes) -> bytes:
    """Pad to 60 bytes (802.3's minimum before the FCS) and add the FCS."""
    body = bytes(body) + b"\0" * max(0, 60 - len(body))
    return body + fcs(body)


# ------------------------------------------------------------ frame builders
def arp_request(sha: bytes, spa: bytes, tpa: bytes, dst: bytes = BROADCAST,
                op: int = ARP_REQUEST) -> bytes:
    """An ARP packet in an Ethernet frame (RFC 826 layout), no FCS."""
    return (dst + sha + ETH_ARP.to_bytes(2, "big")
            + ARP_HRD_ETHERNET.to_bytes(2, "big") + ETH_IPV4.to_bytes(2, "big")
            + bytes([6, 4]) + op.to_bytes(2, "big")
            + sha + spa + b"\0" * 6 + tpa)


def ipv4(src: bytes, dst: bytes, payload: bytes, proto: int = IP_PROTO_ICMP,
         ident: int = 0x1C46, ttl: int = 64, flags_frag: int = 0x4000) -> bytes:
    """An IPv4 datagram with a 20-byte header (RFC 791 3.1), DF set by default."""
    h = bytearray(bytes([0x45, 0]) + (20 + len(payload)).to_bytes(2, "big")
                  + ident.to_bytes(2, "big") + flags_frag.to_bytes(2, "big")
                  + bytes([ttl, proto, 0, 0]) + src + dst)
    h[10:12] = checksum(bytes(h)).to_bytes(2, "big")
    return bytes(h) + payload


def icmp_echo(ident: int, seq: int, data: bytes, typ: int = ICMP_ECHO) -> bytes:
    """An ICMP echo message (RFC 792) with its checksum."""
    m = bytearray(bytes([typ, 0, 0, 0]) + ident.to_bytes(2, "big")
                  + seq.to_bytes(2, "big") + data)
    m[2:4] = checksum(bytes(m)).to_bytes(2, "big")
    return bytes(m)


def ping(dst_mac: bytes, src_mac: bytes, src_ip: bytes, dst_ip: bytes,
         ident: int, seq: int, data: bytes, **ip) -> bytes:
    """An Ethernet frame carrying an ICMP echo request, no FCS."""
    return (dst_mac + src_mac + ETH_IPV4.to_bytes(2, "big")
            + ipv4(src_ip, dst_ip, icmp_echo(ident, seq, data), **ip))


# ------------------------------------------------------------ the responder
def respond(frame: bytes, mac: bytes, ip: bytes,
            maxb: int = MAXB) -> tuple[int, bytes | None]:
    """``frame`` as received, the FCS included. Returns (answer, reply):
    the reply is the frame to send without its FCS, or None. ``maxb``: the
    longest frame the station keeps, the FCS included."""
    n = len(frame)
    if not MINB <= n <= maxb or fcs(frame[:-4]) != frame[-4:]:
        return ANSWER_NONE, None
    f = bytearray(frame[:-4])
    if f[0:6] != mac and f[0:6] != BROADCAST:
        return ANSWER_NONE, None
    etype = int.from_bytes(f[12:14], "big")
    if etype == ETH_ARP:
        a = f[14:42]
        if (a[0:8] != bytes.fromhex("0001080006040001") or a[24:28] != ip):
            return ANSWER_NONE, None
        sha, spa = bytes(a[8:14]), bytes(a[14:18])
        f[0:6], f[6:12] = sha, mac                         # to the requester
        f[20:22] = ARP_REPLY.to_bytes(2, "big")
        f[22:28], f[28:32] = mac, ip                       # local in the sender fields
        f[32:38], f[38:42] = sha, spa                      # the old sender is the target
        return ANSWER_ARP, bytes(f)
    if etype != ETH_IPV4:
        return ANSWER_NONE, None
    h = bytes(f[14:34])
    tl = int.from_bytes(h[2:4], "big")
    if (h[0] != 0x45 or int.from_bytes(h[6:8], "big") & 0x3FFF
            or h[9] != IP_PROTO_ICMP or h[16:20] != ip
            or not 28 <= tl <= len(f) - 14 or ones_sum(h) != 0xFFFF
            or f[34:36] != bytes([ICMP_ECHO, 0])):
        return ANSWER_NONE, None
    src_mac = bytes(f[6:12])
    f[0:6], f[6:12] = src_mac, mac
    f[26:30], f[30:34] = h[16:20], h[12:16]
    f[34] = ICMP_ECHO_REPLY
    hc = int.from_bytes(f[36:38], "big")
    new = eqn3(hc, ICMP_ECHO << 8, ICMP_ECHO_REPLY << 8)
    f[36:38] = new.to_bytes(2, "big")
    # The two statements of the docstring, checked on every reply.
    assert ones_sum(bytes(f[14:34])) == 0xFFFF
    if checksum(bytes(h[:10]) + b"\0\0" + h[12:]) == int.from_bytes(h[10:12], "big") \
            and ones_sum(bytes(frame[34:14 + tl])) == 0xFFFF:
        msg = bytearray(f[34:14 + tl])
        msg[2:4] = b"\0\0"
        assert checksum(bytes(msg)) == new
    return ANSWER_ECHO, bytes(f)
