import random
from .constants import WINDOW_HEIGHT, BALL_SIZE, AI_DIFFICULTIES, FIELD_TOP


class AI:
    """Beatable Pong opponent.

    The AI predicts where the ball will cross its paddle (including wall
    bounces), but it is deliberately imperfect:

    - it needs a few frames to react after the ball changes direction,
    - it can only move so fast (slower than the ball in some situations),
    - every rally it aims with a random error,
    - it occasionally freezes for a moment.

    All of that is tuned per difficulty (see AI_DIFFICULTIES), so the AI stays
    a real opponent while still being winnable.
    """

    def __init__(self, paddle, ball, difficulty="NORMAL"):
        self.paddle = paddle
        self.ball = ball
        self.y = float(paddle.rect.y)
        self.set_difficulty(difficulty)

        self.last_direction = 0
        self.react_timer = 0
        self.aim_error = 0.0
        self.freeze_timer = 0

    def set_difficulty(self, difficulty):
        config = AI_DIFFICULTIES.get(difficulty, AI_DIFFICULTIES["NORMAL"])
        self.difficulty = difficulty
        self.max_speed = config["max_speed"]
        self.reaction = config["reaction"]
        self.error_range = config["error"]
        self.mistake_chance = config["mistake"]
        self.deadzone = config["deadzone"]

    def predict_target(self):
        """Predict the ball's y position when it reaches the AI paddle."""
        plane = self.paddle.rect.left
        x = self.ball.rect.centerx
        speed_x = self.ball.speed_x
        if speed_x <= 0:
            return None

        frames = (plane - x) / speed_x
        if frames < 0:
            return None

        y = self.ball.rect.centery + self.ball.speed_y * frames

        # Fold the trajectory into the playfield, reflecting at the walls.
        low = FIELD_TOP + BALL_SIZE / 2
        high = WINDOW_HEIGHT - BALL_SIZE / 2
        span = high - low
        y = (y - low) % (2 * span)
        if y > span:
            y = 2 * span - y
        return y + low

    def _move_towards(self, target, speed):
        delta = target - (self.y + self.paddle.rect.height / 2)
        if abs(delta) <= self.deadzone:
            return

        step = min(speed, abs(delta))
        self.y += step if delta > 0 else -step
        self.y = max(float(FIELD_TOP),
                     min(float(WINDOW_HEIGHT - self.paddle.rect.height), self.y))
        self.paddle.rect.y = int(self.y)

    def update(self):
        if self.react_timer > 0:
            self.react_timer -= 1
        if self.freeze_timer > 0:
            self.freeze_timer -= 1
            return

        direction = 0
        if self.ball.speed_x > 0:
            direction = 1
        elif self.ball.speed_x < 0:
            direction = -1

        # New rally / direction change: react late and aim imperfectly.
        if direction != self.last_direction:
            self.last_direction = direction
            self.react_timer = self.reaction
            self.aim_error = random.uniform(-self.error_range, self.error_range)
            if random.random() < self.mistake_chance * 40:
                self.freeze_timer = random.randint(10, 24)

        center = FIELD_TOP + (WINDOW_HEIGHT - FIELD_TOP) / 2

        if self.ball.speed_x > 0 and self.react_timer == 0:
            target = self.predict_target()
            if target is None:
                target = center
            target += self.aim_error
        else:
            # Ball is moving away: calmly drift back to the middle.
            target = center

        # Small random hesitation while the rally is going on.
        if random.random() < self.mistake_chance:
            self.freeze_timer = random.randint(6, 18)
            return

        self._move_towards(target, self.max_speed)
