#!/bin/bash
# Run by btrfs-scrub.service (btrfs-scrub-no-abort.conf drop-in) instead of btrfsmaintenance's btrfs-scrub.sh,
# which exits at the first filesystem with errors so the ones after it never get scrubbed.
# Scrubs every btrfs mount and exits 1 if any had errors.
# ponytail: a filesystem mounted twice (subvol mounts) gets scrubbed twice, dedupe by UUID if that ever happens

# A <3>/<4> line prefix sets the journal priority (systemd SyslogLevelPrefix), so ERROR/WARNING lines get a level.
# btrfs's own "Error summary: read=.. csum=.." and nonzero "Uncorrectable:" lines are errors too
exec > >(sed -u -e '/ERROR/s/^/<3>/' -e '/WARNING/s/^/<4>/' \
    -e '/Error summary:/{/no errors found/!s/^/<3>/}' -e '/Uncorrectable: *[1-9]/s/^/<3>/') 2>&1

rc=0
for mount in $(findmnt -t btrfs -nro TARGET); do
    echo "Running scrub on $mount"
    result=ok prio=6
    if ! btrfs scrub start -Bd "$mount"; then
        echo "ERROR: scrub of $mount found errors or failed"
        rc=1 result=errors prio=3
    fi
    # One structured journal entry per mount: the counters land as SCRUB_* fields in victorialogs, the
    # multi-line text above never says which mount it's for. -R prints the raw totals as "\tkey: value"
    {
        echo "MESSAGE=scrub result $mount: $result"
        echo "PRIORITY=$prio"
        echo "SYSLOG_IDENTIFIER=btrfs-scrub"
        echo "SCRUB_MOUNT=$mount"
        echo "SCRUB_RESULT=$result"
        btrfs scrub status -R "$mount" | awk '{k=$1; sub(/:$/,"",k); v=$0; sub(/^[^:]*: */,"",v)} k ~ /^([a-z_]+|Status|Duration)$/ {print "SCRUB_" toupper(k) "=" v}'
    } | logger --journald
done
exit $rc
