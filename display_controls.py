"""Shared display preference and compact audio controls."""

from math import pi, sin, cos
from kivy.app import App
from kivy.graphics import Color, Line
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.popup import Popup

from kivy.uix.boxlayout import BoxLayout
from scene_study import InlineIcon, row


from kivy.properties import BooleanProperty, NumericProperty
from kivy.graphics import RoundedRectangle, Ellipse
from kivy.animation import Animation
from kivy.uix.scrollview import ScrollView


class SlideToggle(Widget):
    active = BooleanProperty(False)
    fraction = NumericProperty(0)

    def __init__(self, **kw):
        super().__init__(size_hint=(None, None), size=(dp(62), dp(44)), **kw)
        self.fraction = float(self.active)
        self.drag = None
        self.bind(pos=self.draw, size=self.draw, fraction=self.draw, active=self.slide)
        self.draw()

    def slide(self, *_):
        Animation.cancel_all(self, "fraction")
        Animation(fraction=float(self.active), d=0.16, t="out_quad").start(self)

    def draw(self, *_):
        self.canvas.clear()
        t = self.fraction
        x, y = self.center_x - dp(27), self.center_y - dp(15)
        with self.canvas:
            Color(0.72 - 0.65 * t, 0.74 - 0.15 * t, 0.76 - 0.44 * t, 1)
            RoundedRectangle(pos=(x, y), size=(dp(54), dp(30)), radius=[dp(15)])
            Color(1 - 0.93 * t, 1 - 0.41 * t, 1 - 0.68 * t, 1)
            RoundedRectangle(pos=(x + dp(1), y + dp(1)), size=(dp(52), dp(28)), radius=[dp(14)])
            Color(0.12, 0.16, 0.2, 0.28)
            Ellipse(pos=(x + dp(2 + 24 * t), y + dp(1.5)), size=(dp(26), dp(26)))
            Color(1, 1, 1, 1)
            Ellipse(pos=(x + dp(3 + 24 * t), y + dp(3)), size=(dp(24), dp(24)))

    def on_touch_down(self, touch):
        if self.drag is None and self.collide_point(*touch.pos) and not touch.is_mouse_scrolling:
            Animation.cancel_all(self, "fraction")
            self.drag = (touch.x, self.fraction)
            touch.grab(self)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and self.drag:
            self.fraction = max(0, min(1, self.drag[1] + (touch.x - self.drag[0]) / dp(24)))
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self and self.drag:
            delta = touch.x - self.drag[0]
            touch.ungrab(self)
            self.drag = None
            self.active = not self.active if abs(delta) < dp(4) else self.fraction >= 0.5
            self.slide()
            return True
        return super().on_touch_up(touch)


class Gear(ButtonBehavior, Widget):
    def __init__(self, app):
        super().__init__(size_hint=(None, None), size=(dp(44), dp(44)), pos_hint={"center_y": 0.5})
        self.app = app
        self.bind(pos=self.draw, size=self.draw, state=self.draw)
        self.draw()

    def draw(self, *_):
        self.canvas.clear()
        x, y = self.center
        with self.canvas:
            Color(*((0.76, 0.09, 0.19, 1) if self.state == "down" else (0.3, 0.26, 0.27, 1)))
            points = []
            for i in range(8):
                for offset, r in [(-0.32, 8), (-0.20, 11), (0.20, 11), (0.32, 8)]:
                    a = (i + offset) * pi / 4
                    points.extend([x + dp(r) * cos(a), y + dp(r) * sin(a)])
            Line(points=points, close=True, width=dp(0.9))
            Line(circle=(x, y, dp(3.4)), width=dp(0.9))

    def on_release(self):
        from main import label, button, color

        app = self.app
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(8))
        from main import vertical
        from kivy.core.window import Window
        from dialogue_voice import speech_preferences

        switch = SlideToggle(active=app.show_pinyin)
        box.add_widget(row(label("Hiển thị Pinyin", 16), switch))
        popup = Popup(
            title="Cài đặt",
            title_font="StudyFont",
            title_color=color("#271D21"),
            separator_color=color("#BF1632"),
            background="",
            background_color=(1, 1, 1, 1),
            size_hint=(0.93, None),
            height=min(Window.height * 0.92, dp(256)),
            content=box,
        )

        def summary():
            return "Giọng đọc A/B · Tốc độ " + speech_preferences(app.study)["rate"] + "×"

        def expand(*_):
            if getattr(app, "conversation", None):
                app.conversation.pause()
            app.stop_dialogue_audio()
            box.clear_widgets()
            popup.title = "Giọng đọc A/B và tốc độ"
            popup.height = min(Window.height * 0.92, dp(680))
            scroll = ScrollView(do_scroll_x=False)
            body = vertical()
            scroll.add_widget(body)
            box.add_widget(scroll)
            app.dialogue_voice_settings(body)
            box.add_widget(button("Xong", lambda *_: popup.dismiss(), True))

        box.add_widget(button(summary(), expand))
        app.display_popup = popup

        def cleanup(*_):
            app.display_popup = None
            if getattr(app, "_dialogue_voice_poll", None):
                app._dialogue_voice_poll.cancel()
                app._dialogue_voice_poll = None
            if switch.parent is None or switch.parent.parent is None:
                app.stop_dialogue_audio()

        popup.bind(on_dismiss=cleanup)

        def change(_, active):
            app.show_pinyin = active
            app.persist_settings()

        switch.bind(active=change)
        box.add_widget(button("Xong", lambda *_: popup.dismiss(), True))
        popup.open()


class Reading(Label):
    def __init__(self, py, size=15, meaning=""):
        super().__init__(
            font_name="StudyFont",
            font_size=sp(size),
            color=(0.22, 0.19, 0.2, 1),
            size_hint_y=None,
            halign="left",
        )
        self.full = "  ·  ".join(filter(None, [py, meaning]))
        self.plain = meaning
        self.bind(
            width=lambda w, v: setattr(w, "text_size", (max(1, v), None)),
            texture_size=lambda w, v: setattr(w, "height", v[1] + dp(8) if w.text else 0),
        )
        app = App.get_running_app()
        app.bind(show_pinyin=self.update_text)
        self.update_text(app, app.show_pinyin)

    def update_text(self, app, active):
        self.text = self.full if active else self.plain
        if not self.text:
            self.height = 0


def playback(title, callback, primary=False):
    from main import label

    icon = InlineIcon("sound", callback)
    bar = row(label(title, 16), icon)
    bar.bind(disabled=lambda w, v: setattr(w, "opacity", 0.4 if v else 1))
    return bar


def voiced(widget, icon):
    return row(widget, icon)
