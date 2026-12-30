#!/bin/bash
# Prints one line per problem, nothing when the host came back fine. Changes nothing.
# Input is env vars, newline separated:
#   EXPECTED_MOUNTS  "<source> <path>", a source under /mnt/ is an NFS mount on the PVE host
#   COMPOSE_PATHS    compose project directories
#   IGNORED_UNITS    systemd units that are allowed to be failed

# Returns straight away once boot has finished
if [ "$(timeout 300 systemctl is-system-running --wait)" = "starting" ]; then
    echo "boot: still starting, jobs are stuck (systemctl list-jobs)"
fi

# region Mounts
while read -r source path; do
    [ -n "$path" ] || continue
    read -r device fstype < <(findmnt --noheadings --raw --output SOURCE,FSTYPE --mountpoint "$path" | tail -n 1)
    if [ -z "$device" ]; then
        echo "mount: $path is not mounted"
    elif [[ $device == /dev/mapper/pve-root* ]]; then
        echo "mount: $path is the empty folder on the PVE root disk, the CT started before the disk was mounted"
    elif [[ $source == /mnt/* && $fstype != nfs* ]]; then
        echo "mount: $path is $fstype from $device, expected nfs"
    elif ! timeout --kill-after=5 10 ls "$path" >/dev/null 2>&1; then
        echo "mount: $path is mounted but can't be read"
    fi
done <<<"$EXPECTED_MOUNTS"
# endregion

# region Docker
while read -r project; do
    [ -n "$project" ] || continue
    if ! services=$(docker compose --project-directory "$project" config --services 2>/dev/null); then
        echo "docker: can't read the compose project in $project"
        continue
    fi
    states=$(docker compose --project-directory "$project" ps --all --format '{{.Service}} {{.State}} {{.Health}}' 2>/dev/null)
    for service in $services; do
        read -r _ state health < <(grep "^$service " <<<"$states")
        if [ "$state" != "running" ]; then
            echo "docker: $service ($project) is ${state:-missing}"
        elif [ -n "$health" ] && [ "$health" != "healthy" ]; then
            echo "docker: $service ($project) is running but $health"
        fi
    done
done <<<"$COMPOSE_PATHS"

# A container keeps the filesystem it saw at start, compare what it sees with the host through /proc
# so the image doesn't need any tools
if [ -n "$EXPECTED_MOUNTS" ] && command -v docker >/dev/null; then
    for container in $(docker ps --quiet); do
        read -r pid name < <(docker inspect --format '{{.State.Pid}} {{.Name}}' "$container")
        while IFS='|' read -r bind dest; do
            while read -r _ path; do
                [[ -n $path && $bind/ == "$path"/* ]] || continue
                host_dev=$(timeout 10 stat --format %d "$bind" 2>/dev/null)
                container_dev=$(timeout 10 stat --format %d "/proc/$pid/root$dest" 2>/dev/null)
                if [ -z "$host_dev" ] || [ "$host_dev" != "$container_dev" ]; then
                    echo "docker: ${name#/} doesn't see the mounted $bind, restart it"
                fi
            done <<<"$EXPECTED_MOUNTS"
        done < <(docker inspect --format '{{range .Mounts}}{{if eq .Type "bind"}}{{println (printf "%s|%s" .Source .Destination)}}{{end}}{{end}}' "$container")
    done
fi
# endregion

# region systemd
while read -r unit _; do
    [ -n "$unit" ] || continue
    grep --quiet --line-regexp --fixed-strings "$unit" <<<"$IGNORED_UNITS" || echo "systemd: $unit failed"
done < <(systemctl list-units --failed --no-legend --plain)
# endregion

exit 0
