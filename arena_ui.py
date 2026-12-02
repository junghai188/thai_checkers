import streamlit as st
from db import (
    record_match, get_leaderboard,
    get_online_match, update_online_match, finalize_online_match
)
from game_logic import get_all_valid_moves, apply_move
from board_ui import render_board_fast, render_instant_bot_board

def render_online_arena():
    match = get_online_match(st.session_state.active_match_id)
    if not match:
        st.error("ไม่พบห้องแข่งขันนี้")
        return

    wp, bp = match["white"], match["black"]
    board, turn = match["board"], match["turn"]
    chain_piece, winner = match["chain_piece"], match["winner"]

    my_side = 1 if st.session_state.user == wp else -1
    side_label = "ฝ่ายขาว (ล่าง)" if my_side == 1 else "ฝ่ายดำ (บน)"
    st.subheader(f"⚔️ ห้องแข่งออนไลน์: {wp} 🆚 {bp}")
    st.caption(f"คุณเล่นเป็น: **{side_label}**")

    valid_moves = get_all_valid_moves(board, turn, chain_piece)

    if not valid_moves and not winner:
        winner = bp if turn == 1 else wp
        loser = wp if turn == 1 else bp
        finalize_online_match(st.session_state.active_match_id, winner, loser)

    is_my_turn = (turn == my_side and not winner)

    if winner:
        st.success(f"🏆 จบการแข่งขัน! ผู้ชนะคือ **{winner}** (+25 ELO และอัปเดตยศแล้ว!)")
    elif is_my_turn:
        must_eat = any(m[2] is not None for m in valid_moves)
        st.info(f"🟢 **ตาของคุณเดินแล้ว!** {'— บังคับกิน!' if must_eat else ''}")
    else:
        opp = bp if turn == -1 else wp
        st.warning(f"⏳ กำลังรอ **{opp}** เดินหมาก... (หน้าจอจะอัปเดตทันทีเมื่ออีกฝ่ายเดิน)")

    def handle_online_move(start_pos, end_pos):
        chosen_move = next((m for m in valid_moves if m[0] == start_pos and m[1] == end_pos), None)
        if chosen_move:
            new_b, can_cont = apply_move(board, chosen_move)
            if can_cont:
                update_online_match(st.session_state.active_match_id, new_b, turn, end_pos)
            else:
                update_online_match(st.session_state.active_match_id, new_b, turn * -1, None)

    render_board_fast(
        board,
        valid_moves if is_my_turn else [],
        on_move_callback=handle_online_move if is_my_turn else None,
        interactive=is_my_turn,
        key_prefix=f"online_{st.session_state.active_match_id}_{turn}_{len(str(board))}"
    )

    if not is_my_turn and not winner:
        @st.fragment(run_every=2)
        def wait_for_opponent():
            latest = get_online_match(st.session_state.active_match_id)
            if latest and (latest["turn"] == my_side or latest["winner"]):
                st.rerun()
        wait_for_opponent()

def render_bot_arena():
    st.subheader("🤖 โหมดซ้อมกับบอท AI (เพิ่ม ELO แต่ไม่เลื่อนยศ)")
    if "bot_game_seq" not in st.session_state:
        st.session_state.bot_game_seq = 1

    def handle_bot_game_over(player_won):
        p1_name = st.session_state.user
        if player_won:
            record_match(p1_name, "บอท AI", is_bot_match=True)
        else:
            record_match("บอท AI", p1_name, is_bot_match=True)
        st.session_state.recorded = False
        st.session_state.bot_game_seq += 1
        st.rerun()

    render_instant_bot_board(st.session_state.bot_game_seq, handle_bot_game_over)

def render_leaderboard():
    st.subheader("🏆 ตารางอันดับผู้เล่น")
    st.caption("⚔️ ท้าออนไลน์: +25 ELO (เลื่อนยศ) | 🤖 แข่งบอท: +10 ELO (ยศคงเดิม)")
    
    leaders = get_leaderboard()
    if not leaders:
        st.warning("ยังไม่มีสถิติการเล่น สมัครสมาชิกและเล่นให้จบ 1 เกมเพื่อขึ้นอันดับ")
    else:
        rank_data = []
        for idx, (name, rank_title, elo, wins, losses) in enumerate(leaders, start=1):
            medal = "🥇" if idx == 1 else ("🥈" if idx == 2 else ("🥉" if idx == 3 else f"#{idx}"))
            rank_data.append({
                "ที่": medal,
                "ชื่อ": name,
                "ยศ": rank_title,
                "ELO": elo,
                "ชนะ": wins,
                "แพ้": losses
            })
        st.dataframe(rank_data, use_container_width=True, hide_index=True)
