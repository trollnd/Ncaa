import json
import os
import random
import sys
from pathlib import Path

try:
    import pygame
except ImportError:
    print("Pygame is required. Run: pip install pygame")
    sys.exit(1)

from arcade_engine import ArcadeMatch, WIDTH, HEIGHT

FPS = 60
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
SCHOOLS_FILE = BASE_DIR / "fbs_2026.json"

def get_save_path():
    # Use Android private storage when running as a compiled APK, else local directory
    android_private = os.environ.get("ANDROID_PRIVATE")
    if android_private:
        return Path(android_private) / "dynasty_2026_save.json"
    return Path("dynasty_2026_save.json")

SAVE_FILE = get_save_path()

FIRST_NAMES = [
    "Jalen", "Caleb", "Quinn", "Travis", "Carson", "Dillon", "Jaxson",
    "Shedeur", "Ashton", "Jeremiah", "Malik", "Bryce", "Arch", "Dylan", "Nico"
]
LAST_NAMES = [
    "Williams", "Hunter", "Beck", "Gabriel", "Dart", "Sanders", "Jeanty",
    "Smith", "Nabers", "Young", "Manning", "Raiola", "Iamaleava", "Milroe", "Ewers"
]
COACH_FIRST = ["Kirby", "Ryan", "Dan", "Steve", "Marcus", "Lane", "Lincoln", "Kalen", "Eli", "Josh", "Brent", "Matt"]
COACH_LAST = ["Smart", "Day", "Lanning", "Sarkisian", "Freeman", "Kiffin", "Riley", "DeBoer", "Drinkwitz", "Heupel", "Venables", "Campbell"]

POSITIONS = ["QB", "RB", "WR1", "WR2", "TE", "OL", "DL", "LB", "CB", "S"]
P4_CONFS = {"SEC", "Big Ten", "ACC", "Big 12"}
OC_SCHEMES = ["Air Raid", "Power Spread", "Pro Style", "Triple Option"]
DC_SCHEMES = ["4-2-5 Nickel", "3-4 Multiple", "3-3-5 Stack", "4-3 Attack"]

RECORD_KEYS = [
    ("season_pass_yds", "Season Pass Yds"),
    ("season_pass_tds", "Season Pass TDs"),
    ("season_rush_yds", "Season Rush Yds"),
    ("season_rush_tds", "Season Rush TDs"),
    ("season_rec_yds",  "Season Rec Yds"),
    ("career_pass_yds", "Career Pass Yds"),
    ("career_rush_yds", "Career Rush Yds"),
    ("career_rec_yds",  "Career Rec Yds"),
    ("career_tds",      "Career Total TDs"),
    ("team_pf",         "Team Season Pts"),
]


def load_schools():
    if not SCHOOLS_FILE.exists():
        print(f"Error: {SCHOOLS_FILE} not found. Place fbs_2026.json in the same folder.")
        sys.exit(1)
    return json.loads(SCHOOLS_FILE.read_text(encoding="utf-8"))


def make_staff(prestige):
    base_lvl = max(1, min(8, (prestige - 60) // 4))
    return {
        "HC": {"name": f"{random.choice(COACH_FIRST)} {random.choice(COACH_LAST)}", "level": base_lvl, "scheme": "Program Builder"},
        "OC": {"name": f"{random.choice(COACH_FIRST)} {random.choice(COACH_LAST)}", "level": max(1, base_lvl - 1), "scheme": random.choice(OC_SCHEMES)},
        "DC": {"name": f"{random.choice(COACH_FIRST)} {random.choice(COACH_LAST)}", "level": max(1, base_lvl - 1), "scheme": random.choice(DC_SCHEMES)},
    }


def make_coach_pool():
    pool = []
    for _ in range(10):
        role = random.choice(["OC", "DC"])
        scheme = random.choice(OC_SCHEMES if role == "OC" else DC_SCHEMES)
        pool.append({
            "role": role,
            "name": f"{random.choice(COACH_FIRST)} {random.choice(COACH_LAST)}",
            "level": random.randint(2, 7),
            "scheme": scheme,
        })
    return pool


def default_records():
    return {k: {"holder": "None", "team": "-", "val": 0, "year": 2026} for k, _ in RECORD_KEYS}


def create_new_dynasty(user_team="Missouri"):
    confs = load_schools()
    teams = {}
    for conf, schools in confs.items():
        for school in schools:
            prestige = random.randint(78, 95) if conf in P4_CONFS else random.randint(64, 83)
            roster = []
            for pos in POSITIONS:
                base = prestige + random.randint(-6, 6)
                roster.append({
                    "pos": pos,
                    "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                    "yr": random.choice(["FR", "SO", "JR", "SR"]),
                    "spd": max(60, min(99, base + random.randint(-5, 5))),
                    "pwr": max(60, min(99, base + random.randint(-5, 5))),
                    "skl": max(60, min(99, base + random.randint(-5, 5))),
                    "yds": 0,
                    "tds": 0,
                    "career_yds": 0,
                    "career_tds": 0,
                })
            teams[school] = {
                "conf": conf,
                "prestige": prestige,
                "wins": 0,
                "losses": 0,
                "pf": 0,
                "pa": 0,
                "staff": make_staff(prestige),
                "roster": roster,
            }

    if user_team not in teams:
        user_team = next(iter(teams))

    db = {
        "year": 2026,
        "week": 1,
        "phase": "REGULAR",
        "user_team": user_team,
        "recruiting_pts": 500,
        "coach_sp": 2,
        "coach_pool": make_coach_pool(),
        "job_offers": [],
        "recruits": generate_recruits(),
        "headlines": [f"2026 Season Kicks Off! {user_team} opens camp with high expectations."],
        "cfp_byes": [],
        "cfp_bracket": [],
        "bowls": [],
        "champions": [],
        "trophies": [],
        "records": default_records(),
        "teams": teams,
    }
    build_schedule(db)
    save_db(db)
    return db


def ensure_save_compat(db):
    db.setdefault("coach_sp", 2)
    db.setdefault("coach_pool", make_coach_pool())
    db.setdefault("job_offers", [])
    db.setdefault("cfp_byes", [])
    db.setdefault("cfp_bracket", [])
    db.setdefault("bowls", [])
    db.setdefault("champions", [])
    db.setdefault("trophies", [])
    db.setdefault("records", default_records())
    for k, _ in RECORD_KEYS:
        db["records"].setdefault(k, {"holder": "None", "team": "-", "val": 0, "year": db.get("year", 2026)})
    for t, d in db["teams"].items():
        if "staff" not in d:
            d["staff"] = make_staff(d.get("prestige", 75))
        for p in d["roster"]:
            p.setdefault("career_yds", p.get("yds", 0))
            p.setdefault("career_tds", p.get("tds", 0))
    return db


def generate_recruits():
    recs = []
    for _ in range(18):
        stars = random.choices([5, 4, 3], weights=[15, 45, 40])[0]
        base = 86 if stars == 5 else (79 if stars == 4 else 72)
        recs.append({
            "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            "pos": random.choice(POSITIONS),
            "stars": stars,
            "interest": random.randint(15, 45),
            "spd": min(99, base + random.randint(-4, 6)),
            "pwr": min(99, base + random.randint(-4, 6)),
            "skl": min(99, base + random.randint(-4, 6)),
        })
    return sorted(recs, key=lambda r: (r["stars"], r["interest"]), reverse=True)


def build_schedule(db):
    all_teams = list(db["teams"].keys())
    for t, data in db["teams"].items():
        conf_peers = [o for o in all_teams if o != t and db["teams"][o]["conf"] == data["conf"]]
        non_conf = [o for o in all_teams if o != t and db["teams"][o]["conf"] != data["conf"]]
        random.shuffle(conf_peers)
        random.shuffle(non_conf)
        opps = (conf_peers[:8] + non_conf[:4])[:12]
        while len(opps) < 12:
            opps.append(random.choice([o for o in all_teams if o != t]))
        data["schedule"] = opps


def save_db(db):
    SAVE_FILE.write_text(json.dumps(db, indent=2), encoding="utf-8")


def load_db():
    if SAVE_FILE.exists():
        return ensure_save_compat(json.loads(SAVE_FILE.read_text(encoding="utf-8")))
    return create_new_dynasty()


def get_rankings(db):
    def score(item):
        t, d = item
        diff = (d["pf"] - d["pa"]) * 0.05
        return (d["wins"] * 12) - (d["losses"] * 8) + (d["prestige"] * 0.35) + diff
    return sorted(db["teams"].items(), key=score, reverse=True)


def update_records(db):
    recs = db["records"]
    yr = db["year"]

    def check(key, holder, team, val):
        if val > recs[key]["val"]:
            recs[key] = {"holder": holder, "team": team, "val": val, "year": yr}

    for tm, d in db["teams"].items():
        check("team_pf", tm, tm, d["pf"])
        for p in d["roster"]:
            pos = p["pos"]
            if pos == "QB":
                check("season_pass_yds", p["name"], tm, p["yds"])
                check("season_pass_tds", p["name"], tm, p["tds"])
                check("career_pass_yds", p["name"], tm, p["career_yds"])
            elif pos == "RB":
                check("season_rush_yds", p["name"], tm, p["yds"])
                check("season_rush_tds", p["name"], tm, p["tds"])
                check("career_rush_yds", p["name"], tm, p["career_yds"])
            elif pos in ("WR1", "WR2", "TE"):
                check("season_rec_yds", p["name"], tm, p["yds"])
                check("career_rec_yds", p["name"], tm, p["career_yds"])
            check("career_tds", p["name"], tm, p["career_tds"])


def sim_game_result(db, t1, t2):
    d1, d2 = db["teams"][t1], db["teams"][t2]
    b1 = d1["staff"]["HC"]["level"] + d1["staff"]["OC"]["level"] - d2["staff"]["DC"]["level"]
    b2 = d2["staff"]["HC"]["level"] + d2["staff"]["OC"]["level"] - d1["staff"]["DC"]["level"]
    r1 = d1["prestige"] + b1 + random.randint(-14, 14)
    r2 = d2["prestige"] + b2 + random.randint(-14, 14)
    s1 = max(7, int((r1 - 50) * 0.7 + random.randint(3, 21)))
    s2 = max(3, int((r2 - 50) * 0.7 + random.randint(3, 21)))
    if s1 == s2:
        s1 += 3
    return s1, s2


def record_match(db, t1, t2, s1, s2, user_live_stats=None):
    d1, d2 = db["teams"][t1], db["teams"][t2]
    d1["pf"] += s1; d1["pa"] += s2
    d2["pf"] += s2; d2["pa"] += s1
    if s1 > s2:
        d1["wins"] += 1; d2["losses"] += 1
        if t1 == db["user_team"]:
            db["coach_sp"] += 1
    else:
        d2["wins"] += 1; d1["losses"] += 1
        if t2 == db["user_team"]:
            db["coach_sp"] += 1

    user = db["user_team"]
    for tm_name, tm, pts in ((t1, d1, s1), (t2, d2, s2)):
        if user_live_stats and tm_name == user:
            for p in tm["roster"]:
                if p["pos"] == "QB":
                    p["yds"] += user_live_stats["pass_yds"]
                    p["tds"] += user_live_stats["pass_tds"]
                    p["career_yds"] += user_live_stats["pass_yds"]
                    p["career_tds"] += user_live_stats["pass_tds"]
                elif p["pos"] == "RB":
                    p["yds"] += user_live_stats["rush_yds"]
                    p["tds"] += user_live_stats["rush_tds"]
                    p["career_yds"] += user_live_stats["rush_yds"]
                    p["career_tds"] += user_live_stats["rush_tds"]
                elif p["pos"] == "WR1":
                    p["yds"] += user_live_stats["rec1_yds"]
                    p["career_yds"] += user_live_stats["rec1_yds"]
                elif p["pos"] == "WR2":
                    p["yds"] += user_live_stats["rec2_yds"]
                    p["career_yds"] += user_live_stats["rec2_yds"]
                elif p["pos"] == "TE":
                    p["yds"] += user_live_stats.get("te_yds", 0)
                    p["career_yds"] += user_live_stats.get("te_yds", 0)
            continue

        tds = max(1, pts // 7)
        for p in tm["roster"]:
            if p["pos"] == "QB":
                g = random.randint(160, 340); td = max(1, tds // 2)
                p["yds"] += g; p["tds"] += td; p["career_yds"] += g; p["career_tds"] += td
            elif p["pos"] == "RB":
                g = random.randint(65, 165); td = tds - max(1, tds // 2)
                p["yds"] += g; p["tds"] += td; p["career_yds"] += g; p["career_tds"] += td
            elif p["pos"] == "WR1":
                g = random.randint(55, 145)
                p["yds"] += g; p["career_yds"] += g
            elif p["pos"] == "WR2":
                g = random.randint(35, 105)
                p["yds"] += g; p["career_yds"] += g
            elif p["pos"] == "TE":
                g = random.randint(25, 80)
                p["yds"] += g; p["career_yds"] += g

    update_records(db)


def award_heisman(db):
    best_p, best_tm, best_score = None, "", -1
    for tm, d in db["teams"].items():
        for p in d["roster"]:
            if p["pos"] in ("QB", "RB", "WR1"):
                sc = p["yds"] + (p["tds"] * 45) + (d["wins"] * 40)
                if sc > best_score:
                    best_score = sc; best_p = p; best_tm = tm
    if best_p:
        db["trophies"].append({
            "year": db["year"],
            "title": "Heisman Trophy",
            "winner": f"{best_p['name']} ({best_tm})",
            "detail": f"{best_p['yds']} YDS, {best_p['tds']} TD",
        })


def setup_postseason(db):
    ranked = [t for t, _ in get_rankings(db)]
    conf_champs = {}
    for t in ranked:
        c = db["teams"][t]["conf"]
        if c != "Independents" and c not in conf_champs:
            conf_champs[c] = t
    auto_bids = sorted(conf_champs.values(), key=lambda x: ranked.index(x))[:5]
    at_large = [t for t in ranked if t not in auto_bids][:7]
    seeds = sorted(auto_bids + at_large, key=lambda x: ranked.index(x))[:12]

    db["cfp_byes"] = seeds[:4]
    db["cfp_bracket"] = [
        {"round": "CFP First Round", "t1": seeds[4], "t2": seeds[11], "s1": None, "s2": None, "winner": None},
        {"round": "CFP First Round", "t1": seeds[5], "t2": seeds[10], "s1": None, "s2": None, "winner": None},
        {"round": "CFP First Round", "t1": seeds[6], "t2": seeds[9],  "s1": None, "s2": None, "winner": None},
        {"round": "CFP First Round", "t1": seeds[7], "t2": seeds[8],  "s1": None, "s2": None, "winner": None},
    ]

    bowl_names = ["Rose Bowl", "Sugar Bowl", "Orange Bowl", "Cotton Bowl", "Peach Bowl", "Fiesta Bowl", "Citrus Bowl", "Alamo Bowl"]
    bowl_teams = [t for t in ranked if t not in seeds][:16]
    db["bowls"] = []
    for i, bname in enumerate(bowl_names):
        if (i * 2 + 1) < len(bowl_teams):
            db["bowls"].append({
                "bowl": bname,
                "t1": bowl_teams[i * 2],
                "t2": bowl_teams[i * 2 + 1],
                "s1": None, "s2": None, "winner": None,
            })
    db["phase"] = "CFP_R1"
    db["headlines"] = [f"12-TEAM CFP BRACKET SET! Top 4 Byes: {', '.join(seeds[:4])}."]


def advance_postseason_round(db, user_played_score=None, user_live_stats=None):
    phase = db["phase"]
    user = db["user_team"]
    headlines = []

    if phase == "CFP_R1":
        for b in db["bowls"]:
            if b["winner"] is None:
                is_u = user in (b["t1"], b["t2"])
                s1, s2 = user_played_score if (user_played_score and is_u) else sim_game_result(db, b["t1"], b["t2"])
                b["s1"], b["s2"] = s1, s2
                b["winner"] = b["t1"] if s1 > s2 else b["t2"]
                record_match(db, b["t1"], b["t2"], s1, s2, user_live_stats if is_u else None)
                if b["winner"] == user:
                    db["trophies"].append({"year": db["year"], "title": b["bowl"], "winner": user, "detail": f"Def. {b['t2'] if b['t1']==user else b['t1']} {max(s1,s2)}-{min(s1,s2)}"})
                headlines.append(f"{b['bowl']}: {b['winner']} wins {max(s1,s2)}-{min(s1,s2)}")

        r1_winners = []
        for m in db["cfp_bracket"]:
            is_u = user in (m["t1"], m["t2"])
            s1, s2 = user_played_score if (user_played_score and is_u) else sim_game_result(db, m["t1"], m["t2"])
            m["s1"], m["s2"] = s1, s2
            m["winner"] = m["t1"] if s1 > s2 else m["t2"]
            record_match(db, m["t1"], m["t2"], s1, s2, user_live_stats if is_u else None)
            r1_winners.append(m["winner"])
            headlines.append(f"CFP R1: {m['winner']} advances ({max(s1,s2)}-{min(s1,s2)})")

        byes = db["cfp_byes"]
        db["cfp_bracket"] = [
            {"round": "CFP Quarterfinal", "t1": byes[0], "t2": r1_winners[3], "s1": None, "s2": None, "winner": None},
            {"round": "CFP Quarterfinal", "t1": byes[1], "t2": r1_winners[2], "s1": None, "s2": None, "winner": None},
            {"round": "CFP Quarterfinal", "t1": byes[2], "t2": r1_winners[1], "s1": None, "s2": None, "winner": None},
            {"round": "CFP Quarterfinal", "t1": byes[3], "t2": r1_winners[0], "s1": None, "s2": None, "winner": None},
        ]
        db["phase"] = "CFP_QF"

    elif phase == "CFP_QF":
        qf_winners = []
        for m in db["cfp_bracket"]:
            is_u = user in (m["t1"], m["t2"])
            s1, s2 = user_played_score if (user_played_score and is_u) else sim_game_result(db, m["t1"], m["t2"])
            m["s1"], m["s2"] = s1, s2
            m["winner"] = m["t1"] if s1 > s2 else m["t2"]
            record_match(db, m["t1"], m["t2"], s1, s2, user_live_stats if is_u else None)
            qf_winners.append(m["winner"])
            headlines.append(f"CFP QF: {m['winner']} advances to Semifinals!")

        db["cfp_bracket"] = [
            {"round": "CFP Semifinal", "t1": qf_winners[0], "t2": qf_winners[3], "s1": None, "s2": None, "winner": None},
            {"round": "CFP Semifinal", "t1": qf_winners[1], "t2": qf_winners[2], "s1": None, "s2": None, "winner": None},
        ]
        db["phase"] = "CFP_SF"

    elif phase == "CFP_SF":
        sf_winners = []
        for m in db["cfp_bracket"]:
            is_u = user in (m["t1"], m["t2"])
            s1, s2 = user_played_score if (user_played_score and is_u) else sim_game_result(db, m["t1"], m["t2"])
            m["s1"], m["s2"] = s1, s2
            m["winner"] = m["t1"] if s1 > s2 else m["t2"]
            record_match(db, m["t1"], m["t2"], s1, s2, user_live_stats if is_u else None)
            sf_winners.append(m["winner"])
            headlines.append(f"CFP SF: {m['winner']} reaches National Championship!")

        db["cfp_bracket"] = [
            {"round": "National Championship", "t1": sf_winners[0], "t2": sf_winners[1], "s1": None, "s2": None, "winner": None}
        ]
        db["phase"] = "CFP_NCG"

    elif phase == "CFP_NCG":
        m = db["cfp_bracket"][0]
        is_u = user in (m["t1"], m["t2"])
        s1, s2 = user_played_score if (user_played_score and is_u) else sim_game_result(db, m["t1"], m["t2"])
        m["s1"], m["s2"] = s1, s2
        champ = m["t1"] if s1 > s2 else m["t2"]
        m["winner"] = champ
        record_match(db, m["t1"], m["t2"], s1, s2, user_live_stats if is_u else None)
        db["champions"].append({"year": db["year"], "champion": champ})
        db["trophies"].append({"year": db["year"], "title": "CFP National Championship", "winner": champ, "detail": f"Final {max(s1,s2)}-{min(s1,s2)}"})
        award_heisman(db)

        offers = random.sample([t for t in db["teams"].keys() if t != user], 5)
        db["job_offers"] = sorted(offers, key=lambda x: db["teams"][x]["prestige"], reverse=True)
        headlines.append(f"NATIONAL CHAMPIONS: {champ} wins {db['year']} Title {max(s1,s2)}-{min(s1,s2)}!")
        db["phase"] = "OFFSEASON"

    db["headlines"] = headlines[:8]
    save_db(db)


def run_offseason(db):
    next_yr = {"FR": "SO", "SO": "JR", "JR": "SR"}
    signed_recruits = [r for r in db["recruits"] if r["interest"] >= 100]

    for t, data in db["teams"].items():
        hc_bonus = 1 if data["staff"]["HC"]["level"] >= 5 else 0
        new_roster = []
        for p in data["roster"]:
            if p["yr"] == "SR":
                new_roster.append({
                    "pos": p["pos"],
                    "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                    "yr": "FR",
                    "spd": max(65, min(99, data["prestige"] + random.randint(-5, 5))),
                    "pwr": max(65, min(99, data["prestige"] + random.randint(-5, 5))),
                    "skl": max(65, min(99, data["prestige"] + random.randint(-5, 5))),
                    "yds": 0, "tds": 0, "career_yds": 0, "career_tds": 0,
                })
            else:
                p["yr"] = next_yr[p["yr"]]
                p["spd"] = min(99, p["spd"] + random.randint(1, 3) + hc_bonus)
                p["pwr"] = min(99, p["pwr"] + random.randint(1, 3) + hc_bonus)
                p["skl"] = min(99, p["skl"] + random.randint(1, 3) + hc_bonus)
                p["yds"] = 0
                p["tds"] = 0
                new_roster.append(p)
        data["roster"] = new_roster
        data["wins"] = 0; data["losses"] = 0; data["pf"] = 0; data["pa"] = 0

    u_roster = db["teams"][db["user_team"]]["roster"]
    for rec in signed_recruits:
        for idx, p in enumerate(u_roster):
            if p["pos"] == rec["pos"]:
                u_roster[idx] = {
                    "pos": rec["pos"], "name": rec["name"], "yr": "FR",
                    "spd": rec["spd"], "pwr": rec["pwr"], "skl": rec["skl"],
                    "yds": 0, "tds": 0, "career_yds": 0, "career_tds": 0,
                }
                break

    db["year"] += 1
    db["week"] = 1
    db["phase"] = "REGULAR"
    db["recruiting_pts"] = 500 + (db["teams"][db["user_team"]]["staff"]["HC"]["level"] * 25)
    db["recruits"] = generate_recruits()
    db["coach_pool"] = make_coach_pool()
    db["job_offers"] = []
    db["cfp_bracket"] = []
    db["bowls"] = []
    build_schedule(db)
    db["headlines"] = [f"Welcome to the {db['year']} Season! {len(signed_recruits)} recruits enrolled at {db['user_team']}."]
    save_db(db)


def sim_regular_week(db, user_played_score=None, user_live_stats=None):
    wk = db["week"]
    user = db["user_team"]
    played = set()
    headlines = []

    for t, data in db["teams"].items():
        if t in played:
            continue
        opp = data["schedule"][wk - 1]
        if opp in played:
            continue
        played.add(t); played.add(opp)

        is_u = user in (t, opp)
        if user_played_score and is_u:
            s1, s2 = (user_played_score[0], user_played_score[1]) if t == user else (user_played_score[1], user_played_score[0])
        else:
            s1, s2 = sim_game_result(db, t, opp)

        record_match(db, t, opp, s1, s2, user_live_stats if is_u else None)
        if is_u or abs(s1 - s2) >= 24 or random.random() < 0.08:
            winner = t if s1 > s2 else opp
            loser = opp if winner == t else t
            headlines.append(f"Wk {wk}: {winner} tops {loser} {max(s1,s2)}-{min(s1,s2)}")

    hc_bonus = db["teams"][user]["staff"]["HC"]["level"] * 15
    db["recruiting_pts"] = min(1200, db["recruiting_pts"] + 250 + hc_bonus)
    db["headlines"] = headlines[:8] if headlines else [f"Week {wk} wrapped up across college football."]

    if wk < 12:
        db["week"] += 1
        save_db(db)
    else:
        setup_postseason(db)
        save_db(db)


def get_user_postseason_match(db):
    user = db["user_team"]
    for m in db.get("cfp_bracket", []):
        if m["winner"] is None and user in (m["t1"], m["t2"]):
            return m
    for b in db.get("bowls", []):
        if b["winner"] is None and user in (b["t1"], b["t2"]):
            return b
    return None


def main():
    pygame.init()
    pygame.joystick.init()
    joy = pygame.joystick.Joystick(0) if pygame.joystick.get_count() > 0 else None
    if joy:
        joy.init()

    flags = pygame.SCALED | pygame.RESIZABLE
    screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    pygame.display.set_caption("Tecmo NCAA 2026 Dynasty")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 17)
    big_font = pygame.font.SysFont("consolas", 22, bold=True)

    db = load_db()
    tab = 1  # 1: Hub, 2: Roster, 3: Recruiting, 4: CFP/Bowls, 5: Coaches, 6: Records/Trophies, 7: Teams
    cursor = 0
    match = None
    touch_ui_rects = []
    all_teams = sorted(db["teams"].keys())

    while True:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_db(db)
                pygame.quit()
                sys.exit()

            if match:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    match.handle_touch_tap(event.pos)
                elif match.mode == "PLAYCALL":
                    if event.type == pygame.KEYDOWN:
                        if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                            match.select_play(event.key - pygame.K_1)
                        elif event.key in (pygame.K_TAB, pygame.K_e):
                            match.toggle_play_page(1)
                        elif event.key == pygame.K_q:
                            match.toggle_play_page(-1)
                    elif event.type == pygame.JOYBUTTONDOWN:
                        if event.button in (0, 1, 2, 3):
                            match.select_play(event.button)
                        elif event.button == 4:
                            match.toggle_play_page(-1)
                        elif event.button == 5:
                            match.toggle_play_page(1)
                elif match.mode == "KICK":
                    if (event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)) or (event.type == pygame.JOYBUTTONDOWN and event.button == 0):
                        match.attempt_kick()
                elif match.mode == "LIVE":
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_SPACE: match.throw_pass(1)
                        elif event.key == pygame.K_e: match.throw_pass(2)
                        elif event.key == pygame.K_r: match.throw_pass(3)
                        elif event.key == pygame.K_f: match.throw_pass(4)
                    elif event.type == pygame.JOYBUTTONDOWN:
                        if event.button == 0: match.throw_pass(1)
                        elif event.button == 2: match.throw_pass(2)
                        elif event.button == 3: match.throw_pass(3)
                        elif event.button == 1: match.throw_pass(4)
                continue

            action = None
            if event.type == pygame.KEYDOWN:
                if pygame.K_1 <= event.key <= pygame.K_7:
                    action = f"TAB_{event.key - pygame.K_0}"
                elif event.key == pygame.K_p: action = "PLAY"
                elif event.key == pygame.K_s: action = "SIM"
                elif event.key == pygame.K_u: action = "UPGRADE_COACH"
                elif event.key == pygame.K_UP: action = "UP"
                elif event.key == pygame.K_DOWN: action = "DOWN"
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE): action = "CONFIRM"
                elif event.key == pygame.K_q: action = "PREV_TAB"
                elif event.key == pygame.K_e: action = "NEXT_TAB"
            elif event.type == pygame.JOYBUTTONDOWN:
                btn = event.button
                if btn == 0: action = "CONFIRM"
                elif btn == 1: action = "SIM"
                elif btn == 2: action = "PLAY"
                elif btn == 3: action = "UPGRADE_COACH"
                elif btn == 4: action = "PREV_TAB"
                elif btn == 5: action = "NEXT_TAB"
            elif event.type == pygame.JOYHATMOTION:
                hx, hy = event.value
                if hy == 1: action = "UP"
                elif hy == -1: action = "DOWN"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for rect, act_name, val in touch_ui_rects:
                    if rect.collidepoint(event.pos):
                        if act_name == "SET_TAB":
                            tab = val
                            cursor = 0
                        elif act_name == "SET_CURSOR":
                            cursor = val
                        else:
                            action = act_name
                        break

            if action == "PREV_TAB":
                tab = 7 if tab == 1 else tab - 1; cursor = 0
            elif action == "NEXT_TAB":
                tab = 1 if tab == 7 else tab + 1; cursor = 0
            elif action and action.startswith("TAB_"):
                tab = int(action.split("_")[1]); cursor = 0
            elif action == "UP":
                cursor = max(0, cursor - 1)
            elif action == "DOWN":
                cursor += 1
            elif action == "SIM":
                if db["phase"] == "REGULAR":
                    sim_regular_week(db)
                elif db["phase"] in ("CFP_R1", "CFP_QF", "CFP_SF", "CFP_NCG"):
                    advance_postseason_round(db)
                elif db["phase"] == "OFFSEASON":
                    run_offseason(db)
            elif action == "PLAY":
                user = db["user_team"]
                ud = db["teams"][user]
                if db["phase"] == "REGULAR":
                    opp = ud["schedule"][db["week"] - 1]
                    match = ArcadeMatch(user, opp, ud["staff"], ud["roster"])
                elif db["phase"] in ("CFP_R1", "CFP_QF", "CFP_SF", "CFP_NCG"):
                    pm = get_user_postseason_match(db)
                    if pm:
                        opp = pm["t2"] if pm["t1"] == user else pm["t1"]
                        match = ArcadeMatch(user, opp, ud["staff"], ud["roster"])
            elif action == "UPGRADE_COACH" and tab == 5:
                roles = ["HC", "OC", "DC"]
                if cursor < 3 and db["coach_sp"] >= 2:
                    r = roles[cursor]
                    staff = db["teams"][db["user_team"]]["staff"]
                    if staff[r]["level"] < 10:
                        staff[r]["level"] += 1
                        db["coach_sp"] -= 2
                        save_db(db)
            elif action == "CONFIRM":
                if tab == 3 and cursor < len(db["recruits"]):
                    rec = db["recruits"][cursor]
                    if db["recruiting_pts"] >= 100 and rec["interest"] < 100:
                        db["recruiting_pts"] -= 100
                        rec["interest"] = min(100, rec["interest"] + random.randint(25, 45))
                        save_db(db)
                elif tab == 5:
                    if 3 <= cursor < 3 + len(db["coach_pool"]):
                        cand = db["coach_pool"].pop(cursor - 3)
                        old = db["teams"][db["user_team"]]["staff"][cand["role"]]
                        db["teams"][db["user_team"]]["staff"][cand["role"]] = {
                            "name": cand["name"], "level": cand["level"], "scheme": cand["scheme"]
                        }
                        db["coach_pool"].append({
                            "role": cand["role"], "name": old["name"], "level": old["level"], "scheme": old["scheme"]
                        })
                        save_db(db)
                    elif db["phase"] == "OFFSEASON" and cursor >= 3 + len(db["coach_pool"]):
                        offer_idx = cursor - (3 + len(db["coach_pool"]))
                        if offer_idx < len(db["job_offers"]):
                            new_tm = db["job_offers"][offer_idx]
                            old_hc = db["teams"][db["user_team"]]["staff"]["HC"]
                            db["teams"][new_tm]["staff"]["HC"] = old_hc
                            db["user_team"] = new_tm
                            db["job_offers"] = []
                            save_db(db)
                            tab = 1
                elif tab == 7 and cursor < len(all_teams):
                    db["user_team"] = all_teams[cursor]
                    save_db(db)
                    tab = 1

        if match:
            match.update(dt, pygame.key.get_pressed(), joy)
            if match.is_complete:
                score_pair = (match.user_score, match.opp_score)
                if db["phase"] == "REGULAR":
                    sim_regular_week(db, user_played_score=score_pair, user_live_stats=match.stats)
                else:
                    pm = get_user_postseason_match(db)
                    if pm:
                        ordered = score_pair if pm["t1"] == db["user_team"] else (score_pair[1], score_pair[0])
                        advance_postseason_round(db, user_played_score=ordered, user_live_stats=match.stats)
                match = None
            else:
                match.draw(screen, font, big_font)
                pygame.display.flip()
                continue

        # --- Draw Dynasty Hub Screens ---
        screen.fill((18, 26, 42))
        user = db["user_team"]
        udata = db["teams"][user]
        header = f"{db['year']} DYNASTY | {user} ({udata['wins']}-{udata['losses']}) [{udata['conf']}] | Phase: {db['phase']} (Wk {db['week']}/12)"
        pygame.draw.rect(screen, (30, 44, 70), (0, 0, WIDTH, 85))
        screen.blit(big_font.render(header, True, (255, 215, 80)), (20, 14))

        touch_ui_rects = []
        tab_labels = ["1:Hub", "2:Roster", "3:Recruit", "4:CFP/Bowls", "5:Coaches", "6:Records", "7:Teams"]
        tx = 18
        for t_idx, t_lbl in enumerate(tab_labels, start=1):
            tw = len(t_lbl) * 11 + 18
            tr = pygame.Rect(tx, 48, tw, 30)
            bg = (70, 115, 185) if tab == t_idx else (36, 54, 86)
            pygame.draw.rect(screen, bg, tr, border_radius=5)
            pygame.draw.rect(screen, (140, 190, 255), tr, 1, border_radius=5)
            screen.blit(font.render(t_lbl, True, (255, 255, 255)), (tx + 8, 54))
            touch_ui_rects.append((tr, "SET_TAB", t_idx))
            tx += tw + 8

        if tab == 1:
            screen.blit(big_font.render("TOP 15 MEDIA POLL", True, (255, 215, 80)), (25, 102))
            for idx, (tm, d) in enumerate(get_rankings(db)[:15], start=1):
                col = (120, 255, 140) if tm == user else (230, 235, 245)
                screen.blit(font.render(f"{idx:>2}. {tm:<18} ({d['wins']}-{d['losses']}) [{d['conf']}]", True, col), (25, 134 + idx * 27))

            screen.blit(big_font.render("THE GRIDIRON CHRONICLE", True, (255, 215, 80)), (560, 102))
            for idx, hl in enumerate(db.get("headlines", [])[:8]):
                screen.blit(font.render(f"* {hl[:52]}", True, (220, 225, 235)), (560, 140 + idx * 33))

            if db["phase"] == "REGULAR":
                opp = udata["schedule"][db["week"] - 1]
                prompt = f"Next Game: vs {opp} | Tap PLAY GAME or SIM WEEK below"
            elif db["phase"] == "OFFSEASON":
                prompt = "Offseason! Check Tab 5 for Job Offers or tap SIM WEEK to start next year"
            else:
                pm = get_user_postseason_match(db)
                prompt = f"Postseason ({db['phase']}): {'vs ' + (pm['t2'] if pm['t1']==user else pm['t1']) + ' | ' if pm else ''}Tap PLAY or SIM"
            screen.blit(big_font.render(prompt, True, (120, 255, 150)), (25, HEIGHT - 82))

        elif tab == 2:
            screen.blit(big_font.render(f"{user} ROSTER (SEASON / CAREER STATS)", True, (255, 215, 80)), (25, 105))
            for idx, p in enumerate(udata["roster"]):
                line = f"{p['pos']:<4} | {p['name']:<17} ({p['yr']}) | SPD:{p['spd']} PWR:{p['pwr']} SKL:{p['skl']} | SZN: {p['yds']}y/{p['tds']}TD | CAR: {p['career_yds']}y/{p['career_tds']}TD"
                screen.blit(font.render(line, True, (235, 240, 250)), (25, 145 + idx * 36))

        elif tab == 3:
            screen.blit(big_font.render(f"RECRUITING & PORTAL (Pts: {db['recruiting_pts']} | Tap Recruit + SELECT / PITCH)", True, (255, 215, 80)), (25, 105))
            cursor = min(cursor, len(db["recruits"]) - 1)
            for idx, r in enumerate(db["recruits"][:14]):
                marker = ">" if idx == cursor else " "
                status = "COMMITTED" if r["interest"] >= 100 else f"{r['interest']}%"
                col = (120, 255, 140) if idx == cursor else (225, 230, 240)
                line = f"{marker} {r['stars']}* {r['pos']:<4} {r['name']:<18} | SPD:{r['spd']} PWR:{r['pwr']} SKL:{r['skl']} | Interest: {status}"
                screen.blit(font.render(line, True, col), (25, 145 + idx * 32))
                touch_ui_rects.append((pygame.Rect(20, 142 + idx * 32, 950, 30), "SET_CURSOR", idx))

        elif tab == 4:
            screen.blit(big_font.render("12-TEAM CFP BRACKET & BOWL GAMES", True, (255, 215, 80)), (25, 105))
            if not db.get("cfp_bracket"):
                screen.blit(font.render("CFP Bracket & Bowl matchups unlock after Week 12.", True, (200, 210, 225)), (25, 150))
            else:
                screen.blit(font.render(f"Top 4 First-Round Byes: {', '.join(db.get('cfp_byes', []))}", True, (120, 255, 150)), (25, 142))
                for idx, m in enumerate(db["cfp_bracket"]):
                    res = f"{m['s1']}-{m['s2']} (Winner: {m['winner']})" if m["winner"] else "Upcoming"
                    screen.blit(font.render(f"{m['round']}: {m['t1']} vs {m['t2']} -> {res}", True, (240, 240, 250)), (25, 178 + idx * 30))
                screen.blit(big_font.render("MAJOR BOWL GAMES", True, (255, 215, 80)), (25, 320))
                for idx, b in enumerate(db.get("bowls", [])):
                    res = f"{b['s1']}-{b['s2']} ({b['winner']})" if b["winner"] else "Upcoming"
                    screen.blit(font.render(f"{b['bowl']:<14}: {b['t1']} vs {b['t2']} -> {res}", True, (210, 220, 235)), (25, 355 + idx * 28))

        elif tab == 5:
            screen.blit(big_font.render(f"{user} STAFF & CAROUSEL (Skill Pts: {db['coach_sp']} | Tap Row + UPGRADE / HIRE)", True, (255, 215, 80)), (25, 102))
            staff = udata["staff"]
            roles = ["HC", "OC", "DC"]
            max_c = 2 + len(db["coach_pool"]) + (len(db["job_offers"]) if db["phase"] == "OFFSEASON" else 0)
            cursor = min(cursor, max_c)

            for i, r in enumerate(roles):
                c = staff[r]
                mk = ">" if cursor == i else " "
                col = (120, 255, 140) if cursor == i else (235, 240, 250)
                line = f"{mk} [{r}] {c['name']:<18} | Lv.{c['level']}/10 | Scheme: {c['scheme']}"
                screen.blit(font.render(line, True, col), (25, 138 + i * 28))
                touch_ui_rects.append((pygame.Rect(20, 136 + i * 28, 950, 26), "SET_CURSOR", i))

            screen.blit(big_font.render("COORDINATOR HIRING POOL", True, (255, 215, 80)), (25, 235))
            for idx, cand in enumerate(db["coach_pool"][:8]):
                row_i = 3 + idx
                mk = ">" if cursor == row_i else " "
                col = (120, 255, 140) if cursor == row_i else (210, 220, 235)
                line = f"{mk} Hire {cand['role']}: {cand['name']:<18} | Lv.{cand['level']} | {cand['scheme']}"
                screen.blit(font.render(line, True, col), (25, 270 + idx * 26))
                touch_ui_rects.append((pygame.Rect(20, 268 + idx * 26, 950, 24), "SET_CURSOR", row_i))

            if db["phase"] == "OFFSEASON" and db["job_offers"]:
                screen.blit(big_font.render("HEAD COACH JOB OFFERS", True, (120, 255, 150)), (560, 235))
                for idx, offer_tm in enumerate(db["job_offers"]):
                    row_i = 3 + len(db["coach_pool"]) + idx
                    mk = ">" if cursor == row_i else " "
                    col = (120, 255, 140) if cursor == row_i else (235, 240, 250)
                    od = db["teams"][offer_tm]
                    line = f"{mk} Accept HC: {offer_tm} [{od['conf']}] (Prest: {od['prestige']})"
                    screen.blit(font.render(line, True, col), (560, 270 + idx * 28))
                    touch_ui_rects.append((pygame.Rect(555, 268 + idx * 28, 520, 26), "SET_CURSOR", row_i))

        elif tab == 6:
            screen.blit(big_font.render("NCAA ALL-TIME RECORD BOOK", True, (255, 215, 80)), (25, 102))
            recs = db["records"]
            for idx, (rkey, rlabel) in enumerate(RECORD_KEYS):
                r = recs[rkey]
                line = f"{rlabel:<17}: {r['val']:>5} | {r['holder']} ({r['team']}, {r['year']})"
                screen.blit(font.render(line, True, (230, 235, 245)), (25, 140 + idx * 34))

            screen.blit(big_font.render("TROPHY CASE & HEISMAN WINNERS", True, (255, 215, 80)), (560, 102))
            trophies = list(reversed(db.get("trophies", [])))
            if not trophies:
                screen.blit(font.render("Complete a season to earn Heisman, Bowl & CFP trophies!", True, (200, 210, 225)), (560, 145))
            for idx, tr in enumerate(trophies[:11]):
                line = f"{tr['year']} {tr['title']}: {tr['winner']} ({tr['detail']})"
                screen.blit(font.render(line[:54], True, (120, 255, 150)), (560, 140 + idx * 34))

        elif tab == 7:
            screen.blit(big_font.render("SELECT PROGRAM (Tap School + SELECT / PITCH)", True, (255, 215, 80)), (25, 105))
            cursor = min(cursor, len(all_teams) - 1)
            start = max(0, cursor - 7)
            for idx in range(start, min(len(all_teams), start + 15)):
                tm = all_teams[idx]
                d = db["teams"][tm]
                marker = ">" if idx == cursor else " "
                col = (120, 255, 140) if idx == cursor else (225, 230, 240)
                screen.blit(font.render(f"{marker} {tm:<22} [{d['conf']:<13}] Prestige: {d['prestige']}", True, col), (25, 145 + (idx - start) * 30))
                touch_ui_rects.append((pygame.Rect(20, 142 + (idx - start) * 30, 950, 28), "SET_CURSOR", idx))

        # Touch Action Buttons on Bottom Bar
        bar_buttons = [
            ("PLAY GAME", "PLAY", (45, 145, 80), 620),
            ("SIM WEEK", "SIM", (45, 105, 175), 765),
            ("SELECT / PITCH", "CONFIRM", (175, 120, 40), 900),
        ]
        if tab == 5:
            bar_buttons.append(("UPGRADE +1", "UPGRADE_COACH", (130, 65, 175), 470))
        for b_lbl, b_act, b_col, bx in bar_buttons:
            br = pygame.Rect(bx, HEIGHT - 42, 135, 34)
            pygame.draw.rect(screen, b_col, br, border_radius=6)
            pygame.draw.rect(screen, (235, 240, 255), br, 1, border_radius=6)
            screen.blit(font.render(b_lbl, True, (255, 255, 255)), (bx + 10, HEIGHT - 34))
            touch_ui_rects.append((br, b_act, 0))

        pad_status = f"CONTROLLER: {joy.get_name()[:24]}" if joy else "TOUCH / KEYBOARD ACTIVE"
        screen.blit(font.render(pad_status, True, (150, 210, 255)), (20, HEIGHT - 32))
        pygame.display.flip()


if __name__ == "__main__":
    main()
