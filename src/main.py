"""WakeDeck — Cross-platform Wake-on-LAN and TCP host reachability CLI."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import socket
import sys
import time
from pathlib import Path


def parse_mac(mac: str) -> bytes:
    cleaned = re.sub(r"[^0-9a-fA-F]", "", mac)
    if len(cleaned) != 12:
        raise ValueError(f"Invalid MAC address: {mac}")
    return bytes.fromhex(cleaned)


def send_wol(mac: str, broadcast: str = "255.255.255.255", port: int = 9) -> None:
    mac_bytes = parse_mac(mac)
    packet = b"\xff" * 6 + mac_bytes * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(packet, (broadcast, port))


def check_tcp(host: str, port: int, timeout: float = 1.5) -> tuple[bool, float]:
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            ms = (time.perf_counter() - start) * 1000
            return True, ms
    except OSError:
        ms = (time.perf_counter() - start) * 1000
        return False, ms


def cmd_wake(args: argparse.Namespace) -> int:
    try:
        send_wol(args.mac, args.broadcast, args.port)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Sent Wake-on-LAN magic packet to {args.mac} via {args.broadcast}:{args.port}")
    return 0


def cmd_ping(args: argparse.Namespace) -> int:
    ok, ms = check_tcp(args.host, args.port, args.timeout)
    status = "ONLINE" if ok else "OFFLINE"
    print(f"{args.host}:{args.port} -> {status} ({ms:.1f} ms)")
    return 0 if ok else 1


def cmd_status(args: argparse.Namespace) -> int:
    cfg = Path(args.config)
    if not cfg.is_file():
        print(f"Error: config not found: {cfg}", file=sys.stderr)
        return 1
    hosts = json.loads(cfg.read_text(encoding="utf-8"))

    def probe(entry: dict[str, object]) -> tuple[str, str, int, bool, float]:
        name = str(entry.get("name", entry["host"]))
        host = str(entry["host"])
        port = int(entry.get("port", 22))
        ok, ms = check_tcp(host, port, args.timeout)
        return name, host, port, ok, ms

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(probe, hosts))

    for name, host, port, ok, ms in results:
        state = "ONLINE " if ok else "OFFLINE"
        print(f"{name:<18} {host}:{port:<6} {state} ({ms:.1f} ms)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wakedeck", description="Wake-on-LAN and host status checker.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_wake = sub.add_parser("wake", help="Send a Wake-on-LAN magic packet")
    p_wake.add_argument("mac", help="Target MAC address (e.g. AA:BB:CC:DD:EE:FF)")
    p_wake.add_argument("--broadcast", default="255.255.255.255")
    p_wake.add_argument("--port", type=int, default=9)
    p_wake.set_defaults(func=cmd_wake)

    p_ping = sub.add_parser("ping", help="Check TCP reachability on a host/port")
    p_ping.add_argument("host", help="Hostname or IP")
    p_ping.add_argument("--port", type=int, default=22)
    p_ping.add_argument("--timeout", type=float, default=1.5)
    p_ping.set_defaults(func=cmd_ping)

    p_stat = sub.add_parser("status", help="Check all hosts in a JSON fleet file")
    p_stat.add_argument("config", help="Path to JSON list of {name, host, port}")
    p_stat.add_argument("--timeout", type=float, default=1.5)
    p_stat.set_defaults(func=cmd_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
