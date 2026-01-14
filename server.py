import socket
import random
import struct
from protocol import *

UDP_PORT = 13122
BROADCAST = "255.255.255.255"
SERVER_NAME = "BlackjackServer"


def card_value(rank):
    if rank == 1:
        return 1
    if rank >= 10:
        return 10
    return rank


def create_deck():
    deck = []
    for r in range(1, 14):
        for _ in range(4):
            deck.append(r)
    random.shuffle(deck)
    return deck


def main():
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.bind(("", 0))
    tcp.listen()
    tcp_port = tcp.getsockname()[1]

    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

    print(f"[SERVER] Started '{SERVER_NAME}', TCP port {tcp_port}")

    while True:
        udp.sendto(build_offer_packet(tcp_port, SERVER_NAME),
                   (BROADCAST, UDP_PORT))
        tcp.settimeout(1)

        try:
            conn, addr = tcp.accept()
        except socket.timeout:
            continue

        data = conn.recv(1024)
        _, _, rounds, name = struct.unpack("!IBB32s", data)
        client_name = name.rstrip(b"\x00").decode()
        print(f"[SERVER] Client '{client_name}' connected for {rounds} rounds")

        for r in range(1, rounds + 1):
            print(f"\n[SERVER] === Round {r} ===")

            deck = create_deck()
            player = [deck.pop(), deck.pop()]
            dealer = [deck.pop(), deck.pop()]

            print(f"[SERVER] Player cards: {player}")
            print(f"[SERVER] Dealer cards: [{dealer[0]}, HIDDEN]")

            # Initial deal
            for c in player:
                conn.sendall(build_server_payload(ROUND_NOT_OVER, c))
            conn.sendall(build_server_payload(ROUND_NOT_OVER, dealer[0]))

            player_sum = sum(card_value(c) for c in player)

            # Player turn
            while True:
                data = conn.recv(10)
                _, _, decision_bytes = struct.unpack("!IB5s", data)
                decision = decision_bytes.decode()

                if decision == "Hittt":
                    c = deck.pop()
                    player.append(c)
                    player_sum += card_value(c)
                    print(f"[SERVER] Player HIT -> {c} (sum={player_sum})")
                    conn.sendall(build_server_payload(ROUND_NOT_OVER, c))

                    if player_sum > 21:
                        print("[SERVER] Player BUST")
                        conn.sendall(build_server_payload(ROUND_LOSS, 0))
                        break
                else:
                    print("[SERVER] Player STAND")
                    break

            # Dealer turn
            if player_sum <= 21:
                dealer_sum = sum(card_value(c) for c in dealer)
                print(f"[SERVER] Dealer reveals hidden card -> {dealer[1]} (sum={dealer_sum})")

                while dealer_sum < 17:
                    c = deck.pop()
                    dealer.append(c)
                    dealer_sum += card_value(c)
                    print(f"[SERVER] Dealer draws -> {c} (sum={dealer_sum})")
                    conn.sendall(build_server_payload(ROUND_NOT_OVER, c))

                if dealer_sum > 21 or player_sum > dealer_sum:
                    result = ROUND_WIN
                elif dealer_sum > player_sum:
                    result = ROUND_LOSS
                else:
                    result = ROUND_TIE

                print(f"[SERVER] Round result -> {result}")
                conn.sendall(build_server_payload(result, 0))

        conn.close()
        print("[SERVER] Connection closed")


if __name__ == "__main__":
    main()
