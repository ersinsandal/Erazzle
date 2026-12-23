import secrets

from flask import session


def get_or_create_player_id():
    player_id = session.get("player_id")
    if not player_id:
        player_id = f"plr_{secrets.token_hex(12)}"
        session["player_id"] = player_id
    return player_id
