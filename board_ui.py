import json
import streamlit as st
import streamlit.components.v1 as components

def apply_board_css():
    st.markdown("""
    <style>
        [class*="st-key-hidden_bridge"] {
            position: fixed !important; left: -9999px !important; top: -9999px !important;
            width: 1px !important; height: 1px !important; opacity: 0 !important;
            overflow: hidden !important; pointer-events: none !important;
        }
    </style>
    """, unsafe_allow_html=True)

def _bridge_widget(key_prefix, callback_fn):
    in_key = f"bridge_in_{key_prefix}"

    def _on_change():
        val = st.session_state.get(in_key, "")
        if val and callback_fn:
            st.session_state[in_key] = ""
            callback_fn(val)

    with st.container(key=f"hidden_bridge_{key_prefix}"):
        st.text_input("py_bridge_in", key=in_key, on_change=_on_change, label_visibility="collapsed")

def render_instant_bot_board(game_id, on_game_over):
    _bridge_widget(f"bot_{game_id}", lambda res: on_game_over(res == "win") if res in ("win", "loss") else None)

    html_code = f"""
    <!DOCTYPE html><html><head><style>
        body {{ margin: 0; padding: 0; background: transparent; font-family: sans-serif; user-select: none; }}
        .status-bar {{ width: 450px; max-width: 95vw; padding: 10px 14px; margin-bottom: 10px; border-radius: 8px; font-weight: bold; font-size: 15px; background: #EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE; box-sizing: border-box; }}
        .status-win {{ background: #DCFCE7; color: #166534; border-color: #86EFAC; }}
        .status-loss {{ background: #FEE2E2; color: #991B1B; border-color: #FCA5A5; }}
        .board {{ width: 450px; height: 450px; max-width: 95vw; max-height: 95vw; display: grid; grid-template-columns: repeat(8, 1fr); grid-template-rows: repeat(8, 1fr); border: 4px solid #111; box-sizing: border-box; }}
        .cell {{ display: flex; align-items: center; justify-content: center; border: 0.5px solid #222; }}
        .light {{ background: #FFF; }} .dark {{ background: #27272A; }}
        .selected {{ background: #1D4ED8 !important; }}
        .last-move {{ box-shadow: inset 0 0 0 3px rgba(250, 204, 21, 0.65); }}
        .movable, .dest {{ cursor: pointer; }}
        .dest::after {{ content: ""; width: 18px; height: 18px; background: #22C55E; border-radius: 50%; box-shadow: 0 0 8px #22C55E; }}
        .piece {{ width: 74%; height: 74%; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 22px; pointer-events: none; }}
        .white-piece {{ background: radial-gradient(circle at 35% 35%, #FFF 0%, #E5E7EB 70%, #9CA3AF 100%); border: 2px solid #D1D5DB; color: #B45309; }}
        .black-piece {{ background: radial-gradient(circle at 35% 35%, #52525B 0%, #18181B 65%, #000 100%); border: 2px solid #A1A1AA; color: #FBBF24; }}
        .king {{ border: 2.5px solid #F59E0B !important; }}
    </style></head><body>
    <div id="status" class="status-bar">⚪ ตาของคุณเดิน (ฝ่ายขาว)</div><div id="board" class="board"></div>
    <script>
        let board = Array.from({{ length: 8 }}, () => Array(8).fill(0));
        for (let r = 0; r < 2; r++) for (let c = 0; c < 8; c++) if ((r + c) % 2 === 1) board[r][c] = -1;
        for (let r = 6; r < 8; r++) for (let c = 0; c < 8; c++) if ((r + c) % 2 === 1) board[r][c] = 1;
        let turn = 1, selected = null, chainPiece = null, lastMoveCells = [], gameOver = false;
        const cells = Array.from({{ length: 8 }}, () => Array(8).fill(null));
        const renderedPiece = Array.from({{ length: 8 }}, () => Array(8).fill(null));
        function hideBridge() {{
            try {{ window.parent.document.querySelectorAll('[class*="st-key-hidden_bridge"]').forEach(el => {{ el.style.position = 'fixed'; el.style.left = '-9999px'; el.style.opacity = '0'; }}); }} catch (e) {{}}
        }}
        hideBridge(); new MutationObserver(hideBridge).observe(window.parent.document.body, {{ childList: true, subtree: true }});

        function sendToPython(payload) {{
            const doc = window.parent.document;
            const inputs = doc.querySelectorAll('input[aria-label="py_bridge_in"]');
            const input = inputs[inputs.length - 1];
            if (input) {{
                const lastVal = input.value;
                Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set.call(input, payload);
                if (input._valueTracker) input._valueTracker.setValue(lastVal);
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                input.dispatchEvent(new Event('change', {{ bubbles: true }}));
                setTimeout(() => {{
                    input.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }}));
                    input.blur();
                }}, 30);
            }}
        }}

        function getPieceMoves(b, r, c) {{
            const p = b[r][c]; if (p === 0) return [[], []];
            const player = p > 0 ? 1 : -1, isKing = Math.abs(p) === 2, normals = [], captures = [];
            if (!isKing) {{
                for (const [dr, dc] of (player === 1 ? [[-1,-1], [-1,1]] : [[1,-1], [1,1]])) {{
                    const nr = r + dr, nc = c + dc, mr = r + dr, mc = c + dc, jr = r + 2*dr, jc = c + 2*dc;
                    if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === 0) normals.push([[r, c], [nr, nc], null]);
                    if (jr >= 0 && jr < 8 && jc >= 0 && jc < 8 && b[mr][mc] * player < 0 && b[jr][jc] === 0) captures.push([[r, c], [jr, jc], [mr, mc]]);
                }}
            }} else {{
                for (const [dr, dc] of [[-1,-1], [-1,1], [1,-1], [1,1]]) {{
                    let nr = r + dr, nc = c + dc, enemy = null;
                    while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {{
                        if (b[nr][nc] === 0) {{ if (!enemy) normals.push([[r, c], [nr, nc], null]); else {{ captures.push([[r, c], [nr, nc], enemy]); break; }} }}
                        else if (b[nr][nc] * player < 0 && !enemy) enemy = [nr, nc]; else break;
                        nr += dr; nc += dc;
                    }}
                }}
            }}
            return [normals, captures];
        }}

        function getValidMoves(b, player, mustPiece = null) {{
            let allN = [], allC = [];
            for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {{
                if ((!mustPiece || (r === mustPiece[0] && c === mustPiece[1])) && b[r][c] * player > 0) {{
                    const [n, cap] = getPieceMoves(b, r, c); allN.push(...n); allC.push(...cap);
                }}
            }}
            return allC.length > 0 ? allC : allN;
        }}

        function applyMoveSim(b, move) {{
            const nb = b.map(row => [...row]), [[sr, sc], [er, ec], cap] = move;
            let p = nb[sr][sc], promoted = false; nb[sr][sc] = 0; if (cap) nb[cap[0]][cap[1]] = 0;
            if (p === 1 && er === 0) {{ p = 2; promoted = true; }} else if (p === -1 && er === 7) {{ p = -2; promoted = true; }}
            nb[er][ec] = p;
            return [nb, Boolean(cap && !promoted && getPieceMoves(nb, er, ec)[1].length > 0)];
        }}

        function evalBoard(b) {{
            let s = 0;
            for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {{
                const p = b[r][c];
                if (p === -1) s += 10 + r; else if (p === -2) s += 35; else if (p === 1) s -= 10 + (7 - r); else if (p === 2) s -= 35;
            }}
            return s;
        }}

        function minimax(b, depth, alpha, beta, isMax) {{
            const moves = getValidMoves(b, isMax ? -1 : 1);
            if (depth === 0 || moves.length === 0) return [evalBoard(b), null];
            let best = moves[Math.floor(Math.random() * moves.length)], bestEv = isMax ? -9999 : 9999;
            for (const m of moves) {{
                const [ev] = minimax(applyMoveSim(b, m)[0], depth - 1, alpha, beta, !isMax);
                if (isMax ? ev > bestEv : ev < bestEv) {{ bestEv = ev; best = m; }}
                if (isMax) alpha = Math.max(alpha, ev); else beta = Math.min(beta, ev);
                if (beta <= alpha) break;
            }}
            return [bestEv, best];
        }}
        function renderDiff() {{
            const moves = (!gameOver && turn === 1) ? getValidMoves(board, 1, chainPiece) : [];
            const movSet = new Set(moves.map(m => `${{m[0][0]}},${{m[0][1]}}`));
            const dstSet = new Set(selected ? moves.filter(m => m[0][0] === selected[0] && m[0][1] === selected[1]).map(m => `${{m[1][0]}},${{m[1][1]}}`) : []);
            const lastSet = new Set(lastMoveCells.map(p => `${{p[0]}},${{p[1]}}`));
            for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {{
                if ((r + c) % 2 === 0) continue;
                const cell = cells[r][c], key = `${{r}},${{c}}`, p = board[r][c];
                cell.classList.toggle('selected', Boolean(selected && selected[0] === r && selected[1] === c));
                cell.classList.toggle('movable', movSet.has(key)); cell.classList.toggle('dest', dstSet.has(key)); cell.classList.toggle('last-move', lastSet.has(key));
                if (renderedPiece[r][c] !== p) {{
                    cell.innerHTML = p === 0 ? '' : `<div class="piece ${{p > 0 ? 'white-piece' : 'black-piece'}} ${{Math.abs(p) === 2 ? 'king' : ''}}">${{Math.abs(p) === 2 ? '♛' : ''}}</div>`;
                    renderedPiece[r][c] = p;
                }}
            }}
            if (!gameOver && turn === 1) document.getElementById('status').innerText = moves.some(m => m[2] !== null) ? '🔥 ตาของคุณเดิน — บังคับกิน!' : '⚪ ตาของคุณเดิน (ฝ่ายขาว)';
        }}

        function checkEndAndBotTurn() {{
            const moves = getValidMoves(board, turn, chainPiece);
            if (moves.length === 0) {{
                gameOver = true; const won = (turn === -1), st = document.getElementById('status');
                st.className = 'status-bar ' + (won ? 'status-win' : 'status-loss');
                st.innerText = won ? '🏆 ยินดีด้วย! คุณชนะบอท AI (+10 ELO)' : '💀 คุณแพ้บอท AI (-5 ELO)';
                renderDiff(); sendToPython(won ? 'win' : 'loss'); return;
            }}
            if (turn === -1) setTimeout(() => {{
                const botMoves = getValidMoves(board, -1, chainPiece); if (botMoves.length === 0) return checkEndAndBotTurn();
                const chosen = botMoves.length === 1 ? botMoves[0] : minimax(board, 3, -9999, 9999, true)[1];
                const [nb, canCont] = applyMoveSim(board, chosen); board = nb; lastMoveCells = [chosen[0], chosen[1]];
                if (canCont) {{ chainPiece = chosen[1]; renderDiff(); checkEndAndBotTurn(); }} else {{ chainPiece = null; turn = 1; renderDiff(); checkEndAndBotTurn(); }}
            }}, 120);
        }}

        function onCellClick(r, c) {{
            if (gameOver || turn !== 1) return;
            const moves = getValidMoves(board, 1, chainPiece), key = `${{r}},${{c}}`;
            if (moves.some(m => `${{m[0][0]}},${{m[0][1]}}` === key)) {{ selected = [r, c]; return renderDiff(); }}
            if (selected) {{
                const chosen = moves.find(m => m[0][0] === selected[0] && m[0][1] === selected[1] && m[1][0] === r && m[1][1] === c);
                if (chosen) {{
                    const [nb, canCont] = applyMoveSim(board, chosen); board = nb; lastMoveCells = [chosen[0], chosen[1]];
                    if (canCont) {{ selected = [r, c]; chainPiece = [r, c]; renderDiff(); }} else {{ selected = null; chainPiece = null; turn = -1; renderDiff(); checkEndAndBotTurn(); }}
                }}
            }}
        }}

        const container = document.getElementById('board');
        for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {{
            const cell = document.createElement('div'), isDark = (r + c) % 2 === 1;
            cell.className = 'cell ' + (isDark ? 'dark' : 'light'); if (isDark) cell.onclick = () => onCellClick(r, c);
            container.appendChild(cell); cells[r][c] = cell;
        }}
        renderDiff();
    </script></body></html>
    """
    components.html(html_code, height=515, width=465)

def render_board_fast(board, valid_moves, on_move_callback=None, interactive=True, key_prefix="online"):
    def _handle_online(val):
        if on_move_callback:
            try:
                parts = [int(x) for x in val.split(",")]
                if len(parts) == 4: on_move_callback((parts[0], parts[1]), (parts[2], parts[3]))
            except ValueError: pass

    if interactive and on_move_callback: _bridge_widget(key_prefix, _handle_online)
    b_json, m_json, inter_js = json.dumps(board), json.dumps([[[s[0], s[1]], [e[0], e[1]], [c[0], c[1]] if c else None] for s, e, c in valid_moves]), ("true" if interactive else "false")

    components.html(f"""
    <!DOCTYPE html><html><head><style>
        body {{ margin: 0; background: transparent; user-select: none; }}
        .board {{ width: 450px; height: 450px; max-width: 95vw; max-height: 95vw; display: grid; grid-template-columns: repeat(8, 1fr); border: 4px solid #111; box-sizing: border-box; }}
        .cell {{ display: flex; align-items: center; justify-content: center; border: 0.5px solid #222; }}
        .light {{ background: #FFF; }} .dark {{ background: #27272A; }} .selected {{ background: #1D4ED8 !important; }}
        .movable, .dest {{ cursor: pointer; }} .dest::after {{ content: ""; width: 18px; height: 18px; background: #22C55E; border-radius: 50%; }}
        .piece {{ width: 74%; height: 74%; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 22px; pointer-events: none; }}
        .white-piece {{ background: radial-gradient(circle at 35% 35%, #FFF 0%, #E5E7EB 70%, #9CA3AF 100%); border: 2px solid #D1D5DB; color: #B45309; }}
        .black-piece {{ background: radial-gradient(circle at 35% 35%, #52525B 0%, #18181B 65%, #000 100%); border: 2px solid #A1A1AA; color: #FBBF24; }}
        .king {{ border: 2.5px solid #F59E0B !important; }}
    </style></head><body><div id="board" class="board"></div><script>
        const board = {b_json}, validMoves = {m_json}, inter = {inter_js}; let sel = null, lock = false;
        function hideBridge() {{ try {{ window.parent.document.querySelectorAll('[class*="st-key-hidden_bridge"]').forEach(el => {{ el.style.position = 'fixed'; el.style.left = '-9999px'; el.style.opacity = '0'; }}); }} catch (e) {{}} }}
        hideBridge(); new MutationObserver(hideBridge).observe(window.parent.document.body, {{ childList: true, subtree: true }});
        function send(p) {{
            if (lock) return; lock = true; const d = window.parent.document, ins = d.querySelectorAll('input[aria-label="py_bridge_in"]'), i = ins[ins.length - 1];
            if (i) {{ const lv = i.value; Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set.call(i, p); if (i._valueTracker) i._valueTracker.setValue(lv); i.dispatchEvent(new Event('input', {{ bubbles: true }})); i.dispatchEvent(new Event('change', {{ bubbles: true }})); setTimeout(() => {{ i.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }})); i.blur(); }}, 30); }}
        }}
        function draw() {{
            const c = document.getElementById('board'); c.innerHTML = '';
            const mSet = new Set(validMoves.map(m => `${{m[0][0]}},${{m[0][1]}}`)), dSet = new Set(sel ? validMoves.filter(m => m[0][0] === sel[0] && m[0][1] === sel[1]).map(m => `${{m[1][0]}},${{m[1][1]}}`) : []);
            for (let r = 0; r < 8; r++) for (let col = 0; col < 8; col++) {{
                const cell = document.createElement('div'), dk = (r + col) % 2 === 1, k = `${{r}},${{col}}`, p = board[r][col];
                cell.className = 'cell ' + (dk ? 'dark' : 'light') + (sel && sel[0] === r && sel[1] === col ? ' selected' : '') + (inter && !lock && mSet.has(k) ? ' movable' : '') + (inter && !lock && dSet.has(k) ? ' dest' : '');
                if (p !== 0) cell.innerHTML = `<div class="piece ${{p > 0 ? 'white-piece' : 'black-piece'}} ${{Math.abs(p) === 2 ? 'king' : ''}}">${{Math.abs(p) === 2 ? '♛' : ''}}</div>`;
                if (inter && dk && !lock) cell.onclick = () => {{ if (mSet.has(k)) {{ sel = [r, col]; draw(); }} else if (dSet.has(k) && sel) {{ const [sr, sc] = sel, mv = validMoves.find(m => m[0][0] === sr && m[0][1] === sc && m[1][0] === r && m[1][1] === col); let mp = board[sr][sc]; if (mp === 1 && r === 0) mp = 2; if (mp === -1 && r === 7) mp = -2; board[r][col] = mp; board[sr][sc] = 0; if (mv && mv[2]) board[mv[2][0]][mv[2][1]] = 0; sel = null; draw(); send(`${{sr}},${{sc}},${{r}},${{col}}`); }} }};
                c.appendChild(cell);
            }}
        }}
        draw();
    </script></body></html>
    """, height=465, width=465)
