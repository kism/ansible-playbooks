#!/bin/bash
# Ad-hoc update of /opt/<name>/<name> from its latest GitHub release, <name> is this script's directory.
# ponytail: same file in configure_docker and configure_dev_environment, keep them in sync
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Run as root" >&2
    exit 1
fi

dir=$(dirname "$(readlink -f "$0")")
name=$(basename "$dir")
arch=$(uname -m)
[[ $arch == aarch64 ]] && arch=arm64

url=$(curl -fsSL "https://api.github.com/repos/jesseduffield/$name/releases/latest" | /usr/bin/python3 -c '
import json, re, sys
assets = json.load(sys.stdin)["assets"]
print(next(a["browser_download_url"] for a in assets if re.search(rf"_linux_{sys.argv[1]}\.tar\.gz$", a["name"], re.I)))
' "$arch")

echo "Downloading $url"
curl -fsSL "$url" | tar -xz --no-same-owner -C "$dir" "$name"
"$dir/$name" --version
