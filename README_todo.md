# Todo

- Figure out ssd biggest users
- `roles/create_opnsense_entries/tasks/2-dns.yml:14` (and `1-dhcp.yml:15`): the `now()` date in the description changes daily, and the oxlorg modules compare descriptions, so the kg.lan override and the reservation get rewritten on every run after creation day (rproxy's says 2026-11-30). This isn't hidden by `changed_when`, but `audit_check_mode.py` can't see it. Keep the date from creation: read the existing entry and reuse its description, or drop the date like `configure_reverse_proxy`'s `05-opnsense-dns.yml`.

## Bugs found in the 2026-11-24 role audit

The rest were fixed on 2026-11-24.

- `roles/configure_rsync_backup_target/tasks/main.yml:5`: `backup_svc ALL=(ALL) NOPASSWD: /usr/bin/btrfs` is effectively root. Narrow it to the subcommands the backup uses. Needs the backup script on the source machine (not in this repo) to see which `btrfs` subcommands it runs.

## Tasks that run every time but hide it with `changed_when: false`

They don't show in `scripts/plan`, but they change the host on every run.

- `roles/configure_reverse_proxy/tasks/02-configure-nginx.yml:49`: "Download css" pipes `curl | bash` from zysystem.css on every run. Download the release asset with `ansible.builtin.get_url` (checksum or `force: false`), or pin a version and unarchive with `creates`.
- `roles/configure_reverse_proxy/tasks/02-configure-nginx.yml:57`: "Fix perms" recursively chmods `/usr/share/nginx/html/`, probably only to tidy up after the css download. Drop it once the download sets its own `mode`, then check rproxy reports `changed=0`.
- `roles/configure_locale/tasks/main.yml:33`: `tic -x /tmp/ghostty.infocmp` runs every time. Notify a handler from the infocmp copy task instead, or add `creates:` for the compiled entry (e.g. `/usr/share/terminfo/x/xterm-ghostty`, path differs per distro).
