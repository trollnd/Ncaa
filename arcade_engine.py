import math
import random
import pygame

WIDTH, HEIGHT = 1100, 680

OFFENSE_PLAYS = [
    # Page 1: Power & Inside Runs
    [
        {"name": "I-Form Dive",    "type": "RUN",  "desc": "Quick handoff up the middle"},
        {"name": "Power O Lead",   "type": "RUN",  "desc": "Guard pulls through the B-gap"},
        {"name": "HB Counter",     "type": "RUN",  "desc": "Misdirection cutback run"},
        {"name": "Inside Zone",    "type": "RUN",  "desc": "Patient read between tackles"},
    ],
    # Page 2: Outside Runs & Options
    [
        {"name": "Pitch Sweep",    "type": "RUN",  "desc": "Toss outside to the edge"},
        {"name": "Jet Sweep",      "type": "RUN",  "desc": "WR1 motion sweep around end"},
        {"name": "Read Option",    "type": "OPT",  "desc": "QB keep or [F/B] pitch to RB"},
        {"name": "Triple Option",  "type": "OPT",  "desc": "Attack edge + pitch with [F/B]"},
    ],
    # Page 3: Quick & Screen Pass
    [
        {"name": "Quick Slants",   "type": "PASS", "desc": "Fast inside slants (WR1/WR2)"},
        {"name": "HB Screen",      "type": "PASS", "desc": "Dump pass [F/B] to RB in space"},
        {"name": "WR Bubble",      "type": "PASS", "desc": "Quick edge throw [SPACE/A] WR1"},
        {"name": "Mesh Concept",   "type": "PASS", "desc": "Crossing routes over middle"},
    ],
    # Page 4: Medium & Timing Pass
    [
        {"name": "Curl Flats",     "type": "PASS", "desc": "WR1 curl + TE flat [R/Y]"},
        {"name": "Smash Concept",  "type": "PASS", "desc": "WR1 corner over WR2 hitch"},
        {"name": "Stick Nod",      "type": "PASS", "desc": "TE [R/Y] stick + WR1 vertical"},
        {"name": "Levels Sail",    "type": "PASS", "desc": "Layered sideline flood routes"},
    ],
    # Page 5: Play-Action & Deep Bombs
    [
        {"name": "PA Bootleg",     "type": "PASS", "desc": "Rollout pass to TE [R/Y] / WR2"},
        {"name": "Post Wheel",     "type": "PASS", "desc": "RB [F/B] wheel up the sideline"},
        {"name": "TE Seam Streak", "type": "PASS", "desc": "Vertical seam shot to TE [R/Y]"},
        {"name": "Four Verticals", "type": "PASS", "desc": "All 4 receivers streak deep"},
    ],
]

DEFENSE_PLAYS = [
    # Page 1: Heavy Blitzes
    [
        {"name": "Goal Line Blitz", "type": "BLITZ", "desc": "All-out run & QB pressure"},
        {"name": "Double A-Gap",    "type": "BLITZ", "desc": "Inside linebacker rush"},
        {"name": "Corner Fire",     "type": "BLITZ", "desc": "Edge corner blitz"},
        {"name": "Engage Eight",    "type": "BLITZ", "desc": "8-man heavy front pressure"},
    ],
    # Page 2: Base Fronts & Edge
    [
        {"name": "4-3 Base Zone",   "type": "BASE",  "desc": "Balanced run/pass defense"},
        {"name": "3-4 Edge Rush",   "type": "BASE",  "desc": "Outside linebacker contain"},
        {"name": "5-2 Monster",     "type": "BASE",  "desc": "Heavy 5-man defensive line"},
        {"name": "Zone Blitz",      "type": "BASE",  "desc": "Delayed rush + zone drop"},
    ],
    # Page 3: Zone Coverages
    [
        {"name": "Cover 2 Nickel",  "type": "ZONE",  "desc": "5 DBs protect medium zones"},
        {"name": "Cover 3 Sky",     "type": "ZONE",  "desc": "3 deep zones + strong flat"},
        {"name": "Cover 4 Quarters","type": "ZONE",  "desc": "4 deep defenders vs vertical"},
        {"name": "Tampa 2",         "type": "ZONE",  "desc": "MLB drops deep middle seam"},
    ],
    # Page 4: Man & Trap Schemes
    [
        {"name": "Man Press",       "type": "MAN",   "desc": "Tight coverage on receivers"},
        {"name": "Cover 1 Robber",  "type": "MAN",   "desc": "Man + lurking middle safety"},
        {"name": "Cover 6 Trap",    "type": "MAN",   "desc": "Split-field quarter-quarter-half"},
        {"name": "Prevent Deep",    "type": "ZONE",  "desc": "Stop deep bombs late"},
    ],
]

SPECIAL_PLAYS = [
    {"name": "Kick Field Goal", "type": "FG",   "desc": "Attempt 3 points (Timed Meter)"},
    {"name": "Punt Ball",       "type": "PUNT", "desc": "Flip field position"},
    {"name": "Fake Punt Pass",  "type": "PASS", "desc": "Trick throw to TE [R/Y]"},
    {"name": "Go For It",       "type": "RUN",  "desc": "Keep offense on field"},
]


class ArcadeMatch:
    def __init__(self, user_team, opp_team, user_staff, user_roster):
        self.user_team = user_team
        self.opp_team = opp_team
        self.user_staff = user_staff
        self.user_roster = {p["pos"]: p for p in user_roster}

        self.user_score = 0
        self.opp_score = 0
        self.quarter = 1
        self.clock_sec = 90.0
        self.possession = "USER"  # USER or OPP
        self.down = 1
        self.yards_to_go = 10
        self.ball_yard = 25  # 0 to 100 (100 = opponent endzone)

        self.mode = "PLAYCALL"  # PLAYCALL, LIVE, KICK
        self.play_page = 0
        self.current_play = None
        self.banner_msg = "1st & 10 - Call your play!"
        self.banner_timer = 1.5
        self.is_complete = False

        self.stats = {
            "pass_yds": 0, "pass_tds": 0,
            "rush_yds": 0, "rush_tds": 0,
            "rec1_yds": 0, "rec2_yds": 0, "te_yds": 0,
        }

        # Field geometry (100 yards mapped from x=120 to x=980)
        self.field_left = 120
        self.field_right = 980
        self.px_per_yard = (self.field_right - self.field_left) / 100.0

        # Kick meter state
        self.kick_pos = 0.0
        self.kick_dir = 1

        # Touch UI Controls
        self.touch_rects = []
        self.stick_center = (125, HEIGHT - 115)
        self.stick_radius = 65
        self.stick_knob = [125, HEIGHT - 115]
        self.stick_vec = [0.0, 0.0]

        self.pass_buttons = [
            (pygame.Rect(WIDTH - 235, HEIGHT - 145, 100, 52), 1, "WR1 [A]", (45, 125, 215)),
            (pygame.Rect(WIDTH - 120, HEIGHT - 145, 100, 52), 2, "WR2 [X]", (55, 155, 115)),
            (pygame.Rect(WIDTH - 235, HEIGHT - 80,  100, 52), 3, "TE [Y]",  (165, 105, 45)),
            (pygame.Rect(WIDTH - 120, HEIGHT - 80,  100, 52), 4, "RB [B]",  (155, 65, 145)),
        ]
        self.kick_btn_rect = pygame.Rect(WIDTH // 2 - 140, 405, 280, 56)

        self.setup_snap()

    def yard_to_x(self, yard):
        return self.field_left + max(0, min(100, yard)) * self.px_per_yard

    def x_to_yard(self, x):
        return (x - self.field_left) / self.px_per_yard

    def get_active_play_list(self):
        if self.possession == "USER":
            if self.down == 4:
                return SPECIAL_PLAYS
            return OFFENSE_PLAYS[self.play_page % len(OFFENSE_PLAYS)]
        return DEFENSE_PLAYS[self.play_page % len(DEFENSE_PLAYS)]

    def toggle_play_page(self, delta=1):
        if self.mode != "PLAYCALL":
            return
        if self.possession == "USER":
            if self.down == 4:
                return
            self.play_page = (self.play_page + delta) % len(OFFENSE_PLAYS)
        else:
            self.play_page = (self.play_page + delta) % len(DEFENSE_PLAYS)

    def setup_snap(self):
        self.mode = "PLAYCALL"
        self.play_page = 0
        self.current_play = None
        self.ball_in_air = False
        self.pass_target = 1
        self.stick_vec = [0.0, 0.0]
        self.stick_knob = list(self.stick_center)

        los_x = self.yard_to_x(self.ball_yard)
        mid_y = HEIGHT // 2

        if self.possession == "USER":
            self.carrier = [los_x - 24, float(mid_y)]
            self.rb = [los_x - 42, float(mid_y + 36)]
            self.wr1 = [los_x - 6, float(mid_y - 165)]
            self.wr2 = [los_x - 6, float(mid_y + 165)]
            self.te = [los_x - 6, float(mid_y - 68)]
            self.ball_xy = list(self.carrier)
            self.defenders = [
                [los_x + 26, mid_y - 45],
                [los_x + 26, mid_y + 45],
                [los_x + 65, mid_y],
                [los_x + 85, mid_y - 135],
                [los_x + 85, mid_y + 135],
                [los_x + 155, mid_y - 55],
                [los_x + 155, mid_y + 55],
            ]
        else:
            # User controls MLB on defense
            self.mlb = [los_x - 55, float(mid_y)]
            self.cpu_qb = [los_x + 24, float(mid_y)]
            self.cpu_rb = [los_x + 42, float(mid_y + 32)]
            self.cpu_wr = [los_x + 6, float(mid_y - 145)]
            self.cpu_carrier = self.cpu_rb
            self.cpu_is_pass = random.random() < 0.52
            self.cpu_pass_timer = random.uniform(0.9, 1.7)
            self.ball_xy = list(self.cpu_qb)
            self.cpu_def_mates = [
                [los_x - 22, mid_y - 45],
                [los_x - 22, mid_y + 45],
                [los_x - 80, mid_y - 140],
                [los_x - 80, mid_y + 140],
                [los_x - 140, mid_y],
            ]

    def select_play(self, idx):
        plist = self.get_active_play_list()
        if not (0 <= idx < len(plist)):
            return
        play = plist[idx]
        self.current_play = play

        if play["type"] == "FG":
            self.mode = "KICK"
            self.kick_pos = 0.0
            self.kick_dir = 1
            return
        if play["type"] == "PUNT":
            punt_yds = random.randint(36, 48)
            new_spot = max(10, 100 - (self.ball_yard + punt_yds))
            self.switch_possession("OPP", new_spot, f"Punted {punt_yds} yds!")
            return

        self.mode = "LIVE"
        if self.possession == "USER":
            if play["type"] == "RUN":
                # Hand off to RB immediately (or WR1 on Jet Sweep)
                if "Jet" in play["name"]:
                    self.carrier = list(self.wr1)
                else:
                    self.carrier = list(self.rb)
                self.ball_xy = list(self.carrier)
        else:
            if not self.cpu_is_pass:
                self.cpu_carrier = self.cpu_rb

    def attempt_kick(self):
        if self.mode != "KICK":
            return
        dist = int(100 - self.ball_yard + 17)
        acc = abs(self.kick_pos - 0.5)
        max_range = 56 - int(acc * 48)
        if dist <= max_range:
            self.user_score += 3
            self.switch_possession("OPP", 25, f"GOOD! {dist}-Yd Field Goal!")
        else:
            self.switch_possession("OPP", max(20, int(100 - self.ball_yard)), f"Missed {dist}-Yd FG!")

    def throw_pass(self, target_num):
        if self.mode != "LIVE" or self.possession != "USER" or self.ball_in_air:
            return
        if not self.current_play:
            return
        # Allow pass on PASS plays or pitch/pass on OPT plays
        if self.current_play["type"] not in ("PASS", "OPT"):
            return
        self.ball_in_air = True
        self.pass_target = target_num
        self.ball_xy = list(self.carrier)

    def handle_touch_tap(self, pos):
        if self.mode == "PLAYCALL":
            for rect, act, val in self.touch_rects:
                if rect.collidepoint(pos):
                    if act == "PLAY":
                        self.select_play(val)
                    elif act == "PAGE":
                        self.toggle_play_page(val)
                    return
        elif self.mode == "KICK":
            if self.kick_btn_rect.collidepoint(pos):
                self.attempt_kick()
        elif self.mode == "LIVE" and self.possession == "USER":
            for rect, t_num, _, _ in self.pass_buttons:
                if rect.collidepoint(pos):
                    self.throw_pass(t_num)
                    return

    def update_touch_drag(self):
        pressed = pygame.mouse.get_pressed()[0]
        if not pressed or self.mode != "LIVE":
            self.stick_vec = [0.0, 0.0]
            self.stick_knob = list(self.stick_center)
            return

        mx, my = pygame.mouse.get_pos()
        # Ignore taps on pass buttons
        if self.possession == "USER":
            for rect, _, _, _ in self.pass_buttons:
                if rect.collidepoint((mx, my)):
                    return

        cx, cy = self.stick_center
        dx, dy = mx - cx, my - cy
        dist = math.hypot(dx, dy)

        if dist <= self.stick_radius * 1.8:
            clamped = min(self.stick_radius, dist)
            ang = math.atan2(dy, dx)
            self.stick_knob = [cx + math.cos(ang) * clamped, cy + math.sin(ang) * clamped]
            self.stick_vec = [math.cos(ang) * (clamped / self.stick_radius), math.sin(ang) * (clamped / self.stick_radius)]
        else:
            # Direct turf touch-drag steering toward finger
            actor = self.carrier if self.possession == "USER" else self.mlb
            adx, ady = mx - actor[0], my - actor[1]
            adist = math.hypot(adx, ady)
            if adist > 10:
                self.stick_vec = [adx / adist, ady / adist]

    def switch_possession(self, new_pos, start_yard, msg):
        self.possession = new_pos
        self.down = 1
        self.yards_to_go = 10
        self.ball_yard = max(5, min(95, start_yard))
        self.banner_msg = msg
        self.banner_timer = 2.0
        self.setup_snap()

    def resolve_play_end(self, end_yard, is_td=False, is_int=False):
        if is_int:
            if self.possession == "USER":
                self.switch_possession("OPP", max(15, 100 - end_yard), "INTERCEPTED! Turnover!")
            else:
                self.switch_possession("USER", max(15, 100 - end_yard), "USER INTERCEPTION!")
            return

        if self.possession == "USER":
            gained = int(round(end_yard - self.ball_yard))
            if self.current_play and self.current_play["type"] == "PASS":
                self.stats["pass_yds"] += max(0, gained)
                if self.pass_target == 1: self.stats["rec1_yds"] += max(0, gained)
                elif self.pass_target == 2: self.stats["rec2_yds"] += max(0, gained)
                elif self.pass_target == 3: self.stats["te_yds"] += max(0, gained)
                else: self.stats["rush_yds"] += max(0, gained)
                if is_td:
                    self.stats["pass_tds"] += 1
            else:
                self.stats["rush_yds"] += max(0, gained)
                if is_td:
                    self.stats["rush_tds"] += 1

            if is_td or end_yard >= 100:
                self.user_score += 7
                self.switch_possession("OPP", 25, f"TOUCHDOWN {self.user_team}!")
                return

            self.ball_yard = max(1, min(99, end_yard))
            if gained >= self.yards_to_go:
                self.down = 1
                self.yards_to_go = min(10, int(100 - self.ball_yard))
                self.banner_msg = f"1st & {self.yards_to_go} (+{gained} yds)"
            else:
                self.down += 1
                self.yards_to_go = max(1, self.yards_to_go - gained)
                if self.down > 4:
                    self.switch_possession("OPP", max(10, int(100 - self.ball_yard)), "Turnover on Downs!")
                    return
                self.banner_msg = f"{self.down}th & {self.yards_to_go} ({gained:+} yds)"
            self.banner_timer = 1.4
            self.setup_snap()

        else:
            # OPP possession (end_yard is from user's perspective: 0 = user endzone)
            gained = int(round(self.ball_yard - end_yard))
            if is_td or end_yard <= 0:
                self.opp_score += 7
                self.switch_possession("USER", 25, f"TOUCHDOWN {self.opp_team}!")
                return

            self.ball_yard = max(1, min(99, end_yard))
            if gained >= self.yards_to_go:
                self.down = 1
                self.yards_to_go = min(10, int(self.ball_yard))
                self.banner_msg = f"CPU 1st & {self.yards_to_go}"
            else:
                self.down += 1
                self.yards_to_go = max(1, self.yards_to_go - gained)
                if self.down > 4:
                    self.switch_possession("USER", max(10, int(self.ball_yard)), "Defensive Stop! Turnover on Downs!")
                    return
                self.banner_msg = f"CPU {self.down}th & {self.yards_to_go}"
            self.banner_timer = 1.4
            self.setup_snap()

    def advance_clock(self, dt):
        self.clock_sec -= dt * 3.2
        if self.clock_sec <= 0:
            if self.quarter < 4:
                self.quarter += 1
                self.clock_sec = 90.0
                if self.quarter == 3:
                    self.switch_possession("OPP", 25, "3rd Quarter Kickoff!")
                else:
                    self.banner_msg = f"Start of Quarter {self.quarter}"
                    self.banner_timer = 1.5
            else:
                if self.user_score == self.opp_score:
                    self.user_score += 3  # Overtime FG tiebreaker
                self.is_complete = True

    def update(self, dt, keys, joy):
        if self.banner_timer > 0:
            self.banner_timer = max(0.0, self.banner_timer - dt)

        if self.mode == "KICK":
            self.kick_pos += self.kick_dir * dt * 1.45
            if self.kick_pos >= 1.0:
                self.kick_pos = 1.0; self.kick_dir = -1
            elif self.kick_pos <= 0.0:
                self.kick_pos = 0.0; self.kick_dir = 1
            return

        if self.mode != "LIVE":
            return

        self.advance_clock(dt)
        if self.is_complete:
            return

        self.update_touch_drag()
        vx, vy = self.stick_vec[0], self.stick_vec[1]
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: vx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: vx += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]: vy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: vy += 1
        if joy:
            ax, ay = joy.get_axis(0), joy.get_axis(1)
            if abs(ax) > 0.2: vx += ax
            if abs(ay) > 0.2: vy += ay
            if joy.get_numhats() > 0:
                hx, hy = joy.get_hat(0)
                vx += hx; vy -= hy

        oc_lvl = self.user_staff["OC"]["level"]
        dc_lvl = self.user_staff["DC"]["level"]

        if self.possession == "USER":
            base_spd = 235.0 + (oc_lvl * 3.5)
            self.carrier[0] = max(self.field_left - 25, min(self.field_right + 15, self.carrier[0] + vx * base_spd * dt))
            self.carrier[1] = max(95, min(HEIGHT - 75, self.carrier[1] + vy * base_spd * dt))

            # Receiver & RB routes
            self.wr1[0] = min(self.field_right, self.wr1[0] + 225.0 * dt)
            self.wr1[1] += math.sin(self.wr1[0] * 0.025) * 65.0 * dt
            self.wr2[0] = min(self.field_right, self.wr2[0] + 205.0 * dt)
            self.te[0] = min(self.field_right, self.te[0] + 190.0 * dt)
            if self.current_play and self.current_play["type"] != "RUN":
                self.rb[0] = min(self.field_right, self.rb[0] + 155.0 * dt)
                self.rb[1] = min(HEIGHT - 85, self.rb[1] + 55.0 * dt)

            if self.ball_in_air:
                target = {1: self.wr1, 2: self.wr2, 3: self.te, 4: self.rb}[self.pass_target]
                dx, dy = target[0] - self.ball_xy[0], target[1] - self.ball_xy[1]
                dist = max(1.0, math.hypot(dx, dy))
                self.ball_xy[0] += (dx / dist) * 510.0 * dt
                self.ball_xy[1] += (dy / dist) * 510.0 * dt
                if dist < 18:
                    self.carrier = list(target)
                    self.ball_in_air = False
            else:
                self.ball_xy = list(self.carrier)

            # Check User Touchdown
            if self.carrier[0] >= self.field_right:
                self.resolve_play_end(100, is_td=True)
                return

            # Defenders pursue ball
            for d in self.defenders:
                dx, dy = self.ball_xy[0] - d[0], self.ball_xy[1] - d[1]
                dist = max(1.0, math.hypot(dx, dy))
                d_spd = 165.0 if (self.current_play and self.current_play["type"] == "RUN") else 150.0
                d[0] += (dx / dist) * d_spd * dt
                d[1] += (dy / dist) * d_spd * dt
                if dist < 19:
                    if self.ball_in_air:
                        self.resolve_play_end(self.x_to_yard(d[0]), is_int=True)
                    else:
                        self.resolve_play_end(self.x_to_yard(self.carrier[0]))
                    return

        else:
            # User Defense (controlling MLB)
            mlb_spd = 245.0 + (dc_lvl * 3.5)
            self.mlb[0] = max(self.field_left - 15, min(self.field_right + 15, self.mlb[0] + vx * mlb_spd * dt))
            self.mlb[1] = max(95, min(HEIGHT - 75, self.mlb[1] + vy * mlb_spd * dt))

            if self.cpu_is_pass and self.cpu_pass_timer > 0:
                self.cpu_pass_timer -= dt
                self.cpu_wr[0] = max(self.field_left, self.cpu_wr[0] - 210.0 * dt)
                if self.cpu_pass_timer <= 0:
                    self.ball_in_air = True
                    self.ball_xy = list(self.cpu_qb)
            elif not self.cpu_is_pass:
                self.cpu_carrier[0] -= 185.0 * dt
                self.cpu_carrier[1] += math.sin(self.cpu_carrier[0] * 0.03) * 80.0 * dt
                self.ball_xy = list(self.cpu_carrier)

            if self.ball_in_air:
                dx, dy = self.cpu_wr[0] - self.ball_xy[0], self.cpu_wr[1] - self.ball_xy[1]
                dist = max(1.0, math.hypot(dx, dy))
                self.ball_xy[0] += (dx / dist) * 480.0 * dt
                self.ball_xy[1] += (dy / dist) * 480.0 * dt
                if dist < 18:
                    self.cpu_carrier = list(self.cpu_wr)
                    self.ball_in_air = False
                    self.cpu_is_pass = False

            if not self.ball_in_air and self.cpu_carrier[0] <= self.field_left:
                self.resolve_play_end(0, is_td=True)
                return

            # User MLB + CPU teammates pursue
            all_def = [self.mlb] + self.cpu_def_mates
            for idx, d in enumerate(all_def):
                if idx > 0:
                    dx, dy = self.ball_xy[0] - d[0], self.ball_xy[1] - d[1]
                    dist = max(1.0, math.hypot(dx, dy))
                    d[0] += (dx / dist) * 150.0 * dt
                    d[1] += (dy / dist) * 150.0 * dt
                if math.hypot(self.ball_xy[0] - d[0], self.ball_xy[1] - d[1]) < 20:
                    if self.ball_in_air:
                        self.resolve_play_end(self.x_to_yard(d[0]), is_int=True)
                    else:
                        self.resolve_play_end(self.x_to_yard(self.cpu_carrier[0]))
                    return

    def draw(self, screen, font, big_font):
        screen.fill((26, 112, 44))
        # Endzones
        pygame.draw.rect(screen, (35, 70, 145), (self.field_left - 60, 80, 60, HEIGHT - 140))
        pygame.draw.rect(screen, (165, 42, 42), (self.field_right, 80, 60, HEIGHT - 140))

        # Yard lines
        for y in range(0, 101, 10):
            x = int(self.yard_to_x(y))
            pygame.draw.line(screen, (215, 230, 215), (x, 80), (x, HEIGHT - 60), 2)

        # LOS (Blue) & First Down Marker (Yellow)
        los_x = int(self.yard_to_x(self.ball_yard))
        fd_yard = self.ball_yard + self.yards_to_go if self.possession == "USER" else self.ball_yard - self.yards_to_go
        fd_x = int(self.yard_to_x(fd_yard))
        pygame.draw.line(screen, (60, 150, 255), (los_x, 80), (los_x, HEIGHT - 60), 3)
        pygame.draw.line(screen, (255, 225, 60), (fd_x, 80), (fd_x, HEIGHT - 60), 3)

        # Top Scoreboard
        pygame.draw.rect(screen, (18, 26, 42), (0, 0, WIDTH, 72))
        mins = int(self.clock_sec) // 60
        secs = int(self.clock_sec) % 60
        hud = f"{self.user_team} {self.user_score}  -  {self.opp_team} {self.opp_score}   |   Q{self.quarter} {mins}:{secs:02d}   |   {self.down} & {self.yards_to_go} (Ball on {int(self.ball_yard)})"
        screen.blit(big_font.render(hud, True, (255, 220, 85)), (25, 12))

        if self.banner_timer > 0:
            screen.blit(font.render(self.banner_msg, True, (120, 255, 150)), (25, 44))

        if self.mode == "PLAYCALL":
            self.touch_rects = []
            box = pygame.Rect(160, 120, 780, 440)
            pygame.draw.rect(screen, (20, 30, 50), box, border_radius=10)
            pygame.draw.rect(screen, (240, 200, 70), box, 3, border_radius=10)

            side = "OFFENSE" if self.possession == "USER" else "DEFENSE"
            total_pages = 1 if (self.possession == "USER" and self.down == 4) else (len(OFFENSE_PLAYS) if self.possession == "USER" else len(DEFENSE_PLAYS))
            title = f"{side} PLAYBOOK (Page {self.play_page + 1}/{total_pages}) - Tap Play or Press 1-4"
            screen.blit(big_font.render(title, True, (255, 255, 255)), (190, 142))

            plist = self.get_active_play_list()
            for i, p in enumerate(plist):
                pr = pygame.Rect(195, 195 + i * 68, 710, 56)
                pygame.draw.rect(screen, (38, 58, 94), pr, border_radius=7)
                pygame.draw.rect(screen, (130, 185, 255), pr, 2, border_radius=7)
                screen.blit(big_font.render(f"[{i+1}] {p['name']}", True, (255, 225, 95)), (215, 203 + i * 68))
                screen.blit(font.render(p["desc"], True, (215, 225, 240)), (215, 229 + i * 68))
                self.touch_rects.append((pr, "PLAY", i))

            if total_pages > 1:
                prev_r = pygame.Rect(195, 485, 210, 48)
                next_r = pygame.Rect(695, 485, 210, 48)
                pygame.draw.rect(screen, (65, 95, 145), prev_r, border_radius=7)
                pygame.draw.rect(screen, (65, 95, 145), next_r, border_radius=7)
                screen.blit(big_font.render("< PREV PAGE", True, (255, 255, 255)), (225, 497))
                screen.blit(big_font.render("NEXT PAGE >", True, (255, 255, 255)), (725, 497))
                self.touch_rects.append((prev_r, "PAGE", -1))
                self.touch_rects.append((next_r, "PAGE", 1))

        elif self.mode == "KICK":
            box = pygame.Rect(250, 210, 600, 270)
            pygame.draw.rect(screen, (20, 30, 50), box, border_radius=10)
            pygame.draw.rect(screen, (240, 200, 70), box, 3, border_radius=10)
            dist = int(100 - self.ball_yard + 17)
            screen.blit(big_font.render(f"{dist}-YARD FIELD GOAL ATTEMPT", True, (255, 225, 95)), (370, 235))

            bar = pygame.Rect(300, 310, 500, 44)
            pygame.draw.rect(screen, (50, 65, 90), bar)
            pygame.draw.rect(screen, (70, 210, 100), (520, 310, 60, 44))
            cursor_x = int(300 + self.kick_pos * 500)
            pygame.draw.rect(screen, (255, 70, 70), (cursor_x - 5, 302, 10, 60))

            pygame.draw.rect(screen, (45, 155, 85), self.kick_btn_rect, border_radius=8)
            pygame.draw.rect(screen, (255, 255, 255), self.kick_btn_rect, 2, border_radius=8)
            screen.blit(big_font.render("TAP TO KICK [SPACE]", True, (255, 255, 255)), (self.kick_btn_rect.x + 30, self.kick_btn_rect.y + 15))

        elif self.mode == "LIVE":
            if self.possession == "USER":
                pygame.draw.circle(screen, (60, 150, 255), (int(self.carrier[0]), int(self.carrier[1])), 14)
                pygame.draw.circle(screen, (120, 210, 255), (int(self.wr1[0]), int(self.wr1[1])), 11)
                pygame.draw.circle(screen, (100, 235, 160), (int(self.wr2[0]), int(self.wr2[1])), 11)
                pygame.draw.circle(screen, (240, 175, 70), (int(self.te[0]), int(self.te[1])), 11)
                pygame.draw.circle(screen, (215, 115, 235), (int(self.rb[0]), int(self.rb[1])), 11)
                for d in self.defenders:
                    pygame.draw.circle(screen, (235, 65, 65), (int(d[0]), int(d[1])), 13)
                if self.ball_in_air:
                    pygame.draw.circle(screen, (175, 105, 45), (int(self.ball_xy[0]), int(self.ball_xy[1])), 7)

                # On-Screen Pass Buttons
                if self.current_play and self.current_play["type"] in ("PASS", "OPT"):
                    for rect, _, lbl, col in self.pass_buttons:
                        pygame.draw.rect(screen, col, rect, border_radius=8)
                        pygame.draw.rect(screen, (240, 245, 255), rect, 2, border_radius=8)
                        screen.blit(font.render(lbl, True, (255, 255, 255)), (rect.x + 12, rect.y + 16))
            else:
                pygame.draw.circle(screen, (255, 225, 60), (int(self.mlb[0]), int(self.mlb[1])), 14)
                for d in self.cpu_def_mates:
                    pygame.draw.circle(screen, (60, 150, 255), (int(d[0]), int(d[1])), 12)
                pygame.draw.circle(screen, (235, 65, 65), (int(self.cpu_carrier[0]), int(self.cpu_carrier[1])), 13)
                pygame.draw.circle(screen, (245, 130, 130), (int(self.cpu_wr[0]), int(self.cpu_wr[1])), 11)
                if self.ball_in_air:
                    pygame.draw.circle(screen, (175, 105, 45), (int(self.ball_xy[0]), int(self.ball_xy[1])), 7)

            # Virtual Analog Stick Ring (Bottom-Left)
            pygame.draw.circle(screen, (220, 230, 245), self.stick_center, self.stick_radius, 2)
            pygame.draw.circle(screen, (120, 200, 255), (int(self.stick_knob[0]), int(self.stick_knob[1])), 24)
