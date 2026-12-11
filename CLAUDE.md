# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Homelab Ansible playbooks. Single author, single inventory, run from a workstation.

## Commands

Tooling lives in the uv venv (`.venv/`); `ansible-lint` is not on the system PATH.

```bash
uv sync                                    # install python deps (ansible, ansible-lint, ansible-taste, bitwarden-sdk)
ansible-galaxy collection install --requirements-file collections/requirements.yml --upgrade
$(./scripts/loadcreds)                     # export BWS_ACCESS_TOKEN for bitwarden secret lookups

.venv/bin/ansible-lint roles/<role_name> build_<host>.yml   # lint only the roles/playbooks you touched
.venv/bin/ansible-taste                    # style checker, run on the whole repo, also run in CI

ansible-playbook build_<host>.yml -i inventory/main.yml
ansible-playbook build_<host>.yml -i inventory/main.yml --extra-vars "skip_onboard=true"  # skip meta_onboard roles
./scripts/plan [build_<host>.yml ...]     # drift check: --check --diff on the builds, changed=0 means converged
```

There are no tests; ansible-lint (`strict: true`, see `.ansible-lint`) and ansible-taste are the checks. After changes, run ansible-taste on the whole repo and ansible-lint on only the new/changed roles and playbooks. Never run ansible-lint on the whole repo, it's slow and the user does that themselves. `*.tmp.yml` files are excluded from lint and are scratch.

CI (`.github/workflows/`) also runs these audit scripts, run the relevant one when touching that area:

```bash
uv run scripts/audit/audit_compose.py          # every compose stack is in some host's docker_compose_paths
uv run scripts/audit/audit_nginx_logging.py    # every nginx vhost logs to vhosts/<name>.access/.error (fail2ban reads them)
uv run scripts/audit/audit_site_monitoring.py  # every rproxy server_name is in some host's configure_telegraf_sites
uv run scripts/audit/audit_injected_facts.py   # facts only via ansible_facts['x'] (inject_facts_as_vars = False)
uv run scripts/audit/audit_check_mode.py       # no task always reports changed (would be permanent drift in scripts/plan)
uv run scripts/audit/audit_proxmoxvms.py      # proxmoxvms group == hosts with proxmox_target_node (else never patched)
```

`./scripts/ci` runs all of CI locally, including the whole-repo ansible-lint. That's the user's tool; don't run it, run the individual checks above.

Ad-hoc commands against hosts: any `{{ }}` in an `-a` argument gets templated by Ansible; wrap it in `{% raw %}…{% endraw %}`.

## Architecture

- **Playbooks are thin**: top-level `build_<host>.yml` targets one inventory host and just lists roles. All logic is in `roles/`. Commented-out roles in a build playbook are intentional toggles (e.g. `create_proxmox_ct`, `create_opnsense_entries` only needed on first build).
- **Typical build order**: `maintenance_gather_facts` → `meta_onboard` (package manager, packages, users, misc, sshd, locale, firewall, motd) → purpose-specific `configure_*` roles → optionally `configure_telegraf`.
- **Facts are not gathered by default** (`gather_facts = False` in `ansible.cfg`); roles that need facts rely on `maintenance_gather_facts` running first. Facts aren't injected as vars, always use `ansible_facts['x']`, never `ansible_x`.
- **Multi-distro**: hosts are a mix of dnf, apt and pacman. Roles branch on package manager / virtualization role, e.g. `configure_packages/vars/{all,baremetal}-{apt,dnf,pacman,common}.yml`.
- **Secrets**: all secrets are `secret_*` vars in `inventory/group_vars/all.yml`, resolved via `bitwarden.secrets.lookup` (needs `BWS_ACCESS_TOKEN`). Never hardcode secrets or domain names; use `homelab_domain_internal` / `homelab_domain_external`.
- **TLS certs**: `configure_certbot` issues them (Cloudflare DNS-01) into `/etc/letsencrypt/live/<name>/`; a host lists `configure_certbot_certs` and the services to reload in `configure_certbot_reload_services`. PVE hosts use Proxmox's built-in ACME instead.
- **Containers**: dockerised services (e.g. headscale) drop a `docker-compose.yml` into `/opt/<name>` and run it via a custom systemd unit in the role's `files/`.
  - The unit runs `docker compose up -d` on start, so a reboot picks up new images. Never rely on `restart: always` alone, containers would stay on their old image forever.
  - Add a `Restart <name>` handler and notify it from the compose file and any config file tasks.
  - Add the `/opt/<name>` path to `docker_compose_paths` in the host's `host_vars`, otherwise `maintenance_update_packages` never pulls its images.
- Remote user is `ansible_svc`; `become: true` is set at play level.

## Naming

Roles: `configure_` (install+configure a thing), `create_` (new VM/CT/DNS entry), `remove_`/`uninstall_`, `maintenance_` (no changes beyond patching), `meta_` (only includes other roles).
Playbooks: `build_` (build a host), `configure_` (apply a role to some hosts), `audit_` (read state), `maintenance_`, `adhoc_` (throwaway/reference).

Prefix registered vars with the role name (e.g. `configure_firewall_pve_status`).

## Style rules (from README)

- Every `changed_when`, `failed_when: false`, `ignore_errors`, and lint skip needs a trailing comment explaining why.
- Don't add `become: true` on tasks when the play already has it; don't add `owner: root`/`group: root` redundantly with `become_user: root`.
- `ansible.builtin.command`: use `argv` and `creates`/`removes`.
- Mark deliberate shortcuts with a `# ponytail:` comment.
- Roles must run cleanly in `--check` and report `changed=0` on a converged host, `scripts/plan` treats any change as drift:
  - Read-only `command`/`shell` (version checks, lookups) gets `check_mode: false` + `changed_when: false`.
  - Never `changed_when: true` on a task that runs every time; detect the real change (`creates`/`removes`, output match, version compare). For tools with a dry run, run it in check mode, e.g. `uv sync` with `--dry-run` when `ansible_check_mode` (see `roles/configure_qbt_shaper`).
  - No `state: latest` outside `maintenance_*` roles, pending updates would show as drift.
- When replacing something already deployed (a unit, hook, file), add a `# ponytail: one-off cleanup` task that removes the old thing, naming the hosts it must run on before it can be deleted.

## Tracking files

- `README_workarounds.md`: workarounds for someone else's bug or limitation, per role, each with `Why:`, `Check:` (how to tell it can go) and a `Last checked <date>` note when verified. Add an entry when adding a workaround; remove it with the workaround.
- `README_todo.md`: known bugs and todos, as `path:line: problem` with a fix hint.

## Firewalld

- Always open ports via a firewalld service XML file, never `ansible.posix.firewalld` with `port:`.
  - Put the XML in the role's `files/firewalld/<name>.xml`, copy the `firewalld/` dir to `/etc/firewalld/services/`, notify `Reload firewalld`, flush handlers, then enable it with `ansible.posix.firewalld: service: <name>`.
  - Example: `roles/configure_headscale`.
- `configure_firewall` skips Proxmox hosts (no firewalld on PVE).

## OPNsense

- Tag everything created through the OPNsense API (aliases, firewall rules, etc.) with the `Ansible` category, so it's obvious in the UI what's managed. Example: `roles/create_opnsense_entries/tasks/3-alias.yml` (creates the category if missing, tags via `3-alias-tag.yml`).
- The oxlorg modules can't set categories on aliases, so set them through `oxlorg.opnsense.raw`. DHCP reservations and unbound overrides have no categories; they get a date-prefixed description instead, the date of the last real change (the old description is reused when nothing else differs, see `roles/create_opnsense_entries/tasks/2-dns.yml`).
