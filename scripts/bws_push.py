#!/usr/bin/env -S uv run python
"""Create or update a Bitwarden Secrets Manager secret, then print the inventory line to paste.

The value is prompted for without echo, so it never lands in shell history or the process list.
The bws key is named the way audit_bws.py expects: <var>, or <var>_<host> with --host.

Needs a write token, a machine account with write access to the project: prompted for, or BWS_WRITE_TOKEN.
BWS_ACCESS_TOKEN (loadcreds) stays read only, it's what ansible uses.

Usage: ./scripts/bws_push.py secret_foo [--host rproxy] [--project <project id>]
"""

import argparse
import getpass
import json
import os
import subprocess
import sys
from pathlib import Path

from bitwarden_sdk import BitwardenClient
from rich.console import Console

console = Console(stderr=True, soft_wrap=True, highlight=False)
REPO = Path(__file__).resolve().parent.parent


def fail(msg: str) -> int:
    console.print(f"[bold red]{msg}[/]")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("var", help="inventory var name, e.g. secret_foo")
    parser.add_argument("--host", help="host specific secret, goes in inventory/host_vars/<host>.yml")
    parser.add_argument("--project", help="bws project id, only needed when the token can see more than one")
    args = parser.parse_args()

    if not args.var.startswith("secret_"):
        return fail("Secret vars are named secret_*, see CLAUDE.md")
    # Prompted without echo when unset, so the token stays out of shell history
    token = os.environ.get("BWS_WRITE_TOKEN") or getpass.getpass("BWS write token: ").strip()
    if not token:
        return fail("No write token, it needs a machine account with write access")
    key = f"{args.var}_{args.host}" if args.host else args.var

    # The sdk can't list projects without an organisation id, bws can (and project list carries no secret values)
    projects = json.loads(
        subprocess.run(
            ["bws", "project", "list", "-o", "json"], check=True, capture_output=True, text=True, env={**os.environ, "BWS_ACCESS_TOKEN": token}
        ).stdout
    )
    if args.project:
        projects = [p for p in projects if p["id"] == args.project]
    if len(projects) != 1:
        names = ", ".join(f"{p['name']} ({p['id']})" for p in projects) or "none"
        return fail(f"Need exactly one project, pass --project. Visible: {names}")
    project, org = projects[0]["id"], projects[0]["organizationId"]

    client = BitwardenClient()
    client.auth().login_access_token(token)
    existing = [s for s in client.secrets().list(org).data.data if s.key == key]

    value = getpass.getpass(f"Value for {key}: ")
    if not value or value != getpass.getpass("Again: "):
        return fail("Empty, or the two entries didn't match, nothing changed")

    if existing:
        if input(f"{key} already exists ({existing[0].id}), overwrite its value? [y/N] ").strip().lower() != "y":
            return fail("Nothing changed")
        secret = client.secrets().update(org, str(existing[0].id), key, value, None, [project]).data
        console.print(f"[green]Updated[/] {key}")
    else:
        secret = client.secrets().create(org, key, value, None, [project]).data
        console.print(f"[green]Created[/] {key}")

    target = REPO / "inventory" / ("host_vars/" + args.host + ".yml" if args.host else "group_vars/all.yml")
    console.print(f"Paste into [cyan]{target.relative_to(REPO)}[/]:")
    # stdout on its own so it can be piped, everything else is stderr
    print(f"{args.var}: \"{{{{ lookup('bitwarden.secrets.lookup', '{secret.id}') }}}}\"")
    if target.exists() and any(line.startswith(f"{args.var}:") for line in target.read_text().splitlines()):
        console.print(f"[yellow]{args.var} is already in that file, replace the line if the id changed[/]")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit(fail("\nCancelled, nothing changed"))
