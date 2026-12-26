"""Lesson references and short meaning reviews."""

import random
import re
import feedback
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import escape_markup
from learning import Entry, save_deck


from math import cos, sin, pi
from weakref import WeakSet
from kivy.graphics import Color, Line, Mesh
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.widget import Widget


class WordText(ButtonBehavior, Label):
    def __init__(self, text, callback):
        ink = (0.13, 0.11, 0.12, 1)
        super().__init__(
            text=text,
            font_name="StudyFont",
            font_size=sp(22),
            bold=True,
            color=ink,
            size_hint_y=None,
            halign="left",
            valign="middle",
        )
        self.bind(
            width=lambda w, v: setattr(w, "text_size", (max(1, v), None)),
            texture_size=lambda w, v: setattr(w, "height", max(dp(44), v[1] + dp(6))),
            on_release=callback,
        )
        # StudyFont only ships a regular face. Reinforce strokes with a shifted copy.
        from kivy.graphics import Rectangle

        with self.canvas.after:
            Color(*ink)
            layer = Rectangle(size=(0, 0))

        def sync(*_):
            layer.texture = self.texture
            layer.size = self.texture_size
            layer.pos = (
                int(self.center_x - self.texture_size[0] / 2) + max(1, round(dp(0.7))),
                int(self.center_y - self.texture_size[1] / 2),
            )

        self.bind(texture=sync, texture_size=sync, pos=sync, size=sync)


class InlineIcon(ButtonBehavior, Widget):
    def __init__(self, kind, callback, saved=False):
        super().__init__(size_hint=(None, None), size=(dp(44), dp(44)), pos_hint={"center_y": 0.5})
        self.kind = kind
        self.saved = saved
        self.bind(pos=self.draw, size=self.draw, state=self.draw, on_release=callback)
        self.draw()

    def draw(self, *_):
        self.canvas.clear()
        x, y = self.center
        unit = dp(0.91 if self.state == "down" else 1)
        with self.canvas:
            if self.kind == "star":
                Color(*((0.07, 0.64, 0.31, 1) if self.saved else (0.44, 0.47, 0.49, 1)))
                points = []
                for i in range(10):
                    r = unit * (11 if i % 2 == 0 else 5.2)
                    points.extend([x + r * sin(i * pi / 5), y + r * cos(i * pi / 5)])
                if self.saved:
                    vertices = [x, y, 0, 0]
                    for i in range(0, 20, 2):
                        vertices.extend([points[i], points[i + 1], 0, 0])
                    Mesh(vertices=vertices, indices=list(range(11)) + [1], mode="triangle_fan")
                Line(points=points, close=True, width=dp(0.88))
            else:
                Color(0.76, 0.09, 0.19, 1)
                vertices = []
                for a, b in [(-1, 0), (-10, -3.5), (-6, -3.5), (-1, -8), (-1, 8), (-6, 3.5), (-10, 3.5)]:
                    vertices.extend([x + a * unit, y + b * unit, 0, 0])
                Mesh(vertices=vertices, indices=list(range(7)) + [1], mode="triangle_fan")
                for r in (6, 10):
                    Line(
                        points=[
                            v
                            for i in range(-8, 9)
                            for v in (x + unit * r * cos(i * 0.1), y + unit * r * sin(i * 0.1))
                        ],
                        width=dp(0.88),
                    )


def audio(scene, text):
    return InlineIcon("sound", lambda *_: scene.app.speak_grammar(text))


def row(*buttons):
    bar = BoxLayout(size_hint_y=None, spacing=dp(5))

    def resize(*_):
        bar.height = max(b.height for b in buttons)

    for b in buttons:
        b.bind(height=resize)
        bar.add_widget(b)
    resize()
    return bar


def marked(text, terms):
    from main import label

    terms = sorted(set(filter(None, terms)), key=len, reverse=True)
    if not terms:
        return label(text, 23), []
    chunks = re.split("(" + "|".join(map(re.escape, terms)) + ")", text)
    return label(
        "".join(
            f"[ref={terms.index(c)}][color=BC1836]{escape_markup(c)}[/color][/ref]"
            if i % 2
            else escape_markup(c)
            for i, c in enumerate(chunks)
        ),
        23,
        markup=True,
    ), terms


def plain_form(text):
    return re.sub(r"\s*\([a-zA-Zāáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜ ]+(?: - [^)]*)?\)", "", text)


def anchors(pattern):
    return re.findall("[一-鿿]+", re.sub(r"\([^)]*\)", "", pattern["form"]))


class SceneStudy:
    def tabs(self, active):
        from main import button

        buttons = []
        for i, title in enumerate(["Hội thoại", "Từ vựng", "Ngữ pháp"]):
            b = button(title, lambda _, k=i: self.switch_tab(k), active == i)
            b.font_size = sp(13)
            buttons.append(b)
        self.body.add_widget(row(*buttons))

    def switch_tab(self, k):
        if k == self.tab:
            return
        if self.tab == 0:
            if self.event:
                self.pause()
            self.saved_body = self.body
            self.saved_title = self.title
            self.saved_back = self.app.page_back
            self.saved_scroll = self.body.parent.scroll_y
        if k:
            self.reference(k)
        else:
            self.restore()

    def restore(self):
        from kivy.clock import Clock

        self.tab = 0
        self.page(self.saved_title, self.saved_back)
        old = self.saved_body
        for widget in old.children[::-1]:
            old.remove_widget(widget)
            self.body.add_widget(widget)
        scroll = self.body.parent
        Clock.schedule_once(lambda dt: setattr(scroll, "scroll_y", self.saved_scroll))

    def reference(self, k, expanded=None):
        from main import label, button, card
        from display_controls import Reading

        self.tab = k
        self.page("Kiến thức trong bài", self.restore)
        self.tabs(k)
        self.body.add_widget(label(self.lesson["title"], 15))
        words = k == 1
        items = self.lesson["words" if words else "patterns"]
        self.body.add_widget(
            label(f"{len(items)} từ trọng tâm" if words else f"{len(items)} mẫu câu", 19)
        )
        if self.stage == "done":
            if words:
                self.action("Tiếp theo · Ngữ pháp", lambda: self.reference(2))
            self.action(
                "Bắt đầu đọc lại" if not words else "Bỏ qua · Đọc lại",
                lambda: self.practice(None),
                not words,
            )
        for i, item in enumerate(items):
            box = card(padding=10)
            if words:
                box.add_widget(
                    row(
                        WordText(item["han"], lambda _, w=item: self.lookup(w)),
                        self.save_button(item),
                        audio(self, item["han"]),
                    )
                )
                box.add_widget(Reading(item["py"], 15, item["vi"]))
            else:
                form = item["form"]

                def refresh_form(widget, app, active):
                    widget.text = (
                        widget.text.split(". ", 1)[0]
                        + ". "
                        + (widget.full if active else plain_form(widget.full))
                    )

                def toggle(b, p=item, container=box, number=i):
                    if len(container.children) > 1:
                        for child in container.children[:]:
                            if child is not b:
                                container.remove_widget(child)
                        b.text = f"+  {number + 1}. {p['form']}"
                    else:
                        b.text = f"−  {number + 1}. {p['form']}"
                        self.pattern_body(container, p)
                    b.refresh_form(self.app, self.app.show_pinyin)

                b = button(f"+  {i + 1}. {form}", toggle)
                from types import MethodType

                b.full = form
                b.refresh_form = MethodType(refresh_form, b)
                self.app.bind(show_pinyin=b.refresh_form)
                b.refresh_form(self.app, self.app.show_pinyin)
                box.add_widget(b)
                if expanded == i:
                    toggle(b)
            self.body.add_widget(box)
        if self.stage == "done":
            self.action(
                "Tiếp theo · Ngữ pháp" if words else "Tiếp theo · Đọc lại",
                (lambda: self.reference(2)) if words else (lambda: self.practice(None)),
            )

        self.action("Luyện tập từ vựng" if words else "Luyện tập mẫu câu", lambda: self.review(k, items))

    def pattern_body(self, box, p):
        from display_controls import Reading
        from main import label, button

        box.add_widget(label(p["vi"], 16))
        han, py, vi = p["example"].splitlines()
        box.add_widget(label("Ví dụ minh họa", 14))
        box.add_widget(row(marked(han, anchors(p))[0], audio(self, han)))
        box.add_widget(Reading(py))
        box.add_widget(label(vi, 16))
        box.add_widget(button("Luyện mẫu câu này", lambda *_: self.review(2, [p])))

    def save_button(self, w):
        app = self.app

        def match(e):
            # Only entries created by the dialogue star have no spreadsheet row.
            return not e.row and not e.hanviet and (e.hanzi, e.meaning) == (w["han"], w["vi"])

        def exists():
            return any(match(e) for e in app.entries)

        def save(b):
            adding = not exists()
            entries = (
                [Entry(w["han"], w["py"], w["vi"])] + app.entries
                if adding
                else [e for e in app.entries if not match(e)]
            )
            try:
                save_deck(app.deck_path, entries, app.deck_title)
            except OSError as exc:
                app.message("Không cập nhật được bộ từ", str(exc))
                return
            app.entries = entries
            app.restart()
            for icon in icons:
                icon.saved = adding
                icon.draw()

        if not hasattr(self, "stars"):
            self.stars = {}
        icons = self.stars.setdefault((w["han"], w["vi"]), WeakSet())
        b = InlineIcon("star", save, exists())
        icons.add(b)
        return b

    def lookup(self, w):
        from display_controls import Reading
        from main import label, vertical, button

        if self.event:
            self.pause()
        content = vertical()
        content.add_widget(
            row(label(w["han"], 24, bold=True), self.save_button(w), audio(self, w["han"]))
        )
        content.add_widget(Reading(w["py"], 17, w["vi"]))
        turn = next((t for t in self.lesson["turns"] if w["han"] in t["text"]), None)
        if turn:
            content.add_widget(label("Trong hội thoại", 14))
            content.add_widget(row(marked(turn["text"], [w["han"]])[0], audio(self, turn["text"])))
            content.add_widget(Reading(turn["pinyin"]))
            content.add_widget(label(turn["vi"], 16))
        content.add_widget(button("Đóng", lambda *_: self.app.dismiss(), True))
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(content)
        self.app.show_popup("Từ vựng trọng tâm", scroll)

    def review(self, k, items, i=0, score=0):
        from main import label, button

        self.page("Chọn nghĩa đúng", lambda: self.reference(k))
        if i == len(items):
            self.body.add_widget(label(f"Đúng {score}/{len(items)} câu", 23))
            self.action("Trở lại bài học", lambda: self.reference(k))
            self.action("Làm lại", lambda: self.review(k, items), False)
            return
        p = items[i]
        self.body.add_widget(label(f"Câu {i + 1}/{len(items)}", 15))
        han = p["han"] if k == 1 else p["example"].splitlines()[0]
        if k == 2:
            from display_controls import Reading

            heading = Reading(p["form"], 22)
            heading.plain = plain_form(p["form"])
            heading.update_text(self.app, self.app.show_pinyin)
            self.body.add_widget(heading)
        self.body.add_widget(row(label(han, 22 if k == 1 else 19), audio(self, han)))
        pool = self.lesson["words" if k == 1 else "patterns"]
        options = list(dict.fromkeys(x["vi"] for x in pool if x["vi"] != p["vi"]))
        random.shuffle(options)
        options = options[:3] + [p["vi"]]
        random.shuffle(options)
        buttons = []
        selected = None
        locked = False

        def choose(b):
            nonlocal selected
            if not locked:
                selected = b.text
                feedback.select(buttons, selected)
                check.disabled = False

        def submit(b):
            nonlocal locked
            if locked or selected is None:
                return
            locked = True
            correct = selected == p["vi"]
            feedback.result(buttons, selected, correct)
            self.body.remove_widget(b)
            self.body.add_widget(label("Chính xác!" if correct else "Đáp án đúng · " + p["vi"], 17))
            self.action("Tiếp tục", lambda: self.review(k, items, i + 1, score + int(correct)))

        for v in options:
            b = button(v, choose)
            buttons.append((b, v))
            self.body.add_widget(b)
        check = button("Kiểm tra đáp án", submit, True)
        check.disabled = True
        self.body.add_widget(check)
