"""Command line."""

import argparse
import math
import random
import signal
import sys

from . import lock, styles
from .engine import Engine, TerminalError, check_terminal

MIN_SPEED, MAX_SPEED = 0.1, 10.0

HELP = """\
Usage: asciisaver [style] [options]

ASCII screensaver for the terminal. Without a style, picks one at random.
Press any key or Ctrl+C to exit.

Styles:
{styles}

Options:
  --speed N     animation speed, from 0.1 to 10 (default: 1)
  --no-color    black and white
  --lock        Linux only: before starting, asks what a key press must do
                (default: off):
                  1) log out   close the session
                  2) password  ask for it with vlock, which must be
                               installed; chosen by just pressing Enter
  -h, --help    show this help

Warnings for --lock:
  Log out closes the session: unsaved work in it may be lost, and anyone who
  presses a key triggers it. It also happens if asciisaver crashes, is killed
  or is suspended. It is unavailable inside tmux, screen or similar.
  Password needs the account password: without it you are locked out. The
  state of the password is checked with "passwd -S" and a warning is shown,
  but only you can tell whether you know it. If you log in over SSH with a
  key and may not have one, choose log out.
  Only this terminal is protected: see the README for the limits.
"""


class Parser(argparse.ArgumentParser):
    def format_help(self):
        rows = []
        available = styles.names()
        width = max([12] + [len(name) for name in available])
        for name in available:
            try:
                text = styles.load(name).description
            except Exception as error:  # a broken style must not break help
                text = "(cannot be loaded: %s)" % error
            rows.append("  %-*s  %s" % (width, name, text))
        return HELP.format(styles="\n".join(rows))

    def error(self, message):
        fail(message + "\nTry 'asciisaver --help'.", 2)


def fail(message, code=1):
    print("asciisaver: " + message, file=sys.stderr)
    raise SystemExit(code)


def parse_args(argv):
    parser = Parser(prog="asciisaver", allow_abbrev=False)
    parser.add_argument("style", nargs="?")
    parser.add_argument("--speed", nargs="?", default="1", const="")
    parser.add_argument("--no-color", action="store_true")
    parser.add_argument("--lock", action="store_true")
    args, unknown = parser.parse_known_args(argv)
    if unknown:
        parser.error("unrecognized argument: " + " ".join(unknown))

    available = styles.names()
    if args.style is not None and args.style not in available:
        parser.error("unknown style: %s (available: %s)"
                     % (args.style, ", ".join(available)))
    try:
        args.speed = float(args.speed)
    except ValueError:
        args.speed = math.nan
    if not MIN_SPEED <= args.speed <= MAX_SPEED:
        parser.error("--speed requires a number from 0.1 to 10")
    return args


def create_engine(args):
    """Load the requested style, or a random one among those that work."""
    names = [args.style] if args.style else styles.names()
    random.shuffle(names)
    problem = "no styles found"
    for name in names:
        try:
            return Engine(styles.load(name)(), args.speed, not args.no_color)
        except Exception as error:
            problem = "style %s cannot be loaded: %s" % (name, error)
    fail(problem)


def _terminate(signum, _frame):
    raise SystemExit(128 + signum)


def main(argv=None):
    args = parse_args(argv)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        fail("must be run in an interactive terminal")

    # Everything that can fail is checked before asking or locking anything.
    try:
        check_terminal()
    except TerminalError as error:
        fail(str(error))
    engine = create_engine(args)

    action = None
    if args.lock:
        try:
            action = lock.choose()
        except lock.LockError as error:
            fail(str(error))
        if action is None:
            return 130
        lock.ignore_signals()
    else:
        signal.signal(signal.SIGQUIT, _terminate)
    # So that being terminated from outside restores the terminal too.
    signal.signal(signal.SIGTERM, _terminate)
    signal.signal(signal.SIGHUP, _terminate)

    try:
        if action:
            lock.run(engine, action)
        else:
            engine.run()
    except TerminalError as error:
        fail(str(error))
    return 0
