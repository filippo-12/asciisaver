"""Entry point: the installed command, ./asciisaver, python -m asciisaver."""

import os
import sys


def run():
    """Run the program and return its exit code."""
    try:
        from .cli import main
        try:
            return main()
        finally:
            sys.stdout.flush()
    except KeyboardInterrupt:
        # Ctrl+C before the terminal enters raw mode.
        return 130
    except BrokenPipeError:
        # Output closed early, e.g. "asciisaver --help | head".
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        return 1
    except ModuleNotFoundError as error:
        if error.name not in ("curses", "_curses"):
            raise
        return "asciisaver: this Python installation lacks the curses module"


if __name__ == "__main__":
    sys.exit(run())
