from constants import PLAYER_X, PLAYER_O, EMPTY


class AIPlayer:
    """Unbeatable Tic-Tac-Toe opponent based on minimax."""

    @staticmethod
    def get_move(game):
        available_moves = game.available_moves()
        if not available_moves:
            return None

        best_score = None
        best_move = available_moves[0]

        for move in available_moves:
            game.board[move] = PLAYER_O
            score = AIPlayer._minimax(game, depth=0, is_maximizing=False)
            game.board[move] = EMPTY

            if best_score is None or score > best_score:
                best_score = score
                best_move = move

        return best_move

    @staticmethod
    def _minimax(game, depth, is_maximizing):
        winner = AIPlayer._winner(game)
        if winner == PLAYER_O:
            return 10 - depth
        if winner == PLAYER_X:
            return depth - 10
        if EMPTY not in game.board:
            return 0

        if is_maximizing:
            best = -10
            for move in game.available_moves():
                game.board[move] = PLAYER_O
                best = max(best, AIPlayer._minimax(game, depth + 1, False))
                game.board[move] = EMPTY
            return best

        best = 10
        for move in game.available_moves():
            game.board[move] = PLAYER_X
            best = min(best, AIPlayer._minimax(game, depth + 1, True))
            game.board[move] = EMPTY
        return best

    @staticmethod
    def _winner(game):
        lines = (
            (0, 1, 2), (3, 4, 5), (6, 7, 8),
            (0, 3, 6), (1, 4, 7), (2, 5, 8),
            (0, 4, 8), (2, 4, 6),
        )
        for a, b, c in lines:
            if game.board[a] != EMPTY and game.board[a] == game.board[b] == game.board[c]:
                return game.board[a]
        return None
