# asciisaver

ASCII screensaver for the terminal, for Linux and macOS. Python 3.8 or later,
no other dependencies.

<img width="800" height="419" alt="demo_asciisaver" src="https://github.com/user-attachments/assets/c19f2a03-c471-470e-a05d-aac886c039e5" />

## Install

With [pipx](https://pipx.pypa.io):

    pipx install git+https://github.com/filippo-12/asciisaver

If the `asciisaver` command is not found afterwards, run `pipx ensurepath` and
open a new terminal. To update or remove it: `pipx upgrade asciisaver`,
`pipx uninstall asciisaver`.

Or run it from a clone, with nothing to install:

    git clone https://github.com/filippo-12/asciisaver
    cd asciisaver
    ./asciisaver

## Usage

    asciisaver            # random style
    asciisaver city       # night skyline; also: lava, stars, tux
    asciisaver --help

Any key exits. From a clone, use `./asciisaver`.

| Option       | Effect                                                 |
|--------------|--------------------------------------------------------|
| `--speed N`  | animation speed, 0.1 to 10 (default 1)                 |
| `--no-color` | black and white                                        |
| `--lock`     | log out or ask for a password on key press, Linux only |

## Locking the terminal

`--lock` asks what a key press should do, then starts the animation.

**Log out** closes the session, and unsaved work in it may be lost. Anyone who
touches the keyboard triggers it, and so does asciisaver crashing or being
killed. It is not available inside tmux, screen or a nested terminal, where it
would only drop you into another shell.

**Password** (the default) hands over to `vlock`, which has to be installed
separately, even with pipx:

- Debian/Ubuntu: `sudo apt install vlock`
- Fedora: `sudo dnf install kbd`
- Arch: `sudo pacman -S kbd`

You need to know your account password. If you log in over SSH with a key you
may not have one: choose log out instead. asciisaver checks with `passwd -S`
and warns you if the account has no usable password, but it can't tell whether
you remember it. It never sees the password itself. If you do get stuck, close
the connection and log in again.

What `--lock` does not do:

- It covers one terminal, not the desktop, other windows or other consoles.
  Use your system's screen lock for those.
- With the password option, the terminal window can still be closed, and tmux
  and screen shortcuts still work.
- Someone already logged in as you, or as root, can kill the process from
  another session. With the password option that unlocks the terminal.
- Scrolling back in the terminal window may show earlier output.

## Adding a style

Work from a clone and add a file to `src/asciisaver/styles/`. Its name becomes
the style name, and `./asciisaver` picks it up right away.

```python
class Style:
    description = "a dot crossing the screen"  # shown by --help
    fps = 20  # optional, 1 to 60

    def __init__(self):
        self.x = 0.0

    def resize(self, width, height):  # at start and on every resize
        self.width, self.height = width, height

    def update(self, dt):  # seconds elapsed, scaled by --speed
        self.x = (self.x + 10 * dt) % self.width

    def draw(self, canvas):  # the canvas starts empty
        canvas.put(int(self.x), self.height // 2, "*", 226, bold=True)
```

Colors are xterm 256-color numbers, reduced automatically on simpler
terminals. Anything drawn off screen is ignored. Stick to one ordinary
single-width character per cell.

To use your clone as the installed command, run
`pipx install --force --editable .` inside it.

## License

MIT, see [LICENSE](LICENSE). The software comes as is, without warranty: the
author is not liable for any damage, including lost work or access gained to a
terminal locked with `--lock`. Use it at your own risk.
