"""Ending the terminal session the program runs in (Linux only)."""

import os
import select
import signal
import time

MULTIPLEXERS = ("tmux", "screen", "zellij", "dtach", "abduco")


class _Process:
    """The fields needed from /proc/<pid>/stat."""

    def __init__(self, pid):
        with open("/proc/%d/stat" % pid) as stat:
            text = stat.read()
        name, _, rest = text.partition("(")[2].rpartition(")")
        fields = rest.split()
        self.pid = pid
        self.name = name
        self.state = fields[0]
        self.parent = int(fields[1])
        self.terminal = int(fields[4])  # 0: no controlling terminal
        self.started = fields[19]       # tells a reused pid apart


def _find(pid):
    """The process, or None if it has ended or cannot be read."""
    try:
        process = _Process(pid)
    except (OSError, ValueError, IndexError):
        return None
    return None if process.state in "ZX" else process


def obstacle():
    """Why logging out would not really close the session; "" if it would."""
    leader = _find(os.getsid(0))
    if leader is None:
        return "session not found"
    if os.geteuid() not in (0, os.stat("/proc/%d" % leader.pid).st_uid):
        return "the session belongs to another user"
    ancestor = _find(leader.parent)
    while ancestor and ancestor.pid > 1:
        if ancestor.name.lower().startswith(MULTIPLEXERS):
            return "not possible inside tmux, screen or similar"
        if ancestor.terminal:
            return "this shell runs inside another terminal session"
        ancestor = _find(ancestor.parent)
    return ""


def _end(leader):
    """Terminate the session leader; True once it is gone."""
    for number in (signal.SIGHUP, signal.SIGKILL):
        deadline = time.monotonic() + 2
        sent = False
        while time.monotonic() < deadline:
            current = _find(leader.pid)
            if current is None or current.started != leader.started:
                return True
            if not sent:
                try:
                    os.kill(leader.pid, number)
                except ProcessLookupError:
                    return True
                except OSError:
                    return False
                sent = True
            time.sleep(0.02)
    return False


class Logout:
    """Ends the session, even if this process is killed or suspended."""

    def __init__(self):
        self.leader = _find(os.getsid(0))
        self._pipe = None

    def arm(self):
        """Start the guard: from now on, any exit is a logout."""
        if self._pipe is not None:
            return
        watched = os.getpid()
        reader, self._pipe = os.pipe()
        if os.fork() == 0:
            try:
                os.setsid()
                os.closerange(3, reader)
                os.closerange(reader + 1, 256)
                self._guard(watched, reader)
            finally:
                os._exit(0)
        os.close(reader)

    def _guard(self, watched, reader):
        for number in (signal.SIGHUP, signal.SIGINT, signal.SIGQUIT,
                       signal.SIGTERM, signal.SIGTSTP):
            signal.signal(number, signal.SIG_IGN)
        null = os.open(os.devnull, os.O_RDWR)
        for descriptor in (0, 1, 2):
            os.dup2(null, descriptor)
        while True:
            # The pipe closes when the watched process ends, for any reason.
            if select.select([reader], [], [], 0.25)[0]:
                break
            process = _find(watched)
            if process is None or process.state in "Tt":
                break  # suspended: the shell would be reachable
        _end(self.leader)

    def release(self):
        """Log out. Return "" on success, else the reason."""
        # The hangup reaches this process too: stay until the shell is gone,
        # so that it never gets the terminal back.
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if self.leader.pid == os.getpid():
            return ""  # there is no shell: exiting is the logout
        return "" if _end(self.leader) else "logout failed"
