import os
import pygame

# Editorial palette: warm paper, black ink, one accent.
PAPER = (244, 241, 234)
PAPER_DEEP = (233, 229, 220)
INK = (17, 17, 17)
INK_SOFT = (92, 89, 84)
MUTED = (145, 141, 132)
RULE = (208, 203, 193)
ACCENT = (214, 45, 32)


class Colors:
    """Kept for backwards compatibility; values now come from the palette."""

    BG = PAPER
    PANEL = PAPER
    GRID = RULE
    BLACK = INK
    WHITE = PAPER
    NEON_BLUE = ACCENT
    NEON_PINK = ACCENT
    NEON_GREEN = ACCENT
    GRAY = INK_SOFT

    @staticmethod
    def get_gradient(start_color, end_color, progress):
        return tuple(
            int(start + (end - start) * progress)
            for start, end in zip(start_color, end_color)
        )

    @staticmethod
    def dim(color, factor):
        return tuple(max(0, min(255, int(c * factor))) for c in color)


# Font stacks, first existing file wins.
_FONT_CANDIDATES = {
    "display": [
        "/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf",
        "/System/Library/Fonts/Avenir Next Condensed.ttc",
        "/System/Library/Fonts/HelveticaNeue.ttc",
    ],
    "title": [
        "/System/Library/Fonts/Avenir Next Condensed.ttc",
        "/System/Library/Fonts/HelveticaNeue.ttc",
    ],
    "text": [
        "/System/Library/Fonts/HelveticaNeue.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ],
    "mono": [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Monaco.ttf",
    ],
}

_cache = {}


def load_font(role, size):
    key = (role, size)
    if key in _cache:
        return _cache[key]

    for path in _FONT_CANDIDATES.get(role, []):
        if os.path.exists(path):
            try:
                font = pygame.font.Font(path, size)
                _cache[key] = font
                return font
            except Exception:
                continue

    font = pygame.font.Font(None, int(size * 1.15))
    _cache[key] = font
    return font


def draw_tracked(surface, text, font, color, pos, tracking=0, anchor="topleft"):
    """Render text with extra letter spacing, like a printed headline."""
    glyphs = [font.render(ch, True, color) for ch in text]
    widths = [g.get_width() for g in glyphs]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    height = max((g.get_height() for g in glyphs), default=0)

    x, y = pos
    if anchor == "center":
        x -= total / 2
    elif anchor == "topright":
        x -= total

    for glyph, width in zip(glyphs, widths):
        surface.blit(glyph, (int(x), int(y)))
        x += width + tracking

    return pygame.Rect(int(pos[0] - (total / 2 if anchor == "center" else 0)),
                       int(y), int(total), int(height))


def tracked_width(text, font, tracking=0):
    widths = [font.size(ch)[0] for ch in text]
    return sum(widths) + tracking * max(0, len(text) - 1)
