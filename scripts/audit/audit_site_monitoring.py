#!/usr/bin/env -S uv run python
"""Check every reverse proxy site is in some host's configure_telegraf_sites, and nothing monitored is gone.

server_names come from configure_reverse_proxy's sites-available, the monitored hosts from host_vars
(only {{ homelab_domain_external }} gets templated, it's all they use).

Usage: ./scripts/audit/audit_site_monitoring.py
"""

import re
import sys
from pathlib import Path

import yaml
from rich.console import Console

# soft_wrap: long lines stay on one line for grep and CI logs, highlight: only the colours below
console = Console(soft_wrap=True, highlight=False)

REPO = Path(__file__).resolve().parents[2]
SITE_GLOB = "roles/configure_reverse_proxy/files/hosts/*/sites-available/*.conf"


def main() -> int:
    domain = yaml.safe_load((REPO / "inventory/group_vars/all.yml").read_text())["homelab_domain_external"]

    served: dict[str, str] = {}
    for path in sorted(REPO.glob(SITE_GLOB)):
        text = re.sub(r"#[^\n]*", "", path.read_text())
        for names in re.findall(r"server_name\s+([^;]+);", text):
            for name in names.split():
                served.setdefault(name, str(path.relative_to(REPO)))

    monitored: dict[str, str] = {}
    for path in sorted((REPO / "inventory/host_vars").glob("*.yml")):
        for site in (yaml.safe_load(path.read_text()) or {}).get("configure_telegraf_sites", []):
            monitored[re.sub(r"\{\{\s*homelab_domain_external\s*\}\}", domain, site["host"])] = str(path.relative_to(REPO))

    problems = [f"[bold red]UNMONITORED[/] {name} [dim]({src})[/], add it to configure_telegraf_sites" for name, src in sorted(served.items()) if name not in monitored]
    problems += [f"[bold red]STALE[/]       {name} [dim]({src})[/], no rproxy vhost serves it" for name, src in sorted(monitored.items()) if name not in served]

    console.print("\n".join(problems) if problems else f"[green]All good[/], {len(served)} rproxy sites are monitored")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
