# Todo

headplane host adding method in html?

OIDC?
 - Grafana

nginx on ipv6 uuuh pve

roles/configure_uv/tasks/main.yml:2: global-only install (/opt/uv + /usr/local/bin symlinks) and it deletes /home/kism/.local/bin/uv. Dev machines (e.g. kg-tki-ubu work laptop) want a per-user install instead. Fix: opt-in var (e.g. `configure_uv_user`), when set run the installer as that user with no XDG_BIN_HOME override (lands in ~/.local/bin), skip the removal + symlink + profile.d tasks. Default stays global, configure_pvpn/qbt_shaper/allowlistapp/nginx_maxmind_allowlist/configure_disks rely on /usr/local/bin/uv. Check maintenance_update_packages/tasks/02-uv.yml still self-updates the user install.
