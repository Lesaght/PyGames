"""Entry point for the Tkinter Tic-Tac-Toe game."""

import sys


def main() -> int:
    try:
        from gui import TicTacToeGUI
    except ImportError as exc:
        if "_tkinter" in str(exc) or "tkinter" in str(exc):
            print(
                "Tkinter is not available in this Python build.\n"
                f"Python: {sys.version.split()[0]} ({sys.executable})\n"
                "Install a Python 3.14 build with Tcl/Tk support:\n"
                "  macOS (Homebrew): brew install python-tk@3.14\n"
                "  Windows: reinstall Python and tick 'tcl/tk and IDLE'\n"
                "  Linux: install the python3.14-tk package for your distribution",
                file=sys.stderr,
            )
            return 1
        raise

    try:
        game = TicTacToeGUI()
    except Exception as exc:  # noqa: BLE001 - report a readable GUI startup error
        if "display" in str(exc).lower() or "no display" in str(exc).lower():
            print(
                "Cannot open a window: no graphical display is available.\n"
                "Run the game from a desktop session, not over a plain SSH shell.",
                file=sys.stderr,
            )
            return 1
        raise

    game.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
