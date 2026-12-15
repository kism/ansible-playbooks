"""Report playbook status to the terminal via OSC 7501 (Rex, Ghostty)."""

import atexit
import base64
import os

from ansible.plugins.callback import CallbackBase

DOCUMENTATION = """
name: osc7501
type: notification
short_description: Terminal notification via OSC 7501 when a playbook finishes
description:
  - Writes OSC 7501 program status sequences to /dev/tty. Does nothing without a tty.
"""


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "notification"
    CALLBACK_NAME = "osc7501"
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self):
        super().__init__()
        self.playbook = "ansible"
        self.finished = False
        try:
            self.tty = open("/dev/tty", "w")  # noqa: SIM115 - held open for the run
        except OSError:
            self.tty = None  # CI / no controlling terminal
        atexit.register(self._on_exit)

    def _status(self, state, msg=""):
        if not self.tty:
            return
        b64 = base64.b64encode(msg.encode()).decode()
        self.tty.write(f"\033]7501;state={state}:app=ansible:msg={b64}\033\\")
        self.tty.flush()

    def _on_exit(self):
        # Ctrl-C / crash: stats never fired, don't leave a stale "working"
        if not self.finished:
            self._status("clear")

    def v2_playbook_on_start(self, playbook):
        self.playbook = os.path.basename(playbook._file_name)
        self._status("working", self.playbook)

    def v2_playbook_on_stats(self, stats):
        self.finished = True
        hosts = sorted(stats.processed)
        bad = sorted(set(stats.failures) | set(stats.dark))
        if bad:
            msg = (
                f"{self.playbook}: {len(hosts) - len(bad)} ok, {len(stats.failures)} failed, "
                f"{len(stats.dark)} unreachable ({', '.join(bad)})"
            )
            self._status("error", msg)
        else:
            self._status("done", f"{self.playbook}: {len(hosts)} hosts ok")

