#!/usr/bin/env -S uv run python
"""Check the proxmoxvms group matches the hosts that set proxmox_target_node.

MISSING  host_vars sets proxmox_target_node but the host isn't in proxmoxvms,
         so maintenance_update.yml never patches or reboots it
EXTRA    host is in proxmoxvms but has no proxmox_target_node in its host_vars

Usage: ./scripts/audit/audit_proxmoxvms.py
"""

import sys
from pathlib import Path

import yaml
from rich.console import Console

console = Console(soft_wrap=True, highlight=False)

INVENTORY = Path(__file__).resolve().parents[2] / "inventory"


def main() -> int:
    # shortcut: only reads proxmoxvms' direct hosts, add children handling if the group ever nests
    group = set((yaml.safe_load((INVENTORY / "main.yml").read_text())["proxmoxvms"].get("hosts") or {}))
    guests = {p.stem for p in (INVENTORY / "host_vars").glob("*.yml") if "proxmox_target_node" in (yaml.safe_load(p.read_text()) or {})}
    problems = 0

    for host in sorted(guests - group):
        console.print(f"[bold red]MISSING[/]  {host:10} [dim]add to[/] [cyan]proxmoxvms[/] [dim]in inventory/main.yml[/]")
        problems += 1
    for host in sorted(group - guests):
        console.print(f"[bold red]EXTRA[/]    {host:10} [dim]in proxmoxvms but no proxmox_target_node in[/] [cyan]inventory/host_vars/{host}.yml[/]")
        problems += 1

    if not problems:
        console.print(f"[green]All good[/], proxmoxvms matches the {len(group)} hosts with proxmox_target_node")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
