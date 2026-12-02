# Todo

- Figure out ssd biggest users
- `roles/configure_audio_receiver/files/firewalld/audio-receiver.xml`: opens `32768-60999` on both TCP and UDP, the whole ephemeral range. Probably AirPlay's RTP/timing ports; check which ones the receiver actually listens on (`ss -tulpn`) and narrow it, or pin the receiver to a fixed range.

## Bugs found in the 2026-11-24 role audit

The rest were fixed on 2026-11-24.

- `roles/configure_rsync_backup_target/tasks/main.yml:5`: `backup_svc ALL=(ALL) NOPASSWD: /usr/bin/btrfs` is effectively root. Narrow it to the subcommands the backup uses. Needs the backup script on the source machine (not in this repo) to see which `btrfs` subcommands it runs.

## Tasks that run every time but hide it with `changed_when: false`

They don't show in `scripts/plan`, but they change the host on every run.

- `roles/configure_reverse_proxy/tasks/02-configure-nginx.yml:49`: "Download css" pipes `curl | bash` from zysystem.css on every run. Download the release asset with `ansible.builtin.get_url` (checksum or `force: false`), or pin a version and unarchive with `creates`.
- `roles/configure_reverse_proxy/tasks/02-configure-nginx.yml:57`: "Fix perms" recursively chmods `/usr/share/nginx/html/`, probably only to tidy up after the css download. Drop it once the download sets its own `mode`, then check rproxy reports `changed=0`.
