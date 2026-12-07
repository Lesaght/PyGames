import pygame

from .colors import INK, INK_SOFT, MUTED, RULE, PAPER, load_font


class Button:
    """Flat editorial menu row. Clicks are handled by MainMenu, not here."""

    def __init__(self, x, y, width, height, text, index=1, note=""):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.index = index
        self.note = note
        self.is_hovered = False
        self.is_selected = False

        self.label_font = load_font("text", 30)
        self.meta_font = load_font("mono", 15)

    def update_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    @property
    def active(self):
        return self.is_hovered or self.is_selected

    def draw(self, screen):
        active = self.active

        if active:
            pygame.draw.rect(screen, INK, self.rect)

        label_color = PAPER if active else INK
        meta_color = MUTED if active else INK_SOFT

        number = self.meta_font.render(f"{self.index:02d}", True, meta_color)
        screen.blit(number, (self.rect.left + 14,
                             self.rect.centery - number.get_height() // 2))

        label = self.label_font.render(self.text, True, label_color)
        screen.blit(label, (self.rect.left + 62,
                            self.rect.centery - label.get_height() // 2))

        if self.note:
            note = self.meta_font.render(self.note, True, meta_color)
            screen.blit(note, (self.rect.right - note.get_width() - 14,
                               self.rect.centery - note.get_height() // 2))

        pygame.draw.line(screen, INK if active else RULE,
                         (self.rect.left, self.rect.bottom),
                         (self.rect.right, self.rect.bottom), 1)
