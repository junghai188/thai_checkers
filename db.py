import sqlite3
import hashlib
import json

DB_NAME = "checkers_rank.db"

RANKS = [
    (2000, "👑 ปรมาจารย์หมากฮอส (Grandmaster)"),
    (1600, "💎 เพชร (Diamond)"),
    (1300, "🥇 ทอง (Gold)"),
    (1100, "🥈 เงิน (Silver)"),
    (0,    "🥉 ทองแดง (Bronze)")
]

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_rank_title(elo):
    for threshold, title in RANKS:
        if elo >= threshold:
            return title
    return "🥉 ทองแดง (Bronze)"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # เช็กว่าตารางเก่ามีคอลัมน์ password_hash หรือไม่ ถ้าไม่มีให้สร้างใหม่ทับเลย
    c.execute("PRAGMA table_info(players)")
    cols = [info[1] for info in c.fetchall()]
    if cols and "password_hash" not in cols:
        c.execute("DROP TABLE players")

    c.execute("""
        CREATE TABLE IF NOT EXISTS players (
            name TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            elo INTEGER DEFAULT 1000,
            rank_title TEXT DEFAULT '🥉 ทองแดง (Bronze)'
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS challenges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            challenger TEXT NOT NULL,
            challenged TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            match_id INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS online_matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            white_player TEXT NOT NULL,
            black_player TEXT NOT NULL,
            board_json TEXT NOT NULL,
            turn INTEGER DEFAULT 1,
            chain_piece_json TEXT,
            winner TEXT,
            recorded INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

def register_player(name, password):
    init_db()
    clean_name = name.strip()
    if not clean_name or not password:
        return False, "กรุณากรอกทั้งชื่อผู้ใช้และรหัสผ่าน"
    if clean_name == "บอท AI":
        return False, "ไม่สามารถใช้ชื่อ 'บอท AI' ได้"

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name FROM players WHERE name = ?", (clean_name,))
    if c.fetchone():
        conn.close()
        return False, f"ชื่อ '{clean_name}' มีคนใช้แล้ว กรุณาตั้งชื่ออื่น"

    c.execute(
        "INSERT INTO players (name, password_hash, wins, losses, elo, rank_title) VALUES (?, ?, 0, 0, 1000, ?)",
        (clean_name, hash_password(password), get_rank_title(1000))
    )
    conn.commit()
    conn.close()
    return True, f"สมัครสมาชิก '{clean_name}' สำเร็จ!"

def verify_login(name, password):
    init_db()
    clean_name = name.strip()
    if not clean_name or not password:
        return False, "กรุณากรอกชื่อผู้ใช้และรหัสผ่าน"

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT password_hash FROM players WHERE name = ?", (clean_name,))
    row = c.fetchone()
    conn.close()

    if not row:
        return False, "ไม่พบชื่อผู้ใช้นี้ในระบบ"
    saved_hash, = row
    if saved_hash != hash_password(password):
        return False, "รหัสผ่านไม่ถูกต้อง"
    return True, f"ยินดีต้อนรับ {clean_name}!"

def send_challenge(challenger, challenged):
    init_db()
    target = challenged.strip()
    if not target:
        return False, "กรุณาพิมพ์ชื่อผู้เล่นที่ต้องการท้า"
    if target == challenger:
        return False, "ไม่สามารถท้าตัวเองได้"

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name FROM players WHERE name = ?", (target,))
    if not c.fetchone():
        conn.close()
        return False, f"ไม่พบชื่อผู้เล่น '{target}' ในระบบ"

    c.execute("UPDATE challenges SET status = 'cancelled' WHERE challenger = ? AND status = 'pending'", (challenger,))
    c.execute("INSERT INTO challenges (challenger, challenged, status) VALUES (?, ?, 'pending')", (challenger, target))
    conn.commit()
    conn.close()
    return True, f"ส่งคำท้าไปยัง '{target}' เรียบร้อย! รออีกฝ่ายกดรับคำท้า..."

def get_incoming_challenges(username):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, challenger FROM challenges WHERE challenged = ? AND status = 'pending' ORDER BY id DESC", (username,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_accepted_challenge_for_challenger(username):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, match_id FROM challenges WHERE challenger = ? AND status = 'accepted' ORDER BY id DESC LIMIT 1", (username,))
    row = c.fetchone()
    if row:
        cid, mid = row
        c.execute("UPDATE challenges SET status = 'started' WHERE id = ?", (cid,))
        conn.commit()
        conn.close()
        return mid
    conn.close()
    return None

def respond_challenge(challenge_id, accept, initial_board):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    if not accept:
        c.execute("UPDATE challenges SET status = 'declined' WHERE id = ?", (challenge_id,))
        conn.commit()
        conn.close()
        return None

    c.execute("SELECT challenger, challenged FROM challenges WHERE id = ?", (challenge_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        return None
    challenger, challenged = row

    c.execute(
        "INSERT INTO online_matches (white_player, black_player, board_json, turn, chain_piece_json, winner, recorded) VALUES (?, ?, ?, 1, NULL, NULL, 0)",
        (challenger, challenged, json.dumps(initial_board))
    )
    match_id = c.lastrowid
    c.execute("UPDATE challenges SET status = 'accepted', match_id = ? WHERE id = ?", (match_id, challenge_id))
    conn.commit()
    conn.close()
    return match_id

def get_online_match(match_id):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT white_player, black_player, board_json, turn, chain_piece_json, winner, recorded FROM online_matches WHERE id = ?", (match_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    wp, bp, b_json, turn, cp_json, winner, recorded = row
    cp = tuple(json.loads(cp_json)) if cp_json else None
    return {
        "white": wp,
        "black": bp,
        "board": json.loads(b_json),
        "turn": turn,
        "chain_piece": cp,
        "winner": winner,
        "recorded": recorded
    }

def update_online_match(match_id, board, turn, chain_piece, winner=None):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    cp_json = json.dumps(list(chain_piece)) if chain_piece else None
    c.execute(
        "UPDATE online_matches SET board_json = ?, turn = ?, chain_piece_json = ?, winner = ? WHERE id = ?",
        (json.dumps(board), turn, cp_json, winner, match_id)
    )
    conn.commit()
    conn.close()

def finalize_online_match(match_id, winner_name, loser_name):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT recorded FROM online_matches WHERE id = ?", (match_id,))
    row = c.fetchone()
    if row:
        rec, = row
        if rec == 0:
            c.execute("UPDATE online_matches SET recorded = 1, winner = ? WHERE id = ?", (winner_name, match_id))
            conn.commit()
            conn.close()
            record_match(winner_name, loser_name, is_bot_match=False)
            return
    conn.close()

def record_match(winner_name, loser_name, is_bot_match=False):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    if is_bot_match:
        if winner_name != "บอท AI":
            c.execute("UPDATE players SET wins = wins + 1, elo = elo + 10 WHERE name = ?", (winner_name,))
        elif loser_name != "บอท AI":
            c.execute("UPDATE players SET losses = losses + 1, elo = MAX(100, elo - 5) WHERE name = ?", (loser_name,))
    else:
        c.execute("SELECT elo FROM players WHERE name = ?", (winner_name,))
        cur_w, = c.fetchone()
        w_elo = cur_w + 25

        c.execute("SELECT elo FROM players WHERE name = ?", (loser_name,))
        cur_l, = c.fetchone()
        l_elo = max(100, cur_l - 15)

        c.execute(
            "UPDATE players SET wins = wins + 1, elo = ?, rank_title = ? WHERE name = ?",
            (w_elo, get_rank_title(w_elo), winner_name)
        )
        c.execute(
            "UPDATE players SET losses = losses + 1, elo = ?, rank_title = ? WHERE name = ?",
            (l_elo, get_rank_title(l_elo), loser_name)
        )

    conn.commit()
    conn.close()

def get_leaderboard():
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name, rank_title, elo, wins, losses FROM players ORDER BY elo DESC, wins DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def ensure_user_exists(username):
    if not username or username == "บอท AI":
        return
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "INSERT OR IGNORE INTO players (name, password_hash, wins, losses, elo, rank_title) VALUES (?, ?, 0, 0, 1000, ?)",
        (username.strip(), hash_password("1234"), get_rank_title(1000))
    )
    conn.commit()
    conn.close()

def get_other_players(current_user):
    init_db()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name FROM players WHERE name != ? ORDER BY elo DESC", (current_user,))
    rows = [r[0] for r in c.fetchall()]
    conn.close()
    return rows
