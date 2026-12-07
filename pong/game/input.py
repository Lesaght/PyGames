"""Single place that reads input for one frame.

The old code read ``pygame.event.get()`` twice (once in GameManager and once
in MainMenu) and used ``pygame.key.get_pressed()`` for movement. That made
behaviour depend on window focus and on which handler saw the event first.

Here every event is consumed exactly once per frame and exposed as simple
state: keys that are held down, keys pressed this frame, and mouse clicks.
"""

import pygame

# SDL scancodes name a physical key, not the character produced by the
# current keyboard layout. On a Russian layout W arrives as "ц" (key 1094)
# and S as "ы" (key 1099), so checking pygame.K_w/K_s alone breaks the
# controls. These aliases make W/S/P/R work in any layout.
SCANCODE_ALIASES = {
    26: pygame.K_w,  # W / ц
    22: pygame.K_s,  # S / ы
    19: pygame.K_p,  # P / з
    21: pygame.K_r,  # R / к
}


def logical_key(event):
    """Return a layout-independent key constant for a keyboard event."""
    scancode = getattr(event, "scancode", 0)
    return SCANCODE_ALIASES.get(scancode, event.key)


class Input:
    def __init__(self):
        self.held = set()        # key constants still held down
        self.pressed = set()     # key constants that went down this frame
        self.mouse_pos = (0, 0)
        self.clicks = []         # click positions this frame
        self.quit = False

    def poll(self):
        """Reset per-frame state and consume all pending pygame events."""
        self.pressed.clear()
        self.clicks.clear()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit = True
            elif event.type == pygame.KEYDOWN:
                key = logical_key(event)
                if key not in self.held:
                    self.pressed.add(key)
                self.held.add(key)
            elif event.type == pygame.KEYUP:
                self.held.discard(logical_key(event))
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.clicks.append(event.pos)

        # Always use the real cursor position, so a click works even when
        # no MOUSEMOTION event was generated before it.
        self.mouse_pos = pygame.mouse.get_pos()

    def down(self, *keys):
        """True if any of the given keys is currently held."""
        return any(key in self.held for key in keys)

    def hit(self, *keys):
        """True if any of the given keys was pressed this frame."""
        return any(key in self.pressed for key in keys)
