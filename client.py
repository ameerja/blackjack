import socket
import struct
from protocol import *

UDP_PORT = 13122

PLAYER_TURN = 1
DEALER_TURN = 2


def recv_exact(sock, size):
    data = b''
    while len(data) < size:
        part = sock.recv(size - len(data))
        if not part:
            raise ConnectionError
        data += part
    return data


def get_player_choice():
    while True:
        c = input("Choose [H]it or [S]tand: ").strip().lower()
        if c in ("h", "hit"):
            return HIT
        if c in ("s", "stand"):
            return STAND
        print("Invalid choice")


def card_value(rank):
    if rank >= 10:
        return 10
    return rank


def main():
    rounds = int(input("Enter number of rounds: "))

    # -------- UDP: receive offer --------
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    udp.bind(("", UDP_PORT))

    print("Client started, listening for offer requests...")
    data, addr = udp.recvfrom(1024)

    _, _, tcp_port, name = struct.unpack("!IBH32s", data)
    server_name = name.rstrip(b"\x00").decode()
    print(f"Received offer from {addr[0]} ({server_name})")

    # -------- TCP: connect --------
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.connect((addr[0], tcp_port))
    tcp.sendall(build_request_packet(rounds, "client"))

    wins = 0

    # ================= GAME LOOP =================
    for r in range(1, rounds + 1):
        print(f"\n=== Round {r} ===")

        player_cards = []
        dealer_visible = None
        state = PLAYER_TURN

        # -------- Initial Deal --------
        for i in range(3):
            data = recv_exact(tcp, SERVER_PAYLOAD_SIZE)
            _, _, result, rank, suit = struct.unpack("!IBBHB", data)

            if i < 2:
                player_cards.append(rank)
            else:
                dealer_visible = rank

        player_sum = sum(card_value(c) for c in player_cards)
        print(f"Your cards: {player_cards} (sum={player_sum})")
        print(f"Dealer shows: {dealer_visible}")

        # -------- Turns --------
        dealer_hidden_revealed = False

        while True:
            if state == PLAYER_TURN:
                if player_sum > 21:
                    print("You BUST")
                    state = DEALER_TURN
                    continue

                decision = get_player_choice()
                tcp.sendall(build_client_payload(decision))

                if decision == STAND:
                    print("Dealer turn begins.")
                    state = DEALER_TURN
                    continue

                data = recv_exact(tcp, SERVER_PAYLOAD_SIZE)
                _, _, result, rank, suit = struct.unpack("!IBBHB", data)

                if result == ROUND_NOT_OVER:
                    player_cards.append(rank)
                    player_sum = sum(card_value(c) for c in player_cards)
                    print(f"Your cards: {player_cards} (sum={player_sum})")
                    continue

            else:  # DEALER TURN
                data = recv_exact(tcp, SERVER_PAYLOAD_SIZE)
                _, _, result, rank, suit = struct.unpack("!IBBHB", data)

                if result == ROUND_NOT_OVER:
                    if not dealer_hidden_revealed:
                        print(f"Dealer reveals hidden card: {rank}")
                        dealer_hidden_revealed = True
                    else:
                        print(f"Dealer draws: {rank}")
                    continue

                if result == ROUND_WIN:
                    print("Result: YOU WIN")
                    wins += 1
                elif result == ROUND_LOSS:
                    print("Result: YOU LOSE")
                else:
                    print("Result: TIE")
                break

    print(f"\nFinished playing {rounds} rounds, win rate: {wins / rounds:.2f}")
    tcp.close()


if __name__ == "__main__":
    main()
