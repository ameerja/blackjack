import struct

MAGIC_COOKIE = 0xabcddcba

OFFER_TYPE = 0x2
REQUEST_TYPE = 0x3
PAYLOAD_TYPE = 0x4

HIT = 1
STAND = 2

ROUND_NOT_OVER = 0
ROUND_TIE = 1
ROUND_LOSS = 2
ROUND_WIN = 3

SERVER_PAYLOAD_SIZE = 9  # 4 + 1 + 1 + 2 + 1


def build_offer_packet(tcp_port: int, server_name: str) -> bytes:
    name = server_name.encode()
    name = name[:32].ljust(32, b"\x00")
    return struct.pack("!IBH32s", MAGIC_COOKIE, OFFER_TYPE, tcp_port, name)


def build_request_packet(rounds: int, client_name: str) -> bytes:
    name = client_name.encode()
    name = name[:32].ljust(32, b"\x00")
    return struct.pack("!IBB32s", MAGIC_COOKIE, REQUEST_TYPE, rounds, name)


def build_client_payload(decision: int) -> bytes:
    text = b"Hittt" if decision == HIT else b"Stand"
    return struct.pack("!IB5s", MAGIC_COOKIE, PAYLOAD_TYPE, text)


def build_server_payload(result: int, rank: int, suit: int = 0) -> bytes:
    return struct.pack("!IBBHB", MAGIC_COOKIE, PAYLOAD_TYPE, result, rank, suit)
