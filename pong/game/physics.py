import random


def get_initial_ball_velocity(speed_x, speed_y):
    """Calculate initial ball velocity with random direction"""
    return (
        speed_x * random.choice((1, -1)),
        speed_y * random.choice((1, -1))
    )


def handle_wall_collision(position, speed, boundary, top=0):
    """Handle collision with top/bottom walls.

    ``top`` lets the playfield start below the scoreboard.
    """
    if position <= top or position >= boundary:
        return speed * -1
    return speed


def handle_paddle_bounce(ball_rect, paddle_rect, speed_x,
                         max_speed_y, min_speed_y):
    """Bounce the ball off a paddle.

    The vertical speed depends on where the ball hit the paddle: a hit in the
    middle returns the ball almost flat, an edge hit sends it off at a steep
    angle. This makes the game more dynamic and gives the player a way to aim.
    Returns the new (speed_x, speed_y).
    """
    half_height = paddle_rect.height / 2
    offset = (ball_rect.centery - paddle_rect.centery) / half_height
    offset = max(-1.0, min(1.0, offset))

    new_speed_y = offset * max_speed_y
    if abs(new_speed_y) < min_speed_y:
        new_speed_y = min_speed_y if offset >= 0 else -min_speed_y

    return -speed_x, new_speed_y
