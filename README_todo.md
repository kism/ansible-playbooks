# Todo

- `roles/configure_audio_receiver/files/firewalld/audio-receiver.xml`: opens `32768-60999` on both TCP and UDP, the whole ephemeral range. Probably AirPlay's RTP/timing ports; check which ones the receiver actually listens on (`ss -tulpn`) and narrow it, or pin the receiver to a fixed range.

## Bugs found in the 2026-11-24 role audit

The rest were fixed on 2026-11-24.

- `roles/configure_rsync_backup_target/tasks/main.yml:5`: `backup_svc ALL=(ALL) NOPASSWD: /usr/bin/btrfs` is effectively root. Narrow it to the subcommands the backup uses. Needs the backup script on the source machine (not in this repo) to see which `btrfs` subcommands it runs.
