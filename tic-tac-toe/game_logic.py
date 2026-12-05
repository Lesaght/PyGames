from constants import EMPTY, PLAYER_O, PLAYER_X

WINNING_LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
)


def winning_line_for(board, player):
    """Return the three indices of a completed line for player, or None."""
    for line in WINNING_LINES:
        if all(board[index] == player for index in line):
            return line
    return None


class TicTacToe:
    def __init__(self):
        self.board = [EMPTY for _ in range(9)]
        self.current_winner = None
        self.winning_line = None

    def make_move(self, position, player):
        if (
            isinstance(position, int)
            and 0 <= position < len(self.board)
            and player in (PLAYER_X, PLAYER_O)
            and self.board[position] == EMPTY
            and self.current_winner is None
        ):
            self.board[position] = player
            line = winning_line_for(self.board, player)
            if line is not None:
                self.current_winner = player
                self.winning_line = line
            return True
        return False

    def check_winner(self, pos=None, player=None):
        """True if player has a full line. Position/player arguments are optional."""
        if player is not None:
            return winning_line_for(self.board, player) is not None
        return any(
            self.board[a] != EMPTY and self.board[a] == self.board[b] == self.board[c]
            for a, b, c in WINNING_LINES
        )

    def empty_squares(self):
        return EMPTY in self.board

    def num_empty_squares(self):
        return self.board.count(EMPTY)

    def available_moves(self):
        return [i for i, spot in enumerate(self.board) if spot == EMPTY]

    def reset(self):
        self.board = [EMPTY for _ in range(9)]
        self.current_winner = None
        self.winning_line = None
