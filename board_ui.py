import streamlit as st

def apply_board_css():
    # ล็อกสีช่องตารางทั้ง 64 ช่องให้สลับขาว-ดำอย่างแม่นยำ
    cell_rules = []
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                bg = "#FFFFFF"  # ช่องสีขาว
            else:
                bg = "#27272A"  # ช่องสีดำเข้ม (ช่วยให้ตัวหมากสีดำมีมิติชัดเจน)
            cell_rules.append(f"""
                .st-key-cell_{r}_{c} button {{
                    background-color: {bg} !important;
                }}
            """)

    st.markdown(f"""
    <style>
        /* กรอบนอกสุดของกระดาน */
        .st-key-checkerboard_box {{
            width: 520px !important;
            max-width: 100% !important;
            border: 4px solid #111111 !important;
            background-color: #111111 !important;
            padding: 0px !important;
            gap: 0px !important;
        }}

        /* ลบช่องว่างระหว่างแถวและคอลัมน์ทั้งหมด */
        .st-key-checkerboard_box [data-testid="stVerticalBlock"],
        .st-key-checkerboard_box [data-testid="stHorizontalBlock"] {{
            gap: 0px !important;
            row-gap: 0px !important;
            column-gap: 0px !important;
            margin: 0px !important;
            padding: 0px !important;
            flex-wrap: nowrap !important;
        }}

        /* บังคับให้แต่ละช่องกว้าง 12.5% (1 ใน 8) พอดีเป๊ะ */
        .st-key-checkerboard_box [data-testid="stColumn"],
        .st-key-checkerboard_box [data-testid="column"] {{
            flex: 1 1 12.5% !important;
            width: 12.5% !important;
            min-width: 0px !important;
            padding: 0px !important;
            margin: 0px !important;
        }}

        .st-key-checkerboard_box .stButton,
        .st-key-checkerboard_box [data-testid="stElementContainer"],
        .st-key-checkerboard_box .element-container {{
            margin: 0px !important;
            padding: 0px !important;
            width: 100% !important;
        }}

        /* ตีเส้นตารางและจัดตัวหมากให้อยู่กึ่งกลางช่อง */
        .st-key-checkerboard_box button {{
            height: 64px !important;
            min-height: 64px !important;
            width: 100% !important;
            border-radius: 0px !important;
            border: 1px solid #18181B !important;
            margin: 0px !important;
            padding: 0px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            box-shadow: none !important;
            opacity: 1 !important;
        }}

        .st-key-checkerboard_box button p {{
            margin: 0px !important;
            padding: 0px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            line-height: 1 !important;
        }}

        .st-key-checkerboard_box button:disabled {{
            opacity: 1 !important;
            cursor: default !important;
        }}

        {"".join(cell_rules)}

        /* ========================================== */
        /* ดีไซน์ตัวหมากสีขาว และ สีดำ แบบสมจริง        */
        /* ========================================== */

        /* 1. เบี้ยขาว (em) */
        .st-key-checkerboard_box button p em:not(:has(strong)) {{
            font-style: normal !important;
            color: transparent !important;
            width: 46px !important;
            height: 46px !important;
            border-radius: 50% !important;
            background: radial-gradient(circle at 35% 35%, #FFFFFF 0%, #E5E7EB 70%, #9CA3AF 100%) !important;
            border: 2px solid #D1D5DB !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.7), inset 0 0 0 4px rgba(255, 255, 255, 0.6) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}

        /* 2. เบี้ยดำ (strong) */
        .st-key-checkerboard_box button p strong:not(:has(em)) {{
            font-weight: normal !important;
            color: transparent !important;
            width: 46px !important;
            height: 46px !important;
            border-radius: 50% !important;
            background: radial-gradient(circle at 35% 35%, #52525B 0%, #18181B 65%, #000000 100%) !important;
            border: 2px solid #A1A1AA !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.85), inset 0 0 0 4px rgba(255, 255, 255, 0.12) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}

        /* 3. ฮอสขาว (del) */
        .st-key-checkerboard_box button p del {{
            text-decoration: none !important;
            color: #B45309 !important;
            font-size: 26px !important;
            width: 46px !important;
            height: 46px !important;
            border-radius: 50% !important;
            background: radial-gradient(circle at 35% 35%, #FFFFFF 0%, #FEF3C7 70%, #F59E0B 100%) !important;
            border: 2.5px solid #F59E0B !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.7) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}

        /* 4. ฮอสดำ (strong + em) */
        .st-key-checkerboard_box button p strong em,
        .st-key-checkerboard_box button p em strong {{
            font-style: normal !important;
            font-weight: normal !important;
            color: #FBBF24 !important;
            font-size: 26px !important;
            width: 46px !important;
            height: 46px !important;
            border-radius: 50% !important;
            background: radial-gradient(circle at 35% 35%, #52525B 0%, #18181B 65%, #000000 100%) !important;
            border: 2.5px solid #FBBF24 !important;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.85) !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}

        /* จุดบอกช่องปลายทางที่เดินได้ (code) */
        .st-key-checkerboard_box button p code {{
            background-color: #22C55E !important;
            color: transparent !important;
            width: 18px !important;
            height: 18px !important;
            border-radius: 50% !important;
            padding: 0px !important;
            border: none !important;
            box-shadow: 0 0 8px rgba(34, 197, 94, 0.8) !important;
            display: inline-block !important;
        }}

        /* ไฮไลต์ช่องที่กำลังคลิกเลือกตัวหมาก */
        .st-key-checkerboard_box button[kind="primary"] {{
            background-color: #1D4ED8 !important;
        }}
    </style>
    """, unsafe_allow_html=True)

def render_board(board, selected, dest_cells, game_over):
    symbols = {
        0: " ",
        1: "*W*",       # เบี้ยขาว
        2: "~~♛~~",   # ฮอสขาว
        -1: "**B**",    # เบี้ยดำ
        -2: "***♛***" # ฮอสดำ
    }
    clicked_cell = None

    with st.container(key="checkerboard_box"):
        for r in range(8):
            cols = st.columns(8)
            for c in range(8):
                with cols[c]:
                    piece = board[r][c]
                    is_dark = (r + c) % 2 == 1

                    if not is_dark:
                        label = " "
                    elif (r, c) in dest_cells:
                        label = "`•`"
                    else:
                        label = symbols[piece]

                    is_selected = (selected == (r, c))
                    btn_type = "primary" if is_selected else "secondary"

                    if st.button(
                        label,
                        key=f"cell_{r}_{c}",
                        disabled=(not is_dark or game_over),
                        type=btn_type,
                        use_container_width=True
                    ):
                        clicked_cell = (r, c)

    return clicked_cell
