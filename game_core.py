# -*- coding: utf-8 -*-
"""
THE JOUST — Core Game Logic (version 0.9.2)
Pure Python logic without UI dependencies (shared between Desktop and Android/Kivy).
"""
import random
from collections import deque

DEFAULT_COLS, DEFAULT_ROWS = 7, 6
MIN_SIZE = 6
MAX_COLS, MAX_ROWS = 47, 16
MAX_CELL = 42
MIN_CELL = 20
PLAYERS = (1, 2)
COLORS = {0: "#e7e4dc", 1: "#8d63bd", 2: "#55a879"}
DARK = {1: "#573477", 2: "#24613f"}
NAMES = {1: "Фіолетовий", 2: "Зелений"}
AI_LEVEL_NAMES = {"easy": "Легкий", "medium": "Середній", "hard": "Важкий"}


class Game:
    def __init__(
        self,
        cols=DEFAULT_COLS,
        rows=DEFAULT_ROWS,
        placement_mode="manual",
        vs_ai=False,
        ai_first=False,
        ai_level="medium",
    ):
        self.reset(cols, rows, placement_mode, vs_ai, ai_first, ai_level)

    def reset(
        self,
        cols=None,
        rows=None,
        placement_mode=None,
        vs_ai=None,
        ai_first=None,
        ai_level=None,
    ):
        self.cols = cols if cols is not None else getattr(self, "cols", DEFAULT_COLS)
        self.rows = rows if rows is not None else getattr(self, "rows", DEFAULT_ROWS)
        self.placement_mode = (
            placement_mode
            if placement_mode is not None
            else getattr(self, "placement_mode", "manual")
        )
        self.vs_ai = vs_ai if vs_ai is not None else getattr(self, "vs_ai", False)
        self.ai_first = (
            ai_first if ai_first is not None else getattr(self, "ai_first", False)
        )
        self.ai_level = (
            ai_level if ai_level is not None else getattr(self, "ai_level", "medium")
        )
        self.ai_player = (1 if self.ai_first else 2) if self.vs_ai else None

        self.owner = [[0 for _ in range(self.rows)] for _ in range(self.cols)]
        self.kind = [[None for _ in range(self.rows)] for _ in range(self.cols)]
        self.cities = {1: None, 2: None}
        self.forts = {1: [], 2: []}
        self.stage = "cities"
        self.city_turn = 1
        self.turn = 1
        self.started = False
        self.winner = None
        self.end_reason = None
        self.last_ai_move = None

    def is_ai_turn(self):
        if not self.vs_ai or self.stage == "over":
            return False
        if self.stage == "cities":
            return self.placement_mode == "manual" and self.city_turn == self.ai_player
        return self.turn == self.ai_player

    def awaiting_ai_start(self):
        return (
            self.vs_ai
            and self.ai_first
            and self.placement_mode == "manual"
            and not self.started
            and self.stage == "cities"
            and self.cities[1] is None
            and self.cities[2] is None
        )

    def neighbors(self, c, r):
        if c % 2 == 0:
            candidates = [
                (c - 1, r - 1),
                (c - 1, r),
                (c + 1, r - 1),
                (c + 1, r),
                (c, r - 1),
                (c, r + 1),
            ]
        else:
            candidates = [
                (c - 1, r),
                (c - 1, r + 1),
                (c + 1, r),
                (c + 1, r + 1),
                (c, r - 1),
                (c, r + 1),
            ]
        return [
            (x, y)
            for x, y in candidates
            if 0 <= x < self.cols and 0 <= y < self.rows
        ]

    def place_city(self, c, r):
        if self.stage != "cities" or self.kind[c][r] is not None:
            return False
        p = self.city_turn
        self.kind[c][r] = "city"
        self.owner[c][r] = p
        self.cities[p] = (c, r)
        self.started = True
        if self.vs_ai and p == self.ai_player:
            self.last_ai_move = (c, r)
        if p == 1:
            self.city_turn = 2
        else:
            self.stage = "forts"
            self.turn = 1
        return True

    def place_cities_randomly(self):
        if self.started or self.cities[1] is not None or self.cities[2] is not None:
            return False
        cells = random.sample(
            [(c, r) for c in range(self.cols) for r in range(self.rows)], 2
        )
        for p, pos in zip(PLAYERS, cells):
            c, r = pos
            self.cities[p] = pos
            self.kind[c][r] = "city"
            self.owner[c][r] = p
        self.last_ai_move = None
        self.stage = "forts"
        self.turn = 1
        return True

    def place_first_fort(self, p, c, r):
        city = self.cities[p]
        return (c, r) in self.neighbors(*city) and self.kind[c][r] is None

    def territory_cells(self, p):
        return {
            (c, r)
            for c in range(self.cols)
            for r in range(self.rows)
            if self.owner[c][r] == p
        }

    def neutral_accessible_cells(self, p):
        accessible = set()
        for c, r in self.territory_cells(p):
            for x, y in self.neighbors(c, r):
                if self.kind[x][y] is None and self.owner[x][y] == 0:
                    accessible.add((x, y))
        return accessible

    def neutral_reachable_region(self, p):
        start = self.neutral_accessible_cells(p)
        visited = set(start)
        queue = deque(start)
        while queue:
            c, r = queue.popleft()
            for x, y in self.neighbors(c, r):
                if (
                    (x, y) not in visited
                    and self.kind[x][y] is None
                    and self.owner[x][y] == 0
                ):
                    visited.add((x, y))
                    queue.append((x, y))
        return visited

    def has_connecting_neutral_chain(self):
        target = self.neutral_accessible_cells(2)
        if not target:
            return False
        start = self.neutral_accessible_cells(1)
        if not start:
            return False
        if start & target:
            return True
        visited = set(start)
        queue = deque(start)
        while queue:
            c, r = queue.popleft()
            for x, y in self.neighbors(c, r):
                if (
                    (x, y) not in visited
                    and self.kind[x][y] is None
                    and self.owner[x][y] == 0
                ):
                    if (x, y) in target:
                        return True
                    visited.add((x, y))
                    queue.append((x, y))
        return False

    def legal_moves(self, p):
        if self.cities[p] is None:
            return set()
        if len(self.forts[p]) == 0:
            return {
                pos
                for pos in self.neighbors(*self.cities[p])
                if self.kind[pos[0]][pos[1]] is None
            }

        legal = {
            (c, r)
            for c in range(self.cols)
            for r in range(self.rows)
            if self.kind[c][r] is None and self.owner[c][r] == p
        }
        legal.update(self.neutral_accessible_cells(p))
        return legal

    def neutral_legal_moves(self, p):
        return self.neutral_accessible_cells(p)

    def can_capture_enemy(self, p):
        enemy = 3 - p
        for c, r in self.legal_moves(p):
            for x, y in self.neighbors(c, r):
                if self.kind[x][y] is None and self.owner[x][y] == enemy:
                    return True
        return False

    def can_continue_game(self):
        return (
            self.has_connecting_neutral_chain()
            or self.can_capture_enemy(1)
            or self.can_capture_enemy(2)
        )

    def place_fort(self, p, c, r):
        if self.kind[c][r] is not None:
            return False
        if len(self.forts[p]) == 0:
            if not self.place_first_fort(p, c, r):
                return False
        elif (c, r) not in self.legal_moves(p):
            return False
        self.kind[c][r] = "fort"
        self.owner[c][r] = p
        self.started = True
        self.forts[p].append((c, r))
        if self.vs_ai and p == self.ai_player:
            self.last_ai_move = (c, r)
        for x, y in self.neighbors(c, r):
            if self.kind[x][y] is None:
                self.owner[x][y] = p
        return True

    def count(self, p):
        return sum(
            1
            for c in range(self.cols)
            for r in range(self.rows)
            if self.owner[c][r] == p
        )

    def neutral_count(self):
        return sum(
            1
            for c in range(self.cols)
            for r in range(self.rows)
            if self.kind[c][r] is None and self.owner[c][r] == 0
        )

    def finish(self):
        region_1 = self.neutral_reachable_region(1)
        region_2 = self.neutral_reachable_region(2)
        for c, r in region_1 - region_2:
            self.owner[c][r] = 1
        for c, r in region_2 - region_1:
            self.owner[c][r] = 2

        a, b = self.count(1), self.count(2)
        self.end_reason = (
            "Захоплення чужої території більше неможливе; "
            "нейтральні клітинки передано суміжним власникам"
        )
        self.winner = 1 if a > b else 2 if b > a else 0
        self.stage = "over"

    def after_move(self):
        if not self.can_continue_game():
            self.finish()
            return
        next_player = 3 - self.turn
        if self.legal_moves(next_player):
            self.turn = next_player

    def _choose_ai_city(self):
        free = [
            (c, r)
            for c in range(self.cols)
            for r in range(self.rows)
            if self.kind[c][r] is None
        ]
        if not free:
            return None
        if self.ai_level == "easy":
            return random.choice(free)

        cx, cy = (self.cols - 1) / 2.0, (self.rows - 1) / 2.0
        enemy_city = self.cities[3 - self.ai_player]

        def city_score(pos):
            c, r = pos
            deg = len(self.neighbors(c, r))
            center_dist = abs(c - cx) + abs(r - cy)
            score = deg * 3.0 - center_dist * 0.7
            if enemy_city is not None:
                dist_enemy = abs(c - enemy_city[0]) + abs(r - enemy_city[1])
                if self.ai_level == "hard":
                    score -= abs(dist_enemy - 3.5) * 1.1
                else:
                    score -= abs(dist_enemy - 4.0) * 0.6
            return score + random.uniform(-0.25, 0.25)

        return max(free, key=city_score)

    def _frontline_context(self, p):
        enemy = 3 - p
        enemy_cells = self.territory_cells(enemy)
        enemy_reach = self.neutral_reachable_region(enemy)
        contested_neutrals = set(enemy_reach)
        for ec, er in enemy_cells:
            for nx, ny in self.neighbors(ec, er):
                if self.kind[nx][ny] is None and self.owner[nx][ny] == 0:
                    contested_neutrals.add((nx, ny))
        return enemy_cells, contested_neutrals

    def _evaluate_move(self, p, move, enemy_cells=None, contested_neutrals=None):
        c, r = move
        enemy = 3 - p
        captured_enemy = 0
        captured_contested_neutral = 0
        captured_safe_neutral = 0

        if self.owner[c][r] == enemy:
            captured_enemy += 1
        elif self.owner[c][r] == 0:
            if contested_neutrals is None or (c, r) in contested_neutrals:
                captured_contested_neutral += 1
            else:
                captured_safe_neutral += 1

        for x, y in self.neighbors(c, r):
            if self.kind[x][y] is None:
                if self.owner[x][y] == enemy:
                    captured_enemy += 1
                elif self.owner[x][y] == 0:
                    if contested_neutrals is None or (x, y) in contested_neutrals:
                        captured_contested_neutral += 1
                    else:
                        captured_safe_neutral += 1

        if self.ai_level == "hard":
            score = captured_enemy * 6.0 + captured_contested_neutral * 1.4
            if captured_enemy == 0 and captured_contested_neutral == 0:
                score -= 4.0 + captured_safe_neutral * 0.5
            if enemy_cells:
                min_dist = min(abs(c - ec) + abs(r - er) for ec, er in enemy_cells)
                score -= min_dist * 0.85
            enemy_city = self.cities[enemy]
            if enemy_city is not None and (c, r) in self.neighbors(*enemy_city):
                score += 2.2
            cx, cy = (self.cols - 1) / 2.0, (self.rows - 1) / 2.0
            score -= (abs(c - cx) + abs(r - cy)) * 0.12
        else:
            score = (
                captured_enemy * 3.0
                + (captured_contested_neutral + captured_safe_neutral) * 1.3
            )
            cx, cy = (self.cols - 1) / 2.0, (self.rows - 1) / 2.0
            score -= (abs(c - cx) + abs(r - cy)) * 0.15

        return score

    def _simulate_after_move(self, p, move):
        c, r = move
        enemy = 3 - p
        saved_owners = {}
        affected = [(c, r)] + [
            (x, y) for x, y in self.neighbors(c, r) if self.kind[x][y] is None
        ]
        for x, y in affected:
            saved_owners[(x, y)] = self.owner[x][y]
            self.owner[x][y] = p
        self.kind[c][r] = "fort"
        self.forts[p].append((c, r))

        enemy_moves = list(self.legal_moves(enemy))
        best_enemy_reply = 0.0
        if enemy_moves:
            e_enemy_cells, e_contested = self._frontline_context(enemy)
            enemy_moves.sort(
                key=lambda m: self._evaluate_move(enemy, m, e_enemy_cells, e_contested),
                reverse=True,
            )
            for em in enemy_moves[:10]:
                val = self._evaluate_move(enemy, em, e_enemy_cells, e_contested)
                if val > best_enemy_reply:
                    best_enemy_reply = val

        self.forts[p].pop()
        self.kind[c][r] = None
        for (x, y), old_owner in saved_owners.items():
            self.owner[x][y] = old_owner

        return best_enemy_reply

    def choose_ai_move(self):
        if not self.is_ai_turn():
            return None
        if self.stage == "cities":
            return self._choose_ai_city()

        p = self.ai_player
        moves = list(self.legal_moves(p))
        if not moves:
            return None

        if self.ai_level == "easy":
            enemy_cells, contested = self._frontline_context(p)
            weights = [
                max(0.2, 1.0 + self._evaluate_move(p, m, enemy_cells, contested))
                for m in moves
            ]
            return random.choices(moves, weights=weights, k=1)[0]

        if self.ai_level == "medium":
            return max(
                moves,
                key=lambda m: self._evaluate_move(p, m) + random.uniform(-0.15, 0.15),
            )

        enemy_cells, contested = self._frontline_context(p)
        scored = [
            (self._evaluate_move(p, m, enemy_cells, contested), m) for m in moves
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        top_candidates = scored[:20]

        best_move = top_candidates[0][1]
        best_total = -10**9
        for immediate_score, move in top_candidates:
            enemy_reply = self._simulate_after_move(p, move)
            total = immediate_score - enemy_reply * 0.72 + random.uniform(-0.08, 0.08)
            if total > best_total:
                best_total = total
                best_move = move
        return best_move

    def perform_ai_step(self):
        if not self.is_ai_turn():
            return None
        move = self.choose_ai_move()
        if move is None:
            return None
        c, r = move
        if self.stage == "cities":
            if self.place_city(c, r):
                return ("city", c, r)
        else:
            if self.place_fort(self.ai_player, c, r):
                self.after_move()
                return ("fort", c, r)
        return None
