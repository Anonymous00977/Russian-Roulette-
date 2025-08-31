import random
import gradio as gr


# ------------ Core game ------------
def new_game_state(player1_name, player2_name):
    player1 = player1_name.strip() if player1_name else "Player 1"
    player2 = player2_name.strip() if player2_name else "Player 2"

    if player1 == player2:
        player2 = "Player 2"  # Ensure names are different if one is defaulted

    players = [player1, player2]
    random.shuffle(players)
    state = {
        "players": players,
        "bullet_chamber": random.randint(1, 6),
        "current_chamber": 1,
        "current_player_index": 0,
        "game_over": False,
        "players_status": {players[0]: "alive", players[1]: "alive"},
        "log": [
            f"Welcome, {players[0]} and {players[1]}! Let's play Russian Roulette."
        ],
    }
    state["log"].append(f"{players[0]} goes first.")
    return state


def chance_of_death(state):
    # Sequential cylinder: exactly one bullet remains among the chambers not yet fired.
    fired = (state["current_chamber"] - 1) % 6
    remaining = 6 - fired
    return 1 / remaining


def step(state, action):
    if state["game_over"]:
        return state, "Game is over. Press Reset to play again."

    players = state["players"]
    i = state["current_player_index"]
    me = players[i]
    opp = players[1 - i]
    ch = state["current_chamber"]
    bullet = state["bullet_chamber"]

    # Action validation
    if action not in ("Shoot Self", "Shoot Opponent"):
        return state, "Choose a valid action."

    # Narration
    header = f"--- {me}'s turn ---"
    state["log"].append(header)
    state["log"].append(
        f"Action chosen: {action}  |  Current chamber: {ch}  |  Odds this pull: {chance_of_death(state):.0%}"
    )

    # Resolve
    target = me if action == "Shoot Self" else opp
    if ch == bullet:
        state["log"].append(
            f"💥 BANG! The bullet was in chamber {bullet}! {target} is out!"
        )
        state["players_status"][target] = "out"
        state["game_over"] = True
        # Winner
        alive = [p for p, s in state["players_status"].items() if s == "alive"]
        if alive:
            state["log"].append(f"--- Game Over ---  {alive[0]} wins!")
        else:
            state["log"].append("--- Game Over ---  It's a draw (unexpected)!")
    else:
        state["log"].append(f"Click. Safe. (Chamber {ch})")
        # advance chamber & turn
        state["current_chamber"] = ch + 1 if ch < 6 else 1
        state["current_player_index"] = 1 - i

    return state, "\n".join(state["log"][-6:])  # return a concise tail for the textbox


# ------------ Gradio UI ------------
with gr.Blocks(title="Russian Roulette", theme="dark") as roulette_iface:
    gr.Markdown("# Russian Roulette")
    gr.Markdown(
        "Single-bullet, 6-chamber, sequential cylinder. Highest drama, guaranteed ending within 6 pulls."
    )

    game_state = gr.State(None)

    with gr.Row():
        player1_name = gr.Textbox(label="Player 1 Name", placeholder="e.g., Alice")
        player2_name = gr.Textbox(label="Player 2 Name", placeholder="e.g., Bob")

    with gr.Row():
        start_btn = gr.Button("Start Game", variant="primary")
        reset_btn = gr.Button("Reset", variant="secondary")

    history = gr.Textbox(label="Game Log", lines=16, interactive=False)
    with gr.Row():
        turn_info = gr.Markdown("", elem_id="turn-info")
    with gr.Row():
        action = gr.Radio(
            ["Shoot Self", "Shoot Opponent"],
            label="Choose your action",
            value="Shoot Self",
            interactive=False,
        )
        act_btn = gr.Button("Perform Action", interactive=False)

    status_bar = gr.Markdown("")

    def start_game(player1_name_name, player2_name_name):
        state = new_game_state(player1_name_name, player2_name_name)

        # Lock name/seed inputs during a session
        log_tail = "\n".join(state["log"][-6:])
        current = state["players"][state["current_player_index"]]
        odds = f"{chance_of_death(state):.0%}"
        turn_md = f"**Turn:** {current}  |  **Odds this pull:** {odds}"
        stat_md = f"**Status:** {state['players'][0]} = {state['players_status'][state['players'][0]]} · {state['players'][1]} = {state['players_status'][state['players'][1]]}  |  **Chamber:** {state['current_chamber']}"
        return (
            gr.update(value=log_tail),
            state,
            gr.update(interactive=False),
            gr.update(interactive=False),
            gr.update(value=turn_md, visible=True),
            gr.update(interactive=True),
            gr.update(interactive=True),
            gr.update(value=stat_md),
        )

    def do_action(state, action_choice):
        state, tail = step(state, action_choice)
        current = (
            state["players"][state["current_player_index"]]
            if not state["game_over"]
            else "—"
        )
        odds = f"{chance_of_death(state):.0%}" if not state["game_over"] else "—"
        turn_md = f"**Turn:** {current}  |  **Odds this pull:** {odds}"
        stat_md = f"**Status:** {state['players'][0]} = {state['players_status'][state['players'][0]]} · {state['players'][1]} = {state['players_status'][state['players'][1]]}  |  **Chamber:** {state['current_chamber']}"
        # Disable actions if over
        act_enabled = not state["game_over"]
        return (
            gr.update(value="\n".join(state["log"])),  # full log
            state,
            gr.update(value=turn_md),
            gr.update(interactive=act_enabled),
            gr.update(interactive=act_enabled),
            gr.update(value=stat_md),
        )

    def reset():
        # Re-enable inputs
        return (
            gr.update(value=""),
            None,
            gr.update(interactive=True),
            gr.update(interactive=True),
            gr.update(value="", visible=False),
            gr.update(interactive=False),
            gr.update(interactive=False),
            gr.update(value=""),
        )

    start_btn.click(
        fn=start_game,
        inputs=[player1_name, player2_name],
        outputs=[
            history,
            game_state,
            player1_name,
            player2_name,
            turn_info,
            action,
            act_btn,
            status_bar,
        ],
    )

    act_btn.click(
        fn=do_action,
        inputs=[game_state, action],
        outputs=[history, game_state, turn_info, action, act_btn, status_bar],
    )

    reset_btn.click(
        fn=reset,
        inputs=[],
        outputs=[
            history,
            game_state,
            player1_name,
            player2_name,
            turn_info,
            action,
            act_btn,
            status_bar,
        ],
    )

# For public demos, if local --> share=False.
roulette_iface.launch(share=True)
