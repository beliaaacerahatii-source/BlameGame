import os
import random
from flask import Flask, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "tuduh-menuduh-rahasia-2026")

CARD_THEMES = [
    {"color": "#ff416c", "avatar": "🕺"},
    {"color": "#e94057", "avatar": "💃"},
    {"color": "#0083b0", "avatar": "👨‍🚀"},
    {"color": "#11998e", "avatar": "🧘"},
    {"color": "#fc4a1a", "avatar": "🎸"},
    {"color": "#8a2387", "avatar": "🤹"},
]

WORD_BANK = {
    "minuman": [
        {"civilian": "Kopi", "impostor": "Teh"},
        {"civilian": "Susu", "impostor": "Santan"},
        {"civilian": "Jus Jeruk", "impostor": "Lemonade"},
        {"civilian": "Boba", "impostor": "Cendol"},
        {"civilian": "Sirup", "impostor": "Madu"},
    ],
    "makanan": [
        {"civilian": "Nasi Goreng", "impostor": "Mie Goreng"},
        {"civilian": "Bakso", "impostor": "Siomay"},
        {"civilian": "Burger", "impostor": "Sandwich"},
        {"civilian": "Sate Ayam", "impostor": "Sate Kambing"},
        {"civilian": "Pizza", "impostor": "Martabak Telur"},
    ],
    "benda": [
        {"civilian": "Laptop", "impostor": "Komputer"},
        {"civilian": "Pensil", "impostor": "Pulpen"},
        {"civilian": "Sepatu", "impostor": "Sandal"},
        {"civilian": "Sendok", "impostor": "Garpu"},
        {"civilian": "Kasur", "impostor": "Sofa"},
    ],
    "profesi": [
        {"civilian": "Dokter", "impostor": "Perawat"},
        {"civilian": "Polisi", "impostor": "Tentara"},
        {"civilian": "Guru", "impostor": "Dosen"},
        {"civilian": "Pilot", "impostor": "Masinis"},
        {"civilian": "Koki", "impostor": "Pelayan"},
    ],
}

KATEGORI_MAP = {
    "random": "🎲 Acak Semua Kategori",
    "minuman": "☕ Minuman",
    "makanan": "🍕 Makanan",
    "benda": "📦 Benda",
    "profesi": "👨‍🍳 Profesi",
}


def build_round_state(names, imp_count, category_choice):
    clean_names = [
        (n or "").strip() or f"Pemain {idx + 1}" for idx, n in enumerate(names)
    ]
    count = max(3, min(10, len(clean_names)))
    clean_names = clean_names[:count]

    max_imp = 2 if count >= 4 else 1
    imp_count = max(1, min(max_imp, int(imp_count)))

    selected_cat = (
        random.choice(list(WORD_BANK.keys()))
        if category_choice not in WORD_BANK
        else category_choice
    )

    pair = random.choice(WORD_BANK[selected_cat])
    impostor_indices = set(random.sample(range(count), imp_count))

    players = []
    for idx, nama in enumerate(clean_names):
        is_imp = idx in impostor_indices
        theme = CARD_THEMES[idx % len(CARD_THEMES)]
        players.append(
            {
                "id": idx,
                "nama": nama,
                "is_impostor": is_imp,
                "kata": pair["impostor"] if is_imp else pair["civilian"],
                "color": theme["color"],
                "avatar": theme["avatar"],
            }
        )

    speaking_order = [p["nama"] for p in players]
    random.shuffle(speaking_order)

    return {
        "config": {
            "names": clean_names,
            "imp_count": imp_count,
            "category_choice": category_choice,
        },
        "category_name": selected_cat.upper(),
        "pair": pair,
        "players": players,
        "current": 0,
        "speaking_order": speaking_order,
    }


@app.route("/", methods=["GET"])
def setup():
    cfg = (session.get("game_state") or {}).get("config", {})
    names = cfg.get("names", ["Pemain 1", "Pemain 2", "Pemain 3", "Pemain 4"])
    count = max(3, min(10, len(names)))
    names = (names + [f"Pemain {i + 1}" for i in range(10)])[:10]
    imp_count = cfg.get("imp_count", 1)
    category_choice = cfg.get("category_choice", "random")
    error = session.pop("error", None)

    return render_template(
        "index.html",
        screen="setup",
        categories=KATEGORI_MAP,
        player_count=count,
        imp_count=imp_count,
        category_choice=category_choice,
        names=names,
        slots=list(range(10)),
        error=error,
    )


@app.route("/start", methods=["POST"])
def start():
    try:
        count = int(request.form.get("player_count", 4))
    except ValueError:
        count = 4
    count = max(3, min(10, count))

    names = [request.form.get(f"name_{i}", f"Pemain {i + 1}") for i in range(count)]
    imp_count = int(request.form.get("imp_count", 1))
    category_choice = request.form.get("category", "random")

    state = build_round_state(names, imp_count, category_choice)
    session["game_state"] = state
    return redirect(url_for("pass_turn"))


@app.route("/pass", methods=["GET"])
def pass_turn():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    idx = state["current"]
    if idx >= len(state["players"]):
        return redirect(url_for("discussion"))

    player = state["players"][idx]
    return render_template(
        "index.html",
        screen="pass",
        player=player,
        error=session.pop("error", None),
    )


@app.route("/card", methods=["GET"])
def card():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    idx = state["current"]
    if idx >= len(state["players"]):
        return redirect(url_for("discussion"))

    player = state["players"][idx]
    revealed = request.args.get("peek") == "1"

    return render_template(
        "index.html",
        screen="card",
        player=player,
        category_name=state["category_name"],
        revealed=revealed,
        error=session.pop("error", None),
    )


@app.route("/next-turn", methods=["POST"])
def next_turn():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    state["current"] += 1
    session["game_state"] = state

    if state["current"] < len(state["players"]):
        return redirect(url_for("pass_turn"))
    return redirect(url_for("discussion"))


@app.route("/discussion", methods=["GET"])
def discussion():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    return render_template(
        "index.html",
        screen="discussion",
        speaking_order=state["speaking_order"],
        error=session.pop("error", None),
    )


@app.route("/voting", methods=["GET"])
def voting():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    return render_template(
        "index.html",
        screen="voting",
        players=state["players"],
        error=session.pop("error", None),
    )


@app.route("/vote", methods=["POST"])
def vote():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    raw_id = request.form.get("accused_id")
    if raw_id is None:
        session["error"] = "Pilih salah satu pemain yang dicurigai terlebih dahulu!"
        return redirect(url_for("voting"))

    try:
        accused_id = int(raw_id)
    except ValueError:
        session["error"] = "Pilihan tidak valid."
        return redirect(url_for("voting"))

    players = state["players"]
    if accused_id < 0 or accused_id >= len(players):
        session["error"] = "Pilih salah satu pemain yang dicurigai terlebih dahulu!"
        return redirect(url_for("voting"))

    accused = players[accused_id]
    civilian_wins = bool(accused["is_impostor"])

    result = {
        "civilian_wins": civilian_wins,
        "title": "WARGA MENANG! 🎉" if civilian_wins else "IMPOSTOR MENANG! 😈",
        "subtitle": (
            f"{accused['nama']} adalah Impostor dan berhasil tertangkap!"
            if civilian_wins
            else f"{accused['nama']} adalah Warga! Impostor berhasil mengelabui kalian."
        ),
        "pair": state["pair"],
        "players": players,
    }
    session["last_result"] = result
    return redirect(url_for("result"))


@app.route("/result", methods=["GET"])
def result():
    res = session.get("last_result")
    if not res:
        return redirect(url_for("setup"))

    return render_template(
        "index.html",
        screen="result",
        result=res,
        error=session.pop("error", None),
    )


@app.route("/replay", methods=["POST"])
def replay():
    state = session.get("game_state")
    if not state:
        return redirect(url_for("setup"))

    cfg = state["config"]
    session["game_state"] = build_round_state(
        cfg["names"], cfg["imp_count"], cfg["category_choice"]
    )
    session.pop("last_result", None)
    return redirect(url_for("pass_turn"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
    