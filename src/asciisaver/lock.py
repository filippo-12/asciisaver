"""Terminal lock (Linux only): password through vlock, or logout.

The password is requested and verified by vlock alone: only its exit code is
looked at here.
"""

import curses
import os
import pwd
import shutil
import signal
import subprocess
import sys
import time

from . import session

INSTALL = """\
To install it:
  Debian/Ubuntu: sudo apt install vlock
  Fedora:        sudo dnf install kbd
  Arch:          sudo pacman -S kbd"""

class LockError(Exception):
    """--lock cannot be used on this system."""


PASSWORD_WARNINGS = {
    "set": """\
WARNING: this account has a password, and the password option will ask for it.
If you do not remember it (e.g. you log in with an SSH key), you will be
locked out of this terminal.""",
    "locked": """\
WARNING: THIS ACCOUNT HAS NO USABLE PASSWORD (it is locked or was never set).
With the password option you will most likely be UNABLE TO UNLOCK this
terminal.""",
    "empty": """\
WARNING: THIS ACCOUNT HAS AN EMPTY PASSWORD.
With the password option anyone may be able to unlock this terminal, or
unlocking may be refused.""",
    "unknown": """\
WARNING: cannot tell whether this account has a password.
If it has none, or you do not know it, the password option will lock you out
of this terminal.""",
}


def password_status():
    """State of the account password: a key of PASSWORD_WARNINGS.

    "passwd -S" may be used on one's own account without privileges on most
    systems. It reports the state only, never the password.
    """
    try:
        user = pwd.getpwuid(os.getuid()).pw_name
        result = subprocess.run(
            ["passwd", "-S", user], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5,
            env=dict(os.environ, LC_ALL="C"))
    except (KeyError, OSError, subprocess.SubprocessError):
        return "unknown"
    fields = result.stdout.decode("utf-8", "replace").split()
    if result.returncode or len(fields) < 2 or fields[0] != user:
        return "unknown"
    return {"P": "set", "PS": "set", "L": "locked", "LK": "locked",
            "NP": "empty"}.get(fields[1], "unknown")


def _ask(prompt):
    """The answer in lower case, or None if the user cancelled."""
    try:
        return input(prompt).strip().lower()
    except UnicodeDecodeError:
        return "?"
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def _check_control():
    """The keyboard, the screen and the session must be the same terminal."""
    try:
        os.tcgetpgrp(0)  # fails if it is not the controlling terminal
        same = os.fstat(0).st_rdev == os.fstat(1).st_rdev
    except OSError:
        same = False
    if not same:
        raise LockError("--lock must be run directly in the terminal to lock")


class Password:
    """Asks for the account password with vlock."""

    def __init__(self, path):
        self.path = path

    def arm(self):
        pass

    def release(self):
        """Run vlock. Return "" once unlocked, else the reason."""
        _write("smcup")  # alternate screen: hides the contents of the shell
        _write("clear")
        try:
            code = subprocess.call([self.path])
        except OSError:
            code = -1
        finally:
            _write("clear")
            _write("rmcup")
        return "vlock failed (exit code %d)" % code if code else ""


def choose():
    """Ask what a key press must do; return Logout, Password or None.

    Waits for as long as it takes. None means the user cancelled.
    """
    if not sys.platform.startswith("linux"):
        raise LockError("--lock only works on Linux")
    _check_control()
    obstacle = session.obstacle()
    vlock = shutil.which("vlock")
    if obstacle and not vlock:
        raise LockError("--lock cannot be used here.\nLog out: %s.\n"
                        "Password: vlock is not installed.\n%s"
                        % (obstacle, INSTALL))

    print("When a key is pressed during the screensaver:")
    print("  1) log out   " + ("[unavailable: %s]" % obstacle if obstacle else
                              "close this session; unsaved work may be lost"))
    print("  2) password  " + ("ask for the account password with vlock"
                              if vlock else
                              "[unavailable: vlock is not installed]"))
    status = password_status() if vlock else ""
    if vlock:
        print("\n" + PASSWORD_WARNINGS[status] + "\n")
    prompt = "Choice [1/2, %sq to cancel]: " % ("Enter = 2, " if vlock else "")
    while True:
        answer = _ask(prompt)
        if answer is None or answer == "q":
            return None
        if answer == "" and vlock:
            answer = "2"
        if answer == "1":
            if not obstacle:
                return session.Logout()
            print("Log out is unavailable: %s." % obstacle)
        elif answer == "2":
            if not vlock:
                print("vlock is not installed.\n" + INSTALL)
                continue
            if status in ("locked", "empty"):
                answer = _ask("Use the password option anyway? [y/N]: ")
                if answer is None:
                    return None
                if answer not in ("y", "yes"):
                    continue
            return Password(os.path.abspath(vlock))


def ignore_signals():
    """Disarm Ctrl+C, Ctrl+Z and Ctrl+\\ outside raw mode too.

    Ignored signals stay ignored in child processes: this also covers the gap
    between the end of the animation and the start of vlock.
    """
    for name in (signal.SIGINT, signal.SIGQUIT, signal.SIGTSTP):
        signal.signal(name, signal.SIG_IGN)


def _write(capability):
    sequence = curses.tigetstr(capability)
    if sequence:
        # Strip any "$<n>" delay, useless on current terminals.
        sys.stdout.write(sequence.split(b"$<")[0].decode("latin-1"))
        sys.stdout.flush()


def run(engine, action):
    """Animate, then secure the terminal; return only once that succeeds."""
    started = False

    def on_ready():
        nonlocal started
        # curses may reinstall its own handlers: undo that.
        ignore_signals()
        action.arm()
        started = True

    message = ""
    crash = None
    while True:
        if crash is None:
            try:
                engine.run(message, on_ready=on_ready)
            except Exception as error:
                if not started:
                    raise  # nothing was locked yet: report it right away
                crash = error  # an error must not skip the lock
            except SystemExit as error:
                # Terminated from outside: still log out if that was chosen.
                if not started or not isinstance(action, session.Logout):
                    raise
                crash = error
        problem = action.release()
        if not problem:
            break
        if not os.isatty(0):
            break  # the terminal was closed: nothing left to protect
        message = " %s: still locked, press a key to retry " % problem
        if crash is not None:
            time.sleep(1)
    if crash is not None:
        raise crash
