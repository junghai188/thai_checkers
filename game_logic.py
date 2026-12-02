import random
import copy


def create_board():
    board = [[0 for _ in range(8)] for _ in range(8)]
    for r in range(2):
        for c in range(8):
            if (r + c) % 2 == 1:
                board[r][c] = -1
    for r in range(6, 8):
        for c in range(8):
            if (r + c) % 2 == 1:
                board[r][c] = 1
    return board


def get_piece_moves(board, r, c):
    piece = board[r][c]
    if piece == 0:
        return [], []

    player = 1 if piece > 0 else -1
    is_king = abs(piece) == 2
    normal_moves = []
    capture_moves = []

    dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    if not is_king:
        # ล็อกทิศทางเบี้ยธรรมดา: เดินหน้าได้อย่างเดียว และกินได้เฉพาะเดินหน้าเท่านั้น (ห้ามกินถอยหลัง)
        walk_dirs = [(-1, -1), (-1, 1)] if player == 1 else [(1, -1), (1, 1)]

        for dr, dc in walk_dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 8 and 0 <= nc < 8 and board[nr][nc] == 0:
                normal_moves.append(((r, c), (nr, nc), None))

        for dr, dc in walk_dirs:
            mr, mc = r + dr, c + dc
            jr, jc = r + 2 * dr, c + 2 * dc
            if 0 <= jr < 8 and 0 <= jc < 8:
                if board[mr][mc] * player < 0 and board[jr][jc] == 0:
                    capture_moves.append(((r, c), (jr, jc), (mr, mc)))
    else:
        # ตัวฮอส: เดินยาวได้ทั้ง 4 ทิศ (เดินหน้า-ถอยหลัง) และกินลงหลังตัวที่ถูกกิน 1 ช่อง
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            enemy_pos = None
            while 0 <= nr < 8 and 0 <= nc < 8:
                if board[nr][nc] == 0:
                    if enemy_pos is None:
                        normal_moves.append(((r, c), (nr, nc), None))
                    else:
                        capture_moves.append(((r, c), (nr, nc), enemy_pos))
                        break
                elif board[nr][nc] * player < 0 and enemy_pos is None:
                    enemy_pos = (nr, nc)
                else:
                    break
                nr += dr
                nc += dc

    return normal_moves, capture_moves


def get_all_valid_moves(board, player, must_use_piece=None):
    all_normal = []
    all_captures = []
    for r in range(8):
        for c in range(8):
            if must_use_piece and (r, c) != must_use_piece:
                continue
            if board[r][c] * player > 0:
                n_moves, c_moves = get_piece_moves(board, r, c)
                all_normal.extend(n_moves)
                all_captures.extend(c_moves)
    return all_captures if all_captures else all_normal


def apply_move(board, move):
    new_b = copy.deepcopy(board)
    start_pos, end_pos, captured = move
    sr, sc = start_pos
    er, ec = end_pos
    piece = new_b[sr][sc]
    new_b[sr][sc] = 0
    if captured:
        cr, cc = captured
        new_b[cr][cc] = 0

    promoted = False
    if piece == 1 and er == 0:
        piece = 2
        promoted = True
    elif piece == -1 and er == 7:
        piece = -2
        promoted = True
    new_b[er][ec] = piece

    can_continue = False
    if captured and not promoted:
        _, next_caps = get_piece_moves(new_b, er, ec)
        if next_caps:
            can_continue = True
    return new_b, can_continue


def evaluate_board(board):
    score = 0
    for r in range(8):
        for c in range(8):
            p = board[r][c]
            if p == -1:
                score += 10 + r
            elif p == -2:
                score += 35
            elif p == 1:
                score -= 10 + (7 - r)
            elif p == 2:
                score -= 35
    return score


def minimax(board, depth, alpha, beta, maximizing_bot):
    player = -1 if maximizing_bot else 1
    moves = get_all_valid_moves(board, player)
    if depth == 0 or not moves:
        return evaluate_board(board), None

    best_move = random.choice(moves)
    if maximizing_bot:
        max_eval = -9999
        for m in moves:
            next_b, _ = apply_move(board, m)
            ev, _ = minimax(next_b, depth - 1, alpha, beta, False)
            if ev > max_eval:
                max_eval = ev
                best_move = m
            alpha = max(alpha, ev)
            if beta <= alpha:
                break
        return max_eval, best_move
    else:
        min_eval = 9999
        for m in moves:
            next_b, _ = apply_move(board, m)
            ev, _ = minimax(next_b, depth - 1, alpha, beta, True)
            if ev < min_eval:
                min_eval = ev
                best_move = m
            beta = min(beta, ev)
            if beta <= alpha:
                break
        return min_eval, best_move


def get_bot_move(board, must_use_piece=None):
    moves = get_all_valid_moves(board, -1, must_use_piece)
    if not moves:
        return None
    if len(moves) == 1:
        first_move, = moves
        return first_move
    _, best = minimax(board, 2, -9999, 9999, True)
    return best if best else random.choice(moves)
