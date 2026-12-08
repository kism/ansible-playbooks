"""firewalld_ports: the ports firewalld service XML files open, in the cmdb's network.extra_ports shape."""

import glob
import re
import xml.etree.ElementTree as ET

PORT = re.compile(r"(\d+)(?:-(\d+))?/(tcp|udp)")  # What the cmdb's config accepts: no sctp, no {{ templated }} ports
MAX_RANGE = 20  # Wider is an ephemeral range (32768-60999), not a service: nmap would scan all of it on every host


def firewalld_ports(pattern: str) -> list[str]:
    """Every port the XML files matching pattern open, as "25565/tcp" or "6000-6009/udp", by protocol then port.

    A glob here rather than the fileglob lookup, which only expands the file name: roles/*/files/... matches nothing.
    Parsed as XML, not grepped: some <port> elements span lines, and the attribute order varies.
    """
    found = set()
    for path in glob.glob(pattern):
        for port in ET.parse(path).getroot().iter("port"):  # noqa: S314 The repo's own files
            entry = f"{port.get('port')}/{port.get('protocol')}"
            match = PORT.fullmatch(entry)
            if match and int(match[2] or match[1]) - int(match[1]) <= MAX_RANGE:
                found.add(entry)
    return sorted(found, key=lambda e: (e.split("/")[1], int(PORT.fullmatch(e)[1])))


class FilterModule:
    """Ansible's entry point for the filter."""

    def filters(self) -> dict:
        """The filters this file provides."""
        return {"firewalld_ports": firewalld_ports}
