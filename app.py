import streamlit as st
from db import (
    init_db, register_player, verify_login,
    send_challenge, get_incoming_challenges,
    get_accepted_challenge_for_challenger, respond_challenge
)
from game_logic import create_board
from board_ui import apply_board_css, render_board
from arena_ui import render_online_arena, render_bot_arena, render_leaderboard

st.set_page_config(page_title="หมากฮอสไทย ออนไลน์", page_icon="♟️", layout="wide")
init_db()
apply_board_css()

if "user" not in st.session_state:
    st.session_state.user = None
if "active_match_id" not in st.session_state:
    st.session_state.active_match_id = None

if "board" not in st.session_state:
    st.session_state.board = create_board()
    st.session_state.turn = 1
    st.session_state.selected = None
    st.session_state.chain_piece = None
    st.session_state.winner = None
    st.session_state.recorded = False

def reset_bot_game():
    st.session_state.board = create_board()
    st.session_state.turn = 1
    st.session_state.selected = None
    st.session_state.chain_piece = None
    st.session_state.winner = None
    st.session_state.recorded = False

# ==========================================
# แถบเมนูด้านซ้าย: Login / Register & ระบบท้าออนไลน์
# ==========================================
with st.sidebar:
    st.title("♟️ หมากฮอสไทย")

    if not st.session_state.user:
        auth_choice = st.radio("เลือกเมนู:", ["🔑 เข้าสู่ระบบ", "📝 สมัครสมาชิกใหม่"], horizontal=True)

        if auth_choice == "🔑 เข้าสู่ระบบ":
            with st.form("login_form"):
                l_name = st.text_input("ชื่อผู้ใช้:")
                l_pass = st.text_input("รหัสผ่าน:", type="password")
                submitted_login = st.form_submit_button("เข้าสู่ระบบ", use_container_width=True, type="primary")
                if submitted_login:
                    ok, msg = verify_login(l_name, l_pass)
                    if ok:
                        st.session_state.user = l_name.strip()
                        reset_bot_game()
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            with st.form("register_form"):
                r_name = st.text_input("ตั้งชื่อผู้ใช้ใหม่ (ไม่ต้องใช้ Gmail):")
                r_pass = st.text_input("ตั้งรหัสผ่าน:", type="password")
                submitted_reg = st.form_submit_button("ยืนยันสมัครสมาชิก", use_container_width=True, type="primary")
                if submitted_reg:
                    ok, msg = register_player(r_name, r_pass)
                    if ok:
                        # สมัครเสร็จแล้วล็อกอินเข้าเล่นให้ทันที
                        st.session_state.user = r_name.strip()
                        reset_bot_game()
                        st.rerun()
                    else:
                        st.warning(msg)
    else:
        st.success(f"👤 ผู้ใช้: **{st.session_state.user}**")
        if st.button("🚪 ออกจากระบบ", use_container_width=True):
            st.session_state.user = None
            st.session_state.active_match_id = None
            reset_bot_game()
            st.rerun()

        st.divider()

        if st.session_state.active_match_id:
            if st.button("🔙 ออกจากห้องแข่งออนไลน์", use_container_width=True, type="primary"):
                st.session_state.active_match_id = None
                st.session_state.selected = None
                st.rerun()
        else:
            st.subheader("🌐 ท้าแข่งออนไลน์ (เลื่อนยศ)")
            target_name = st.text_input("พิมพ์ชื่อคู่แข่งที่ต้องการท้า:", placeholder="เช่น ต้นกล้า, เซียนฮอส...")
            if st.button("⚔️ ส่งคำท้าไปยังเครื่องเพื่อน", use_container_width=True, type="primary"):
                ok, msg = send_challenge(st.session_state.user, target_name)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

            @st.fragment(run_every=3)
            def challenge_notifier():
                incoming = get_incoming_challenges(st.session_state.user)
                for cid, challenger in incoming:
                    st.warning(f"🔥 **{challenger}** ท้าคุณแข่งหมากฮอส!")
                    c_acc, c_dec = st.columns(2)
                    with c_acc:
                        if st.button("✅ รับคำท้า", key=f"acc_{cid}", use_container_width=True):
                            mid = respond_challenge(cid, True, create_board())
                            if mid:
                                st.session_state.active_match_id = mid
                                st.session_state.selected = None
                                st.rerun()
                    with c_dec:
                        if st.button("❌ ปฏิเสธ", key=f"dec_{cid}", use_container_width=True):
                            respond_challenge(cid, False, None)
                            st.rerun()

                accepted_mid = get_accepted_challenge_for_challenger(st.session_state.user)
                if accepted_mid:
                    st.session_state.active_match_id = accepted_mid
                    st.session_state.selected = None
                    st.rerun()

            challenge_notifier()

            st.divider()
            if st.button("🤖 เริ่มเกมใหม่กับบอท AI", use_container_width=True):
                reset_bot_game()
                st.rerun()

# ==========================================
# พื้นที่หลัก
# ==========================================
col_board, col_rank = st.columns([1.2, 1])

with col_board:
    if not st.session_state.user:
        st.subheader("🏁 กระดานหมากฮอสไทย")
        st.warning("👈 กรุณา **เข้าสู่ระบบ** หรือ **สมัครสมาชิกใหม่** ที่แถบเมนูด้านซ้ายก่อนครับ")
        render_board(st.session_state.board, None, [], game_over=True)
    elif st.session_state.active_match_id:
        render_online_arena()
    else:
        render_bot_arena()

with col_rank:
    render_leaderboard()
