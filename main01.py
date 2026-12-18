# -*- coding: utf-8 -*-
"""
THE JOUST — Android / Kivy Client (version 0.9.2)
Clean board without floating zoom buttons:
- Pinch-to-zoom and single-finger pan on touchscreen
- Mouse wheel zoom and drag-to-pan on desktop
- Supports portrait & landscape rotation and bundled assets/markers icons
"""
import math
import os
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Mesh, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scatter import Scatter
from kivy.uix.spinner import Spinner
from kivy.uix.stencilview import StencilView
from kivy.uix.widget import Widget

from game_core import (
    COLORS,
    DARK,
    DEFAULT_COLS,
    DEFAULT_ROWS,
    MAX_CELL,
    MAX_COLS,
    MAX_ROWS,
    MIN_CELL,
    MIN_SIZE,
    NAMES,
    Game,
)

MARGIN_X, MARGIN_Y = 24, 24


def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
        alpha,
    )


class HexBoardWidget(Widget):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        self.cell_size = 36.0
        self._touch_start = {}
        self._moved = {}

    def compute_board_geometry(self, view_w, view_h):
        g = self.app_ref.game
        width_factor = 1.5 * (g.cols - 1) + 2
        height_factor = math.sqrt(3) * (g.rows - 1) + 0.8660254 + 2
        usable_w = max(1.0, view_w - 2 * MARGIN_X)
        usable_h = max(1.0, view_h - 2 * MARGIN_Y)
        fit_side = min(MAX_CELL, usable_w / width_factor, usable_h / height_factor)
        self.cell_size = max(float(MIN_CELL), float(fit_side))
        board_w = 2 * MARGIN_X + width_factor * self.cell_size
        board_h = 2 * MARGIN_Y + height_factor * self.cell_size
        self.size = (board_w, board_h)

    def center_of(self, c, r):
        x = MARGIN_X + self.cell_size + c * self.cell_size * 1.5
        y_from_top = (
            MARGIN_Y
            + self.cell_size
            + r * self.cell_size * math.sqrt(3)
            + (self.cell_size * 0.8660254 if c % 2 else 0.0)
        )
        y = self.height - y_from_top
        return x, y

    def marker_path(self, marker_kind, marker_color):
        mapping = {
            ("city", "purple"): "gp.jpg",
            ("city", "green"): "gg.jpg",
            ("fort", "purple"): "fp.jpg",
            ("fort", "green"): "fg.jpg",
        }
        fname = mapping.get((marker_kind, marker_color))
        if not fname:
            return None
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", fname)
        return p if os.path.exists(p) else None


    def redraw(self):
        self.canvas.clear()
        g = self.app_ref.game
        legal = (
            g.legal_moves(g.turn)
            if (g.stage == "forts" and not g.is_ai_turn())
            else set()
        )
        ai_highlight = g.last_ai_move if g.vs_ai else None

        with self.canvas:
            Color(*hex_to_rgba("#252832"))
            Rectangle(pos=(0, 0), size=self.size)

            for c in range(g.cols):
                for r in range(g.rows):
                    cx, cy = self.center_of(c, r)
                    verts = []
                    ring = []
                    for i in range(6):
                        ang = math.radians(60 * i)
                        vx = cx + self.cell_size * math.cos(ang)
                        vy = cy + self.cell_size * math.sin(ang)
                        verts.extend([vx, vy, 0, 0])
                        ring.extend([vx, vy])

                    Color(*hex_to_rgba(COLORS[g.owner[c][r]]))
                    Mesh(
                        vertices=verts,
                        indices=[0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5],
                        mode="triangle_fan",
                    )

                    if ai_highlight == (c, r):
                        Color(*hex_to_rgba("#38bdf8"))
                        Line(points=ring, close=True, width=2.4)
                    elif (c, r) in legal:
                        Color(*hex_to_rgba("#ffe36e"))
                        Line(points=ring, close=True, width=2.2)
                    else:
                        Color(*hex_to_rgba("#aeb3bd"))
                        Line(points=ring, close=True, width=1.0)

                    kind = g.kind[c][r]
                    if kind in ("city", "fort"):
                        p = g.owner[c][r]
                        m_kind = "city" if kind == "city" else "fort"
                        m_color = "purple" if p == 1 else "green"
                        img_path = self.marker_path(m_kind, m_color)
                        if img_path:
                            icon_sz = self.cell_size * 1.45
                            Color(1, 1, 1, 1)
                            Rectangle(
                                source=img_path,
                                pos=(cx - icon_sz / 2.0, cy - icon_sz / 2.0),
                                size=(icon_sz, icon_sz),
                            )
                        else:
                            Color(*hex_to_rgba(DARK[p]))
                            rad = self.cell_size * (0.48 if kind == "city" else 0.34)
                            Ellipse(pos=(cx - rad, cy - rad), size=(rad * 2, rad * 2))
                    elif g.owner[c][r]:
                        Color(*hex_to_rgba(DARK[g.owner[c][r]]))
                        rad = self.cell_size * 0.14
                        Ellipse(pos=(cx - rad, cy - rad), size=(rad * 2, rad * 2))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self._touch_start[touch.uid] = touch.pos
            self._moved[touch.uid] = False
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.uid in self._touch_start:
            sx, sy = self._touch_start[touch.uid]
            if (touch.x - sx) ** 2 + (touch.y - sy) ** 2 > dp(10) ** 2:
                self._moved[touch.uid] = True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        was_valid = touch.uid in self._touch_start
        moved = self._moved.pop(touch.uid, True)
        self._touch_start.pop(touch.uid, None)
        if was_valid and not moved and len(self._touch_start) == 0:
            if self.collide_point(*touch.pos):
                self.app_ref.handle_board_tap(touch.x, touch.y)
                return True
        return super().on_touch_up(touch)


class BoardScatter(Scatter):
    def __init__(self, viewport_ref, **kwargs):
        super().__init__(**kwargs)
        self.viewport_ref = viewport_ref

    def on_touch_down(self, touch):
        if getattr(touch, "is_mouse_scrolling", False) and self.viewport_ref.collide_point(
            *self.viewport_ref.to_widget(*touch.pos)
        ):
            factor = 1.12 if touch.button == "scrolldown" else 1 / 1.12
            new_scale = max(self.scale_min, min(self.scale_max, self.scale * factor))
            self.scale = new_scale
            return True
        return super().on_touch_down(touch)


class BoardViewport(StencilView):
    def __init__(self, app_ref, **kwargs):
        super().__init__(**kwargs)
        self.app_ref = app_ref
        self.scatter = BoardScatter(
            viewport_ref=self,
            do_rotation=False,
            do_translation=True,
            do_scale=True,
            scale_min=0.5,
            scale_max=3.5,
            auto_bring_to_front=False,
        )
        self.board = HexBoardWidget(app_ref)
        self.scatter.add_widget(self.board)
        self.add_widget(self.scatter)
        self.bind(pos=self._on_resize, size=self._on_resize)

    def _on_resize(self, *_):
        self.app_ref.refresh_ui(refit=True)

    def fit_and_center(self):
        if self.width <= 1 or self.height <= 1:
            return
        self.board.compute_board_geometry(self.width, self.height)
        fit_scale = min(
            1.0,
            self.width / max(1.0, self.board.width),
            self.height / max(1.0, self.board.height),
        )
        self.scatter.scale = max(self.scatter.scale_min, fit_scale)
        self.scatter.size = self.board.size
        scaled_w = self.board.width * self.scatter.scale
        scaled_h = self.board.height * self.scatter.scale
        self.scatter.pos = (
            self.x + (self.width - scaled_w) / 2.0,
            self.y + (self.height - scaled_h) / 2.0,
        )


class TheJoustMobileApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.game = Game()
        self._ai_event = None
        self._warn_text = ""

    def build(self):
        Window.clearcolor = hex_to_rgba("#1e2029")
        root = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(6))

        header = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.title_lbl = Label(
            text="THE JOUST 0.9.2",
            font_size="15sp",
            bold=True,
            halign="left",
            valign="middle",
        )
        self.title_lbl.bind(size=self.title_lbl.setter("text_size"))
        self.score_lbl = Label(
            text="1 : 1",
            font_size="15sp",
            bold=True,
            halign="right",
            valign="middle",
        )
        self.score_lbl.bind(size=self.score_lbl.setter("text_size"))
        header.add_widget(self.title_lbl)
        header.add_widget(self.score_lbl)
        root.add_widget(header)

        self.viewport = BoardViewport(self)
        root.add_widget(self.viewport)

        self.status_lbl = Label(
            text="",
            size_hint_y=None,
            height=dp(48),
            font_size="14sp",
            halign="center",
            valign="middle",
        )
        self.status_lbl.bind(size=self.status_lbl.setter("text_size"))
        root.add_widget(self.status_lbl)

        controls = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.btn_settings = Button(text="Налаштування", font_size="14sp")
        self.btn_settings.bind(on_release=lambda *_: self.open_settings_popup())

        self.btn_action = Button(text="Старт", font_size="14sp")
        self.btn_action.bind(on_release=lambda *_: self.on_action_pressed())

        self.btn_new = Button(text="Нова гра", font_size="14sp")
        self.btn_new.bind(on_release=lambda *_: self.new_game())

        controls.add_widget(self.btn_settings)
        controls.add_widget(self.btn_action)
        controls.add_widget(self.btn_new)
        root.add_widget(controls)

        self.refresh_ui(refit=True)
        return root

    def refresh_ui(self, refit=False):
        g = self.game
        if refit:
            self.viewport.fit_and_center()
        self.viewport.board.redraw()

        self.title_lbl.text = f"THE JOUST  |  {g.cols}×{g.rows}"
        self.score_lbl.text = (
            f"Фіол: {g.count(1)}  |  Зел: {g.count(2)}  |  Нейтр: {g.neutral_count()}"
        )

        self.btn_settings.disabled = g.started
        if g.awaiting_ai_start():
            self.btn_action.text = "Старт"
            self.btn_action.disabled = False
            self.btn_action.opacity = 1
        elif (
            g.placement_mode == "random"
            and not g.started
            and g.cities[1] is None
            and g.cities[2] is None
        ):
            self.btn_action.text = "Випадково"
            self.btn_action.disabled = False
            self.btn_action.opacity = 1
        else:
            self.btn_action.disabled = True
            self.btn_action.opacity = 0

        if self._warn_text:
            msg = self._warn_text
            self._warn_text = ""
        elif g.stage == "cities":
            if g.awaiting_ai_start():
                msg = "Натисніть «Старт», щоб комп'ютер зробив перший хід."
            elif g.placement_mode == "random":
                msg = "Натисніть «Випадково», щоб розставити міста."
            elif g.is_ai_turn():
                msg = f"Комп'ютер ({NAMES[g.city_turn]}) обирає місце для міста..."
            else:
                msg = f"Розміщення міст: хід {NAMES[g.city_turn]}. Торкніться клітинки."
        elif g.stage == "forts":
            if g.is_ai_turn():
                msg = f"Комп'ютер ({NAMES[g.turn]}) обмірковує хід..."
            else:
                msg = f"Хід: {NAMES[g.turn]}. Оберіть підсвічену клітинку."
        else:
            res = "Нічия" if g.winner == 0 else f"Переміг: {NAMES[g.winner]}"
            msg = f"{res}! Рахунок {g.count(1)} : {g.count(2)}"
        self.status_lbl.text = msg

    def cancel_ai(self):
        if self._ai_event is not None:
            self._ai_event.cancel()
            self._ai_event = None

    def schedule_ai_if_needed(self):
        self.cancel_ai()
        if self.game.is_ai_turn() and not self.game.awaiting_ai_start():
            self._ai_event = Clock.schedule_once(self._run_ai_step, 0.35)

    def _run_ai_step(self, *_):
        self._ai_event = None
        if not self.game.is_ai_turn():
            return
        self.game.perform_ai_step()
        self.refresh_ui()
        self.schedule_ai_if_needed()

    def on_action_pressed(self):
        g = self.game
        if g.awaiting_ai_start():
            g.perform_ai_step()
            self.refresh_ui()
            self.schedule_ai_if_needed()
        elif (
            g.placement_mode == "random"
            and not g.started
            and g.cities[1] is None
            and g.cities[2] is None
        ):
            g.place_cities_randomly()
            self.refresh_ui()
            self.schedule_ai_if_needed()

    def handle_board_tap(self, bx, by):
        g = self.game
        if (
            g.stage == "over"
            or g.is_ai_turn()
            or g.awaiting_ai_start()
            or (g.stage == "cities" and g.placement_mode == "random")
        ):
            return
        board = self.viewport.board
        target = None
        best = 10**12
        for c in range(g.cols):
            for r in range(g.rows):
                cx, cy = board.center_of(c, r)
                d = (bx - cx) ** 2 + (by - cy) ** 2
                if d < best:
                    best, target = d, (c, r)
        if target is None or best > board.cell_size * board.cell_size:
            return
        c, r = target
        if g.stage == "cities":
            if not g.place_city(c, r):
                self._warn_text = "Клітинка зайнята. Оберіть іншу."
                self.refresh_ui()
                return
        else:
            if not g.place_fort(g.turn, c, r):
                self._warn_text = "Тут будувати не можна. Оберіть підсвічену."
                self.refresh_ui()
                return
            g.after_move()
        self.refresh_ui()
        self.schedule_ai_if_needed()

    def new_game(self):
        self.cancel_ai()
        self.game.reset()
        self.refresh_ui(refit=True)
        self.schedule_ai_if_needed()

    def open_settings_popup(self):
        if self.game.started:
            return
        g = self.game
        content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        row1 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row1.add_widget(Label(text="Стовпців (6..47):"))
        cols_spin = Spinner(
            text=str(g.cols),
            values=[str(i) for i in range(MIN_SIZE, MAX_COLS + 1)],
        )
        row1.add_widget(cols_spin)
        content.add_widget(row1)

        row2 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row2.add_widget(Label(text="Рядків (6..16):"))
        rows_spin = Spinner(
            text=str(g.rows),
            values=[str(i) for i in range(MIN_SIZE, MAX_ROWS + 1)],
        )
        row2.add_widget(rows_spin)
        content.add_widget(row2)

        row3 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row3.add_widget(Label(text="Міста:"))
        mode_spin = Spinner(
            text="Вручну" if g.placement_mode == "manual" else "Випадково",
            values=["Вручну", "Випадково"],
        )
        row3.add_widget(mode_spin)
        content.add_widget(row3)

        row4 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row4.add_widget(Label(text="Проти комп'ютера:"))
        ai_chk = CheckBox(active=g.vs_ai)
        row4.add_widget(ai_chk)
        content.add_widget(row4)

        row5 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row5.add_widget(Label(text="Перший хід:"))
        first_spin = Spinner(
            text="Комп'ютер" if g.ai_first else "Людина",
            values=["Людина", "Комп'ютер"],
        )
        row5.add_widget(first_spin)
        content.add_widget(row5)

        level_map_to_ua = {"easy": "Легкий", "medium": "Середній", "hard": "Важкий"}
        level_map_from_ua = {"Легкий": "easy", "Середній": "medium", "Важкий": "hard"}
        row6 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        row6.add_widget(Label(text="Складність:"))
        lvl_spin = Spinner(
            text=level_map_to_ua.get(g.ai_level, "Середній"),
            values=["Легкий", "Середній", "Важкий"],
        )
        row6.add_widget(lvl_spin)
        content.add_widget(row6)

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        popup = Popup(
            title="Налаштування гри",
            content=content,
            size_hint=(0.9, None),
            height=dp(360),
        )

        def apply_settings(*_):
            self.cancel_ai()
            new_cols = int(cols_spin.text)
            new_rows = int(rows_spin.text)
            new_mode = "manual" if mode_spin.text == "Вручну" else "random"
            new_vs_ai = bool(ai_chk.active)
            new_ai_first = first_spin.text == "Комп'ютер"
            new_level = level_map_from_ua[lvl_spin.text]
            self.game.reset(
                new_cols, new_rows, new_mode, new_vs_ai, new_ai_first, new_level
            )
            popup.dismiss()
            self.refresh_ui(refit=True)
            self.schedule_ai_if_needed()

        btn_cancel = Button(text="Скасувати")
        btn_cancel.bind(on_release=popup.dismiss)
        btn_ok = Button(text="Застосувати")
        btn_ok.bind(on_release=apply_settings)
        btns.add_widget(btn_cancel)
        btns.add_widget(btn_ok)
        content.add_widget(btns)
        popup.open()


if __name__ == "__main__":
    try:
        from kivy.app import App
        for obj in list(globals().values()):
            if isinstance(obj, type) and issubclass(obj, App) and obj is not App:
                obj().run()
                break
    except Exception:
        import traceback
        from kivy.base import runTouchApp
        from kivy.uix.label import Label
        runTouchApp(Label(text=traceback.format_exc(), text_size=(800, None)))

