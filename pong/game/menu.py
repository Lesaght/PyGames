import math
import pygame

from .ui.colors import (
    PAPER, PAPER_DEEP, INK, INK_SOFT, MUTED, RULE, ACCENT,
    load_font, draw_tracked, tracked_width,
)
from .ui.button import Button


class MainMenu:
    DIFFICULTIES = ["EASY", "NORMAL", "HARD"]

    def __init__(self):
        self.time = 0.0

        # Two menu rows, left aligned inside the editorial column
        self.buttons = [
            Button(96, 326, 512, 58, "Play with AI", index=1, note="VS COMPUTER"),
            Button(96, 384, 512, 58, "Player vs Player", index=2, note="LOCAL"),
        ]
        self.selected = 0
        self.difficulty_index = 1
        self.hover_pos = (0, 0)

        self.left_arrow = pygame.Rect(408, 499, 34, 34)
        self.right_arrow = pygame.Rect(556, 499, 34, 34)

        self.font_display = load_font("title", 110)
        self.font_sub = load_font("text", 21)
        self.font_meta = load_font("mono", 15)
        self.font_label = load_font("text", 19)
        self.font_diff = load_font("text", 24)

    def difficulty(self):
        return self.DIFFICULTIES[self.difficulty_index]

    def cycle_difficulty(self, step):
        self.difficulty_index = (self.difficulty_index + step) % len(self.DIFFICULTIES)

    # ------------------------------------------------------------------ draw
    def draw_paper(self, screen):
        screen.fill(PAPER)
        # Very faint paper texture; barely visible, never a pattern.
        for i in range(0, 800, 12):
            for j in range(0, 600, 12):
                if (i * 31 + j * 17) % 17 == 0:
                    screen.set_at((i, j), (239, 236, 229))

    def draw_masthead(self, screen):
        # Running head and hairline, aligned to the same 96/704 grid
        pygame.draw.line(screen, INK, (96, 92), (704, 92), 2)

        draw_tracked(screen, "PING PONG", self.font_meta, INK_SOFT, (96, 62), tracking=3)
        issue = self.font_meta.render("No. 01 / LOCAL EDITION", True, MUTED)
        screen.blit(issue, (704 - issue.get_width(), 62))

        # Compact headline with tight tracking
        draw_tracked(screen, "PONG", self.font_display, INK, (96, 126), tracking=-1)

        # Small accent square sitting on the headline's cap line
        size = 10
        pygame.draw.rect(screen, ACCENT, (
            96 + tracked_width("PONG", self.font_display, -1) + 12, 198, size, size))

        subtitle = self.font_sub.render(
            "Classic two-paddle tennis, first to five points.", True, INK_SOFT)
        screen.blit(subtitle, (96, 266))

    @staticmethod
    def _draw_chevron(screen, rect, direction, color):
        """Draw a simple arrow with lines, so no font glyph is required."""
        cx, cy = rect.center
        tip_x = cx + 6 * direction
        back_x = cx - 5 * direction
        pygame.draw.lines(screen, color, False, [
            (back_x, cy - 8), (tip_x, cy), (back_x, cy + 8),
        ], 2)

    def draw_difficulty(self, screen):
        # Keep the whole row above the footer rule at y = 556.
        y = 468
        label = self.font_meta.render("DIFFICULTY", True, MUTED)
        screen.blit(label, (96, y + 6))

        value = self.font_diff.render(self.difficulty(), True, INK)
        screen.blit(value, (232, y + 62 - value.get_height()))

        # Underline sized to the chosen word
        pygame.draw.line(screen, ACCENT, (232, y + 64),
                         (232 + value.get_width(), y + 64), 2)

        for rect, direction in ((self.left_arrow, -1), (self.right_arrow, 1)):
            color = INK if rect.collidepoint(self.hover_pos) else MUTED
            self._draw_chevron(screen, rect, direction, color)

        state = self.font_meta.render(
            f"{self.difficulty_index + 1}/3   L / R", True, MUTED)
        screen.blit(state, (self.right_arrow.right + 22, y + 9))

    def draw_footer(self, screen):
        pygame.draw.line(screen, RULE, (96, 556), (704, 556), 1)
        left = self.font_meta.render(
            "W/S  SELECT     L/R  DIFFICULTY     ENTER  START", True, MUTED)
        right = self.font_meta.render("ESC  QUIT", True, MUTED)
        screen.blit(left, (96, 568))
        screen.blit(right, (704 - right.get_width(), 568))

    def draw(self, screen):
        self.time = (self.time + 0.016) % (2 * math.pi)

        self.draw_paper(screen)
        self.draw_masthead(screen)

        for button in self.buttons:
            button.draw(screen)

        self.draw_difficulty(screen)
        self.draw_footer(screen)
        pygame.display.flip()

    # ----------------------------------------------------------------- input
    def handle_input(self, inp):
        """Use the frame's Input snapshot; never read events a second time."""
        self.hover_pos = inp.mouse_pos
        for button in self.buttons:
            button.update_hover(inp.mouse_pos)

        # Direct hit-testing: a click works even without a prior mouse move.
        for pos in inp.clicks:
            for index, button in enumerate(self.buttons):
                if button.rect.collidepoint(pos):
                    self.selected = index
                    return "AI" if index == 0 else "PVP"
            if self.left_arrow.collidepoint(pos):
                self.cycle_difficulty(-1)
            elif self.right_arrow.collidepoint(pos):
                self.cycle_difficulty(1)

        if inp.hit(pygame.K_w, pygame.K_UP):
            self.selected = (self.selected - 1) % len(self.buttons)
        if inp.hit(pygame.K_s, pygame.K_DOWN):
            self.selected = (self.selected + 1) % len(self.buttons)
        if inp.hit(pygame.K_LEFT):
            self.cycle_difficulty(-1)
        if inp.hit(pygame.K_RIGHT):
            self.cycle_difficulty(1)
        if inp.hit(pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return "AI" if self.selected == 0 else "PVP"

        for index, button in enumerate(self.buttons):
            button.is_selected = index == self.selected
        return None
