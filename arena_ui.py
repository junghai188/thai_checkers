import streamlit as st
from db import (
    record_match, get_leaderboard,
    get_online_match, update_online_match, finalize_online_match
)
from game_logic import get_all_valid_moves, apply_move, get_bot_move
from board_ui import render_board


@st.fragment(run_every=2)
def render_online_arena():
    match = get_online_match(st.session_state.active_match_id)
    if not match:
        st.error("ไม่พบห้องแข่งขันนี้")
        return

    wp = match["white"]
    bp = match["black"]
    board = match["board"]
    turn = match["turn"]
    chain_piece = match["chain_piece"]
    winner = match["winner"]

    my_side = 1 if st.session_state.user == wp else -1
    side_label = "ฝ่ายขาว (ล่าง)" if my_side == 1 else "ฝ่ายดำ (บน)"
    st.subheader(f"⚔️ ห้องแข่งออนไลน์: {wp} 🆚 {bp}")
    st.caption(f"คุณเล่นเป็น: **{side_label}**")

    valid_moves = get_all_valid_moves(board, turn, chain_piece)

    if not valid_moves and not winner:
        winner = bp if turn == 1 else wp
        loser = wp if turn == 1 else bp
        finalize_online_match(st.session_state.active_match_id, winner, loser)

    if winner:
        st.success(f"🏆 จบการแข่งขัน! ผู้ชนะคือ **{winner}** (+25 ELO และอัปเดตยศแล้ว!)")
    else:
        if turn == my_side:
            must_eat = any(m[2] is not None for m in valid_moves)
            st.info(f"🟢 **ตาของคุณเดินแล้ว!** {'— บังคับกิน!' if must_eat else ''}")
        else:
            opp = bp if turn == -1 else wp
            st.warning(f"⏳ กำลังรอ **{opp}** เดินหมาก...")

    movable_pieces = set(m[0] for m in valid_moves) if (turn == my_side and not winner) else set()
    dest_cells = [m[1] for m in valid_moves if m[0] == st.session_state.selected] if (
                turn == my_side and not winner) else []

    clicked = render_board(board, st.session_state.selected, dest_cells,
                           game_over=(winner is not None or turn != my_side))

    # ไม่เรียก st.rerun() เพื่อให้รีเฟรชเฉพาะกรอบกระดาน (เร็วขึ้นมาก)
    if clicked and turn == my_side and not winner:
        if clicked in movable_pieces:
            st.session_state.selected = clicked
        elif clicked in dest_cells and st.session_state.selected:
            chosen_move = next(m for m in valid_moves if m[0] == st.session_state.selected and m[1] == clicked)
            new_b, can_cont = apply_move(board, chosen_move)
            if can_cont:
                st.session_state.selected = clicked
                update_online_match(st.session_state.active_match_id, new_b, turn, clicked)
            else:
                st.session_state.selected = None
                update_online_match(st.session_state.active_match_id, new_b, turn * -1, None)


@st.fragment
def render_bot_arena():
    st.subheader("🤖 โหมดซ้อมกับบอท AI (เพิ่ม ELO แต่ไม่เลื่อนยศ)")
    p1_name = st.session_state.user
    p2_name = "บอท AI"

    valid_moves = get_all_valid_moves(st.session_state.board, st.session_state.turn, st.session_state.chain_piece)
    movable_pieces = set(m[0] for m in valid_moves)
    dest_cells = [m[1] for m in valid_moves if m[0] == st.session_state.selected]

    clicked = render_board(st.session_state.board, st.session_state.selected, dest_cells,
                           st.session_state.winner is not None)

    # ประมวลผลการคลิกของผู้เล่น + ให้บอทเดินสวนกลับทันทีในรอบเดียว
    if clicked and not st.session_state.winner and st.session_state.turn == 1:
        if clicked in movable_pieces:
            st.session_state.selected = clicked
            st.rerun(scope="fragment")
        elif clicked in dest_cells and st.session_state.selected:
            chosen_move = next(m for m in valid_moves if m[0] == st.session_state.selected and m[1] == clicked)
            new_b, can_cont = apply_move(st.session_state.board, chosen_move)
            st.session_state.board = new_b
            if can_cont:
                st.session_state.selected = clicked
                st.session_state.chain_piece = clicked
            else:
                st.session_state.selected = None
                st.session_state.chain_piece = None
                st.session_state.turn = -1

                # บอท AI เดินทันทีโดยไม่ต้องรอโหลดหน้าใหม่ซ้ำ
                while st.session_state.turn == -1:
                    bot_move = get_bot_move(st.session_state.board, st.session_state.chain_piece)
                    if not bot_move:
                        break
                    new_b, bot_cont = apply_move(st.session_state.board, bot_move)
                    st.session_state.board = new_b
                    if bot_cont:
                        st.session_state.chain_piece = bot_move[1]
                    else:
                        st.session_state.chain_piece = None
                        st.session_state.turn = 1
            st.rerun(scope="fragment")

    # อัปเดตสถานะหลังเดินเสร็จ
    valid_moves = get_all_valid_moves(st.session_state.board, st.session_state.turn, st.session_state.chain_piece)
    if not valid_moves and not st.session_state.winner:
        st.session_state.winner = p2_name if st.session_state.turn == 1 else p1_name
        loser = p1_name if st.session_state.turn == 1 else p2_name
        if not st.session_state.recorded:
            record_match(st.session_state.winner, loser, is_bot_match=True)
            st.session_state.recorded = True

    if st.session_state.winner:
        st.success(f"🏆 จบเกม! ผู้ชนะคือ **{st.session_state.winner}** (ท้าแข่งออนไลน์เพื่อปลดล็อกเลื่อนยศ!)")
    else:
        must_eat = any(m[2] is not None for m in valid_moves)
        st.info(f"⚪ ตาของ: **{p1_name}** {'— บังคับกิน!' if must_eat else ''}")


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
