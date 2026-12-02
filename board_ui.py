import json
import streamlit as st
import streamlit.components.v1 as components

def apply_board_css():
    st.markdown("""
    <style>
        div[data-testid="stTextInput"]:has(input[aria-label="move_bridge"]),
        div[data-testid="stElementContainer"]:has(input[aria-label="move_bridge"]),
        [class*="bridge_box"] {
            position: fixed !important;
            left: -9999px !important;
            top: -9999px !important;
            width: 1px !important;
            height: 1px !important;
            opacity: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }
    </style>
    """, unsafe_allow_html=True)

def render_board_fast(board, valid_moves, interactive=True, key_prefix="bot"):
    bridge_input_key = f"bridge_val_{key_prefix}"
    bridge_btn_key = f"bridge_btn_{key_prefix}"

    if bridge_input_key not in st.session_state:
        st.session_state[bridge_input_key] = ""

    completed_move = None
    if st.session_state.get(bridge_btn_key) and st.session_state.get(bridge_input_key):
        try:
            parts = [int(x) for x in st.session_state[bridge_input_key].split(",")]
            if len(parts) == 4:
                completed_move = ((parts[0], parts[1]), (parts[2], parts[3]))
        except ValueError:
            pass
        st.session_state[bridge_input_key] = ""

    board_json = json.dumps(board)
    moves_json = json.dumps([
        [[s[0], s[1]], [e[0], e[1]], [c[0], c[1]] if c else None]
        for s, e, c in valid_moves
    ])
    interactive_js = "true" if interactive else "false"
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0;
            padding: 0;
            background: transparent;
            display: flex;
            justify-content: flex-start;
            font-family: sans-serif;
            user-select: none;
        }}
        .board {{
            width: 500px;
            height: 500px;
            max-width: 95vw;
            max-height: 95vw;
            display: grid;
            grid-template-columns: repeat(8, 1fr);
            grid-template-rows: repeat(8, 1fr);
            border: 4px solid #111111;
            box-sizing: border-box;
            box-shadow: 0 6px 18px rgba(0,0,0,0.25);
        }}
        .cell {{
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            box-sizing: border-box;
            border: 0.5px solid #222222;
        }}
        .light {{ background-color: #FFFFFF; }}
        .dark {{ background-color: #27272A; }}
        .selected {{ background-color: #1D4ED8 !important; }}
        .movable {{ cursor: pointer; }}
        .movable:hover {{ filter: brightness(1.15); }}
        .dest {{ cursor: pointer; }}
        .dest::after {{
            content: "";
            width: 20px;
            height: 20px;
            background-color: #22C55E;
            border-radius: 50%;
            box-shadow: 0 0 10px #22C55E;
            display: block;
        }}
        .piece {{
            width: 74%;
            height: 74%;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            pointer-events: none;
        }}
        .white-piece {{
            background: radial-gradient(circle at 35% 35%, #FFFFFF 0%, #E5E7EB 70%, #9CA3AF 100%);
            border: 2px solid #D1D5DB;
            box-shadow: 0 4px 6px rgba(0,0,0,0.75), inset 0 0 0 4px rgba(255,255,255,0.6);
            color: #B45309;
        }}
        .black-piece {{
            background: radial-gradient(circle at 35% 35%, #52525B 0%, #18181B 65%, #000000 100%);
            border: 2px solid #A1A1AA;
            box-shadow: 0 4px 6px rgba(0,0,0,0.9), inset 0 0 0 4px rgba(255,255,255,0.12);
            color: #FBBF24;
        }}
        .king {{
            border: 2.5px solid #F59E0B !important;
        }}
    </style>
    </head>
    <body>
    <div id="board" class="board"></div>
    <script>
        const board = {board_json};
        const validMoves = {moves_json};
        const interactive = {interactive_js};
        let selected = null;
        let locked = false;

        const cells = Array.from({{ length: 8 }}, () => Array(8).fill(null));
        const renderedPiece = Array.from({{ length: 8 }}, () => Array(8).fill(null));

        // ซ่อนกล่องส่งข้อมูลด้วย opacity: 0 (ห้ามใช้ display: none เพื่อให้ระบบส่งค่าทำงานได้)
        function hideBridgeElements() {{
            try {{
                const parentDoc = window.parent.document;
                parentDoc.querySelectorAll('input[aria-label="move_bridge"]').forEach(inp => {{
                    const wrap = inp.closest('[data-testid="stElementContainer"]') || inp.closest('[data-testid="stTextInput"]');
                    if (wrap) {{
                        wrap.style.position = 'fixed';
                        wrap.style.left = '-9999px';
                        wrap.style.opacity = '0';
                        wrap.style.height = '0px';
                        wrap.style.overflow = 'hidden';
                    }}
                }});
                parentDoc.querySelectorAll('button').forEach(btn => {{
                    if (btn.innerText.trim() === 'submit_move_bridge') {{
                        const wrap = btn.closest('[data-testid="stElementContainer"]') || btn.closest('[data-testid="stButton"]');
                        if (wrap) {{
                            wrap.style.position = 'fixed';
                            wrap.style.left = '-9999px';
                            wrap.style.opacity = '0';
                            wrap.style.height = '0px';
                            wrap.style.overflow = 'hidden';
                        }}
                    }}
                }});
            }} catch (e) {{}}
        }}

        hideBridgeElements();
        const observer = new MutationObserver(hideBridgeElements);
        observer.observe(window.parent.document.body, {{ childList: true, subtree: true }});

        function sendMoveToPython(sr, sc, er, ec) {{
            if (locked) return;
            locked = true;
            const moveStr = `${{sr}},${{sc}},${{er}},${{ec}}`;
            const parentDoc = window.parent.document;
            const input = parentDoc.querySelector('input[aria-label="move_bridge"]');
            if (input) {{
                const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;
                setter.call(input, moveStr);
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                input.dispatchEvent(new Event('change', {{ bubbles: true }}));
                // จำลองการกดปุ่ม Enter เพื่อยืนยันค่าลงในระบบ Python ทันที
                input.dispatchEvent(new KeyboardEvent('keydown', {{
                    key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true
                }}));
                setTimeout(() => {{
                    const btns = Array.from(parentDoc.querySelectorAll('button'));
                    const targetBtn = btns.find(b => b.innerText.trim() === 'submit_move_bridge');
                    if (targetBtn) targetBtn.click();
                }}, 50);
            }}
        }}

        function initBoard() {{
            const container = document.getElementById('board');
            for (let r = 0; r < 8; r++) {{
                for (let c = 0; c < 8; c++) {{
                    const cell = document.createElement('div');
                    const isDark = (r + c) % 2 === 1;
                    cell.className = 'cell ' + (isDark ? 'dark' : 'light');
                    if (isDark) {{
                        cell.onclick = () => handleCellClick(r, c);
                    }}
                    container.appendChild(cell);
                    cells[r][c] = cell;
                }}
            }}
            updateChangedCells();
        }}

        function updateChangedCells() {{
            const movableSet = new Set(validMoves.map(m => `${{m[0][0]}},${{m[0][1]}}`));
            const destSet = new Set(
                selected
                ? validMoves.filter(m => m[0][0] === selected[0] && m[0][1] === selected[1]).map(m => `${{m[1][0]}},${{m[1][1]}}`)
                : []
            );

            for (let r = 0; r < 8; r++) {{
                for (let c = 0; c < 8; c++) {{
                    if ((r + c) % 2 === 0) continue;

                    const cell = cells[r][c];
                    const key = `${{r}},${{c}}`;

                    const isSel = selected && selected[0] === r && selected[1] === c;
                    const isMov = interactive && !locked && movableSet.has(key);
                    const isDst = interactive && !locked && destSet.has(key);

                    cell.classList.toggle('selected', Boolean(isSel));
                    cell.classList.toggle('movable', Boolean(isMov));
                    cell.classList.toggle('dest', Boolean(isDst));

                    const p = board[r][c];
                    if (renderedPiece[r][c] !== p) {{
                        cell.innerHTML = '';
                        if (p !== 0) {{
                            const pieceEl = document.createElement('div');
                            pieceEl.className = 'piece ' + (p > 0 ? 'white-piece' : 'black-piece') + (Math.abs(p) === 2 ? ' king' : '');
                            if (Math.abs(p) === 2) pieceEl.innerText = '♛';
                            cell.appendChild(pieceEl);
                        }}
                        renderedPiece[r][c] = p;
                    }}
                }}
            }}
        }}

        function handleCellClick(r, c) {{
            if (!interactive || locked) return;
            const key = `${{r}},${{c}}`;
            const movableSet = new Set(validMoves.map(m => `${{m[0][0]}},${{m[0][1]}}`));

            if (movableSet.has(key)) {{
                selected = [r, c];
                updateChangedCells();
                return;
            }}

            if (selected) {{
                const moveObj = validMoves.find(
                    m => m[0][0] === selected[0] && m[0][1] === selected[1] && m[1][0] === r && m[1][1] === c
                );
                if (moveObj) {{
                    const [sr, sc] = selected;
                    const cap = moveObj[2];

                    let movingPiece = board[sr][sc];
                    if (movingPiece === 1 && r === 0) movingPiece = 2;
                    if (movingPiece === -1 && r === 7) movingPiece = -2;

                    board[sr][sc] = 0;
                    board[r][c] = movingPiece;
                    if (cap) board[cap[0]][cap[1]] = 0;

                    selected = null;
                    updateChangedCells();
                    sendMoveToPython(sr, sc, r, c);
                }}
            }}
        }}

        initBoard();
    </script>
    </body>
    </html>
    """
    components.html(html_code, height=515, width=515)

    with st.container(key=f"bridge_box_{key_prefix}"):
        st.text_input("move_bridge", key=bridge_input_key, label_visibility="collapsed")
        st.button("submit_move_bridge", key=bridge_btn_key)

    return completed_move
