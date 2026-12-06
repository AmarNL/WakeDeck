# WakeDeck

> **Status:** `v0.1.0` — Working Python CLI (stdlib only, no dependencies)

Cross-platform **Wake-on-LAN + TCP host reachability** CLI for managing a multi-machine homelab or workstation fleet.

## Usage

```bash
python src/main.py wake AA:BB:CC:DD:EE:FF --broadcast 10.10.10.255
python src/main.py ping 10.10.10.11 --port 445
python src/main.py status fleet.json
```

## Planned Features

- Send Wake-on-LAN magic packets to saved desktops, Macs, and NAS devices
- Live TCP/ICMP online status indicators
- One-click SSH, RDP, and SMB share launchers
- Import/export device list (JSON / Markdown)
