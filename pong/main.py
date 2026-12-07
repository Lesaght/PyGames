import os

# Force the window onto the visible part of the screen. Without this macOS
# can restore an off-screen position saved from a previous display layout.
os.environ["SDL_VIDEO_WINDOW_POS"] = "560,180"

from game.game_manager import GameManager


def main():
    game = GameManager()
    game.run()


if __name__ == "__main__":
    main()
