import pygame

from .constants import (
    WINDOW_WIDTH, WINDOW_HEIGHT, PADDLE_MARGIN, WINNING_SCORE,
    BALL_MAX_SPEED_X, BALL_SPEED_X_INCREMENT, BALL_MAX_SPEED_Y,
    BALL_MIN_SPEED_Y, FIELD_TOP,
)
from .paddle import Paddle
from .ball import Ball
from .menu import MainMenu
from .game_state import GameState
from .ai import AI
from .physics import handle_paddle_bounce
from .input import Input
from .ui.colors import (
    PAPER, PAPER_DEEP, INK, INK_SOFT, MUTED, RULE, ACCENT,
    load_font, draw_tracked,
)

FIELD_LEFT = 0
FIELD_RIGHT = WINDOW_WIDTH
FIELD_BOTTOM = WINDOW_HEIGHT


class GameManager:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Ping Pong")
        self.clock = pygame.time.Clock()

        self.game_state = GameState.MENU
        self.input = Input()
        self.menu = MainMenu()
        self.reset_game()
        self.running = True
        self.ai_mode = False

    def reset_game(self, difficulty="NORMAL"):
        self.player = Paddle(PADDLE_MARGIN, INK)
        self.opponent = Paddle(WINDOW_WIDTH - PADDLE_MARGIN - 15, INK)
        self.ball = Ball()
        self.ai = AI(self.opponent, self.ball, difficulty)
        self.difficulty = difficulty

        self.font_score = load_font("display", 62)
        self.font_meta = load_font("mono", 15)
        self.font_title = load_font("display", 64)
        self.font_body = load_font("text", 19)
        self.winner = None

    def start_game(self, ai_mode):
        self.ai_mode = ai_mode
        self.reset_game(self.menu.difficulty())
        self.game_state = GameState.PLAYING

    # ---------------------------------------------------------------- input
    def handle_input(self):
        # One poll per frame. Every handler uses this same snapshot.
        self.input.poll()
        inp = self.input

        if inp.quit:
            self.running = False
            return

        if self.game_state == GameState.MENU:
            choice = self.menu.handle_input(inp)
            if choice is not None:
                self.start_game(ai_mode=(choice == "AI"))
            elif inp.hit(pygame.K_ESCAPE):
                self.running = False
            return

        # Commands are handled before movement so the transition frame is
        # never spent moving a paddle.
        if inp.hit(pygame.K_p):
            if self.game_state == GameState.PAUSED:
                self.game_state = GameState.PLAYING
            elif self.game_state == GameState.PLAYING:
                self.game_state = GameState.PAUSED
            return
        if inp.hit(pygame.K_r):
            self.start_game(self.ai_mode)
            return
        if inp.hit(pygame.K_ESCAPE):
            self.game_state = GameState.MENU
            return
        if self.game_state != GameState.PLAYING:
            return

        # Held keys move the paddles continuously.
        if inp.down(pygame.K_w):
            self.player.move_up()
        if inp.down(pygame.K_s):
            self.player.move_down()
        if not self.ai_mode:
            if inp.down(pygame.K_UP):
                self.opponent.move_up()
            if inp.down(pygame.K_DOWN):
                self.opponent.move_down()

    # --------------------------------------------------------------- update
    def _bounce_off(self, paddle, ball_on_left):
        self.ball.speed_x, self.ball.speed_y = handle_paddle_bounce(
            self.ball.rect, paddle.rect, self.ball.speed_x,
            BALL_MAX_SPEED_Y, BALL_MIN_SPEED_Y)

        sign = 1 if self.ball.speed_x > 0 else -1
        speed = min(BALL_MAX_SPEED_X,
                    abs(self.ball.speed_x) + BALL_SPEED_X_INCREMENT)
        self.ball.speed_x = sign * speed

        if ball_on_left:
            self.ball.rect.left = paddle.rect.right
        else:
            self.ball.rect.right = paddle.rect.left

    def update(self):
        if self.game_state != GameState.PLAYING:
            return

        self.ball.move()

        if self.ai_mode:
            self.ai.update()

        if self.ball.rect.colliderect(self.player.rect) and self.ball.speed_x < 0:
            self._bounce_off(self.player, ball_on_left=True)
        elif self.ball.rect.colliderect(self.opponent.rect) and self.ball.speed_x > 0:
            self._bounce_off(self.opponent, ball_on_left=False)

        if self.ball.rect.left <= 0:
            self.opponent.score += 1
            self.ball.reset(direction=-1)
        elif self.ball.rect.right >= WINDOW_WIDTH:
            self.player.score += 1
            self.ball.reset(direction=1)

        if self.player.score >= WINNING_SCORE or self.opponent.score >= WINNING_SCORE:
            player_won = self.player.score >= WINNING_SCORE
            if self.ai_mode:
                self.winner = "YOU WIN" if player_won else "AI WINS"
            else:
                self.winner = "PLAYER ONE WINS" if player_won else "PLAYER TWO WINS"
            self.game_state = GameState.GAME_OVER

    # ----------------------------------------------------------------- draw
    def draw_paper(self):
        self.screen.fill(PAPER)
        for i in range(0, WINDOW_WIDTH, 11):
            for j in range(FIELD_TOP, WINDOW_HEIGHT, 11):
                if (i * 23 + j * 13) % 13 == 0:
                    self.screen.set_at((i, j), PAPER_DEEP)

    def draw_scoreboard(self):
        # Header rule + running head, like a printed scorecard
        pygame.draw.line(self.screen, INK, (FIELD_LEFT + 32, 44),
                         (FIELD_RIGHT - 32, 44), 2)

        draw_tracked(self.screen, "PING PONG", self.font_meta, INK_SOFT,
                     (32, 18), tracking=3)

        mode = "VS COMPUTER" if self.ai_mode else "LOCAL MATCH"
        meta_text = f"{mode}  /  {self.difficulty}"
        meta = self.font_meta.render(meta_text, True, MUTED)
        self.screen.blit(meta, (FIELD_RIGHT - 32 - meta.get_width(), 18))

        # Scores sit above each half, aligned to the paddles
        left_score = self.font_score.render(str(self.player.score), True, INK)
        right_score = self.font_score.render(str(self.opponent.score), True, INK)
        self.screen.blit(left_score, (32, 48))
        self.screen.blit(right_score, (FIELD_RIGHT - 32 - right_score.get_width(), 48))

        if self.ai_mode:
            left_name, right_name = "YOU", "COMPUTER"
        else:
            left_name, right_name = "PLAYER ONE", "PLAYER TWO"

        draw_tracked(self.screen, left_name, self.font_meta, MUTED, (34, 124), tracking=2)
        right_name_surface = self.font_meta.render(right_name, True, MUTED)
        self.screen.blit(right_name_surface,
                         (FIELD_RIGHT - 32 - right_name_surface.get_width(), 124))

    def draw_field(self):
        # Hairline border around the court, plus the dashed half-court line
        pygame.draw.rect(self.screen, RULE,
                         (FIELD_LEFT + 32, FIELD_TOP,
                          FIELD_RIGHT - FIELD_LEFT - 64,
                          FIELD_BOTTOM - FIELD_TOP - 1), 1)

        x = WINDOW_WIDTH // 2
        for y in range(FIELD_TOP + 12, WINDOW_HEIGHT, 22):
            pygame.draw.line(self.screen, RULE, (x, y), (x, y + 10), 1)

    def draw_overlay(self, title, lines, accent):
        veil = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        veil.fill((*PAPER[:3], 232))
        self.screen.blit(veil, (0, 0))

        # Rule-topped editorial block instead of a rounded card
        top = WINDOW_HEIGHT // 2 - 108
        pygame.draw.line(self.screen, accent, (96, top), (704, top), 3)

        draw_tracked(self.screen, title, self.font_title, INK, (96, top + 26), tracking=-1)

        y = top + 96
        for line in lines:
            surface = self.font_body.render(line, True, INK_SOFT)
            self.screen.blit(surface, (96, y))
            y += 30

    def draw(self):
        if self.game_state == GameState.MENU:
            self.menu.draw(self.screen)
            return

        self.draw_paper()
        self.draw_scoreboard()
        self.draw_field()

        self.player.draw(self.screen)
        self.opponent.draw(self.screen)
        self.ball.draw(self.screen)

        if self.game_state == GameState.PAUSED:
            self.draw_overlay("PAUSED", [
                "P       resume",
                "R       restart match",
                "ESC     back to menu",
            ], ACCENT)
        elif self.game_state == GameState.GAME_OVER:
            score = f"{self.player.score} \u2014 {self.opponent.score}"
            self.draw_overlay(self.winner, [
                f"Final score   {score}",
                "R       play again",
                "ESC     back to menu",
            ], ACCENT)

        pygame.display.flip()

    def run(self):
        while self.running:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(60)

        pygame.quit()
