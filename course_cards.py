"""Shared course header, overview and lesson rows."""

import re
from kivy.graphics import Color, Line, RoundedRectangle, Ellipse
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex as rgb
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from home_redesign import txt as base_text, surface
from display_controls import Gear

INK = "#192536"
MUTED = "#617080"
CORAL = "#D95142"
WHITE = "#FFFFFF"
PALETTE = [
    ("#079B77", "#E7FAF3", "Nhập môn"),
    ("#088CC2", "#EAF8FF", "Sơ cấp"),
    ("#595BDA", "#EEF0FF", "Trung cấp 1"),
    ("#8550D8", "#F5EFFF", "Trung cấp 2"),
    ("#C57A04", "#FFF7E4", "Cao cấp 1"),
    ("#DA5246", "#FFF0EE", "Cao cấp 2"),
    ("#277B86", "#E7F7F9", "Nâng cao"),
]


def txt(value, size=15, fg=INK, height=None, align="left", bold=False):
    widget = base_text(value, size, fg, height, align, bold)
    if not re.search("[一-鿿]", str(value)):
        widget.font_name = "Roboto"
    return widget


class Tap(ButtonBehavior, BoxLayout):
    def on_state(self, _, state):
        self.opacity = 0.73 if state == "down" else 1


def panel(w, bg=WHITE, r=17, border=None):
    with w.canvas.before:
        Color(0.15, 0.12, 0.09, 0.034)
        shadow = RoundedRectangle(radius=[dp(r)])
        Color(*rgb(bg))
        fill = RoundedRectangle(radius=[dp(r)])
        if border:
            Color(*rgb(border))
            stroke = Line(width=dp(0.6))

    def draw(*_):
        shadow.pos = (w.x, w.y - dp(2))
        fill.pos = w.pos
        fill.size = shadow.size = w.size
        if border:
            stroke.rounded_rectangle = (*w.pos, *w.size, dp(r))

    w.bind(pos=draw, size=draw)
    draw()
    return w


def fixed(text, size, fg, width, height, bg=None, r=7, bold=True):
    w = txt(text, size, fg, height, "center", bold)
    w.size_hint_x = None
    w.width = dp(width)
    w.pos_hint = {"center_y": 0.5}
    return surface(w, bg, r) if bg else w


def header(app, title, subtitle, back):
    bar = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(12))
    arrow = panel(Tap(size_hint=(None, None), size=(dp(43), dp(43)), pos_hint={"center_y": 0.5}), r=13)
    arrow.bind(on_release=lambda *_: back())
    with arrow.canvas:
        Color(*rgb(INK))
        path = Line(width=dp(1.1), joint="round")

    def draw(*_):
        x, y = arrow.center
        path.points = [x + dp(3), y + dp(7), x - dp(4), y, x + dp(3), y - dp(7)]

    arrow.bind(pos=draw, size=draw)
    bar.add_widget(arrow)
    stack = BoxLayout(
        orientation="vertical", size_hint_y=None, height=dp(46), pos_hint={"center_y": 0.5}
    )
    if "từ vựng hiển thị" in subtitle and len(title)<10:
        heading=BoxLayout(size_hint_y=None,height=dp(27),spacing=dp(5))
        heading.add_widget(fixed(title,20,INK,70,27))
        heading.add_widget(fixed("Đang học",10,"#08785F",63,20,"#E8FFF6",9))
        stack.add_widget(heading)
    elif re.fullmatch(r"HSK [1-6]", title) and ("16/20" in subtitle or "bài học" in subtitle):
        accent, tint, rank = PALETTE[int(title[-1])-1]
        heading = BoxLayout(size_hint_y=None, height=dp(27), spacing=dp(5))
        heading.add_widget(fixed(title, 20, INK, 60, 27))
        heading.add_widget(fixed(rank, 10, accent, 72, 20, tint, 9))
        stack.add_widget(heading)
    else:
        stack.add_widget(txt(title, 21 if len(title) < 18 else 17, INK, 27, bold=True))
    if subtitle:
        stack.add_widget(txt(subtitle, 13, MUTED, 19))
    else:
        stack.height = dp(27)
    bar.add_widget(stack)
    settings = panel(
        BoxLayout(size_hint=(None, None), size=(dp(44), dp(44)), pos_hint={"center_y": 0.5}), r=13
    )
    settings.add_widget(Gear(app))
    bar.add_widget(settings)
    return bar


def overview(body, title, detail, percent, glyph="汉"):
    bar = panel(
        BoxLayout(size_hint_y=None, height=dp(72), padding=[dp(14), 0], spacing=dp(11)),
        "#FFF5F2",
        17,
        "#F6DFDA",
    )
    bar.add_widget(fixed(glyph, 18, WHITE, 39, 39, CORAL, 12))
    stack = BoxLayout(
        orientation="vertical", size_hint_y=None, height=dp(43), pos_hint={"center_y": 0.5}
    )
    stack.add_widget(txt(title, 13, MUTED, 19))
    stack.add_widget(txt(detail, 15, INK, 24, bold=True))
    bar.add_widget(stack)
    bar.add_widget(fixed(f"{percent}%", 13, CORAL, 47, 26, WHITE))
    body.add_widget(bar)


class Ring(Widget):
    def __init__(self, value, accent):
        super().__init__(size_hint=(None, None), size=(dp(47), dp(47)), pos_hint={"center_y": 0.5})
        value = max(0, min(100, round(value)))
        with self.canvas:
            Color(*rgb("#E5E8EA"))
            track = Line(width=dp(1.9))
            Color(*rgb(accent))
            arc = Line(width=dp(1.9), cap="round")
            dot = Ellipse(size=(dp(4), dp(4)))
        text = txt(f"{value}%", 11 if value == 100 else 12, accent if accent in ("#079B77","#DC8200","#939BA5") else "#425165", 47, "center", True)
        self.add_widget(text)

        def draw(*_):
            x, y = self.center
            radius = dp(20)
            track.circle = (x, y, radius)
            dot.pos = (x - radius - dp(2), y - dp(2))
            if value:
                arc.circle = (x, y, radius, -90, -90 + 3.6 * value)
            text.pos = self.pos
            text.size = self.size

        self.bind(pos=draw, size=draw)
        draw()


def level_card(name, callback, primary, secondary, score, index=0):
    match = re.match(r"(?:HSK|Level)\s*(\d+(?:[–-]\d+)?)", name)
    number = match[1] if match else ""
    accent, tint, rank = PALETTE[min(6, int(number[0]) - 1) if number else index % 6]
    card = panel(Tap(size_hint_y=None, height=dp(84), padding=[dp(14), 0], spacing=dp(11)))

    def adapt(w, width):
        small = width < dp(320)
        w.padding = [dp(8 if small else 14), 0]
        w.spacing = dp(6 if small else 11)

    card.bind(on_release=callback, width=adapt)
    badge = surface(
        BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(dp(48), dp(48)),
            padding=[0, dp(4)],
            pos_hint={"center_y": 0.5},
        ),
        tint,
        12,
    )
    badge.add_widget(txt("HSK" if number else "NHÓM", 10, accent, 15, "center", True))
    badge.add_widget(
        txt(number or f"{index + 1:02}", 20 if len(number) < 2 else 15, accent, 24, "center", True)
    )
    card.add_widget(badge)
    stack = BoxLayout(
        orientation="vertical",
        size_hint_y=None,
        height=dp(48),
        spacing=dp(3),
        pos_hint={"center_y": 0.5},
    )
    line = BoxLayout(size_hint_y=None, height=dp(23), spacing=dp(6))
    if number:
        line.add_widget(fixed("HSK " + number, 16, INK, 55 if len(number) == 1 else 75, 23))
        tag = txt(rank, 11, accent, 21, "center", True)
        tag.size_hint_x = None
        tag.width = dp(78 if "Trung" in rank else 67)
        tag.pos_hint = {"center_y": 0.5}
        surface(tag, tint, 8)

        def fit(_, width):
            available = width - line.children[-1].width - dp(6)
            tag.width = max(0, min(dp(78 if "Trung" in rank else 67), available))
            tag.font_size = sp(10 if available < dp(73) else 11)

        line.bind(width=fit)
        line.add_widget(tag)
    else:
        from main import label

        heading = label(name, 15, bold=True)
        heading.color = rgb(INK)
        line.add_widget(heading)

        def expand(_, height):
            line.height = max(dp(23), height)
            stack.height = line.height + dp(25)
            card.height = max(dp(84), stack.height + dp(22))

        heading.bind(height=expand)
    stack.add_widget(line)
    meta = BoxLayout(spacing=dp(6))
    meta.add_widget(fixed(primary, 12, INK, max(45, 7 * len(primary) + 12), 21, "#F3F5F6", 5, False))
    if secondary:
        meta.add_widget(txt("•  " + secondary, 12, MUTED, 21))
    stack.add_widget(meta)
    card.add_widget(stack)
    card.add_widget(lock_icon() if secondary == "Đang khóa" else Ring(score, accent))
    return card


def lesson_card(title, callback, subtitle="", score=None, completed=False, title_size=16, **kwargs):
    from main import label

    box = panel(Tap(size_hint_y=None, padding=[dp(14), dp(10)], spacing=dp(9)))
    box.bind(on_release=callback)
    stack = BoxLayout(orientation="vertical", size_hint_y=None, pos_hint={"center_y": 0.5})
    stack.bind(minimum_height=stack.setter("height"))
    title_widget = label(title, min(title_size, 16), bold=True)
    if not re.search("[一-鿿]", title):
        title_widget.font_name = "Roboto"
    title_widget.color = rgb(INK)
    stack.add_widget(title_widget)
    if subtitle:
        sub = label(subtitle, 13)
        sub.color = rgb(MUTED)
        stack.add_widget(sub)
    box.add_widget(stack)
    if "Đang khóa" in (subtitle or ""):
        box.add_widget(lock_icon())
    elif score is not None:
        box.add_widget(Ring(score, "#079B77" if completed else CORAL))
    else:
        box.add_widget(fixed("›", 24, MUTED, 22, 38))

    def resize(*_):
        box.height = max(dp(74), stack.height + dp(20))

    stack.bind(height=resize)
    resize()
    return box


def vocabulary_card(name, action, symbol, count, lessons, score):
    accent, tint = ("#D95142", "#FDEAE6") if symbol == "汉" else ("#2579D9", "#E6F4FF")
    card = panel(Tap(size_hint_y=None, height=dp(88), padding=[dp(10), 0], spacing=dp(9)))
    card.bind(on_release=lambda *_: action())
    icon = txt(symbol, 21, accent, 46, "center", True)
    icon.size_hint_x = None
    icon.width = dp(46)
    icon.pos_hint = {"center_y": .5}
    card.add_widget(surface(icon, tint, 12))
    stack = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(66), pos_hint={"center_y": .5})
    title = txt(name, 16, INK, 43, bold=True)
    title.shorten = False
    title.valign = "bottom"
    stack.add_widget(title)
    stack.add_widget(txt(f"{count:,} từ   •   {lessons} bài", 13, MUTED, 23))
    card.add_widget(stack)
    card.add_widget(Ring(score, accent))
    return card


def vocabulary_tools(body, app):
    body.add_widget(txt("CÔNG CỤ HỖ TRỢ", 12, MUTED, 28, bold=True))
    row = BoxLayout(size_hint_y=None, height=dp(146), spacing=dp(12))
    for title, desc, action, accent, tint in [
        ("Flashcard", "Ôn tập thẻ ghi nhớ", app.show_flashcards, "#7852E8", "#F1EDFF"),
        ("Từ điển Offline", "Tra cứu không cần mạng", app.show_dictionary, "#079B77", "#E6FAF3"),
    ]:
        card = panel(Tap(orientation="vertical", padding=dp(12), spacing=dp(3)))
        card.bind(on_release=lambda _, fn=action: fn())
        icon = surface(Widget(size_hint=(None, None), size=(dp(40), dp(40))), tint, 10)
        with icon.canvas:
            Color(*rgb(accent))
            if title == "Flashcard":
                lines = [Line(width=dp(1)) for _ in range(3)]
                def draw(w, *_, paths=lines):
                    x, y = w.center
                    for i, path in enumerate(paths):
                        path.rounded_rectangle = (x-dp(9-i*2), y-dp(8-i*4), dp(18-i*4), dp(9), dp(2))
            else:
                lines = [Line(width=dp(1)) for _ in range(2)]
                def draw(w, *_, paths=lines):
                    x, y = w.center
                    for side, path in zip((-1, 1), paths):
                        edge = x + side*dp(9)
                        path.points = [x,y-dp(7),edge,y-dp(5),edge,y+dp(7),x,y+dp(5),x,y-dp(7)]
        icon.bind(pos=draw, size=draw)
        card.add_widget(icon)
        card.add_widget(txt(title, 15, INK, 33, bold=True))
        caption = txt(desc, 13, MUTED, 39)
        caption.shorten = False
        caption.valign = "top"
        card.add_widget(caption)
        row.add_widget(card)
    body.add_widget(row)


def listening_icon(kind, accent, tint):
    from kivy.graphics import PushMatrix, PopMatrix, Scale, Translate
    icon = surface(Widget(size_hint=(None, None), size=(dp(46), dp(46)),
                          pos_hint={"center_y": .5}), tint, 12)
    with icon.canvas:
        PushMatrix()
        offset = Translate()
        Scale(dp(1), dp(1), 1)
        Color(*rgb(accent))
        def stroke(*points):
            Line(points=points, width=1.05, joint="round")
        if kind == "choose":
            stroke(-6,-5,-6,7,7,9,7,-3)
            for x,y in [(-9,-5),(4,-3)]:
                Line(circle=(x,y,3,0,360,18),width=1.1)
        elif kind == "fill":
            stroke(0,7,-8,7,-8,-8,7,-8,7,0)
            stroke(-3,-3,-2,1,7,10,10,7,1,-2,-3,-3)
        elif kind == "reorder":
            stroke(-8,7,8,7)
            stroke(-8,1,3,1)
            stroke(-8,-5,-1,-5)
            stroke(5,-2,8,-5,5,-8)
        else:
            Line(ellipse=(-9,-7,18,15,0,360,32),width=1.1)
            stroke(-8,-3,-10,-8,-4,-6)
            for x in (-4,0,4):
                Ellipse(pos=(x-1,-.5),size=(2,2))
        PopMatrix()
    def move(*_):
        offset.xy = icon.center
    icon.bind(pos=move, size=move)
    move()
    return icon


def listening_menu(app, body, modes):
    from main import label
    styles = {
        "choose": ("Trắc nghiệm", "Nghe câu tiếng Trung và chọn đáp án đúng", "#2879DC", "#EBF3FF"),
        "fill": ("Từ vựng", "Nghe và điền từ còn thiếu vào chỗ trống", "#DD8900", "#FFFAE8"),
        "reorder": ("Ngữ pháp", "Nghe câu và sắp xếp các từ theo đúng thứ tự", "#8151DE", "#F6F2FF"),
        "comprehension": ("Hội thoại", "Nghe hội thoại và trả lời câu hỏi", "#049D79", "#E9FCF4"),
    }
    for kind, name in modes:
        tag, desc, accent, tint = styles[kind]
        tile = panel(Tap(size_hint_y=None, height=dp(84), padding=[dp(12),dp(8)], spacing=dp(10)))
        tile.bind(on_release=lambda _, k=kind: app.listening_levels(k))
        tile.add_widget(listening_icon(kind,accent,tint))
        stack = BoxLayout(orientation="vertical", size_hint_y=None, pos_hint={"center_y":.5})
        top = BoxLayout(size_hint_y=None,height=dp(24),spacing=dp(6))
        title = fixed(name,16,INK,10,24)
        title.halign = "left"
        badge = fixed(tag,10,accent,len(tag)*5.5+15,19,tint,9)
        top.add_widget(title)
        top.add_widget(badge)
        stack.add_widget(top)
        subtitle = label(desc,12)
        subtitle.font_name = "Roboto"
        subtitle.color = rgb(MUTED)
        stack.add_widget(subtitle)
        stack.bind(minimum_height=stack.setter("height"))
        stack.bind(height=lambda _, h, card=tile: setattr(card,"height",max(dp(82),h+dp(20))))
        def fit(_,width,heading=title,pill=badge,line=top):
            natural=heading._label.get_extents(heading.text)[0]+dp(3)
            line.orientation="horizontal" if natural+pill.width+dp(6)<=width else "vertical"
            line.height=dp(24 if line.orientation=="horizontal" else 49)
            heading.width=min(natural,width)
        top.bind(width=fit)
        tile.add_widget(stack)
        tile.add_widget(fixed("›",23,"#90999F",22,30,"#FAFBFB",11,False))
        body.add_widget(tile)
    body.add_widget(Widget(size_hint_y=None,height=dp(1)))
    tip = panel(BoxLayout(size_hint_y=None,padding=[dp(11),dp(7)],spacing=dp(8)),
                "#FFF1ED",12,"#F8DCD5")
    info = fixed("i",12,CORAL,18,24)
    with info.canvas.after:
        Color(*rgb(CORAL))
        circle = Line(width=dp(.8))
    info.bind(center=lambda _,xy:setattr(circle,"circle",(*xy,dp(7))))
    tip.add_widget(info)
    note = label("Mẹo: Đeo tai nghe và nghe lại tối đa 2 lần trước khi xem đáp án.",12)
    note.font_name="Roboto"
    note.color=rgb("#BA493C")
    note.bind(height=lambda _,h:setattr(tip,"height",max(dp(48),h+dp(14))))
    tip.add_widget(note)
    body.add_widget(tip)

def lock_icon():
    """Draw a padlock even on devices with no emoji font."""
    w = Widget(size_hint=(None, None), size=(dp(46), dp(46)), pos_hint={"center_y": .5})
    with w.canvas:
        Color(*rgb("#F1F3F6"))
        bg = Ellipse()
        Color(*rgb("#68768A"))
        hoop = Line(width=dp(1.35))
        base = RoundedRectangle(size=(dp(18), dp(14)), radius=[dp(3)])
        Color(1, 1, 1, 1)
        hole = Ellipse(size=(dp(4), dp(4)))
        stem = Line(width=dp(.9))

    def draw(*_):
        x, y = w.center
        bg.pos, bg.size = w.pos, w.size
        hoop.rounded_rectangle = (x-dp(5.5), y-dp(4), dp(11), dp(15), dp(5.5))
        base.pos = (x-dp(9), y-dp(10))
        hole.pos = (x-dp(2), y-dp(4))
        stem.points = [x, y-dp(2), x, y-dp(6)]
    w.bind(pos=draw, size=draw)
    draw()
    return w


def hsk_topics(app, track, back):
    from checkpoints import PASS
    from main import label
    from kivy.uix.stacklayout import StackLayout

    level = track.level.replace("HSK", "HSK ")
    total = len(track.items)
    body = app.page(level, back, f"{total} bài • Đạt 16/20 để mở bài", catalog=True)
    exam_banner(body,track,level)
    green, mint = "#08785F", "#E8FFF6"
    vocab_rows(app,track,body,total,green,mint)


def exam_banner(body,track,level):
    from checkpoints import PASS
    from main import label
    score = track.scores.get(track.key(None))
    status = ("Đang học" if track.allowed() else "Thi vượt cấp") if score is None else (
        "Đã đạt" if score >= PASS else "Thi lại")
    green, mint = "#08785F", "#E8FFF6"
    hero = panel(BoxLayout(orientation="vertical", size_hint_y=None,
                           padding=dp(15), spacing=dp(11)), "#CD4537", 17)
    hero.bind(minimum_height=hero.setter("height"))
    top = BoxLayout(size_hint_y=None, height=dp(49), spacing=dp(8))
    icon = surface(Widget(size_hint=(None,None), size=(dp(40),dp(40)),
                          pos_hint={"center_y":.5}), "#DE6659", 11)
    with icon.canvas:
        Color(1,1,1,1)
        circle = Line(width=dp(1.1))
        check = Line(width=dp(1.1))
    def draw(*_):
        x,y = icon.center
        circle.circle = (x,y,dp(10))
        check.points = [x-dp(4),y,x-dp(1),y-dp(3),x+dp(4),y+dp(3)]
    icon.bind(pos=draw, size=draw)
    top.add_widget(icon)
    info = BoxLayout(orientation="vertical")
    title = txt("Thi cuối cấp "+level, 17, WHITE, 25, bold=True)
    info.add_widget(title)
    detail = "50 câu hỏi • "+status if score is None else f"50 câu hỏi • {score}%"
    info.add_widget(txt(detail, 12, "#FFF4EC", 22))
    top.add_widget(info)
    pill = fixed(status, 11, green, 83 if status=="Thi vượt cấp" else 70, 25, mint, 13)
    top.add_widget(pill)
    def fit(_,width):
        compact = width < dp(286)
        icon.opacity = 0 if compact else 1
        icon.width = 0 if compact else dp(40)
        title.font_size = sp(14 if width < dp(265) else 16 if width < dp(320) else 17)
    top.bind(width=fit)
    hero.add_widget(top)
    inset = surface(BoxLayout(size_hint_y=None, padding=[dp(11),dp(6)]), "#B93B2F", 11)
    note = label("Đạt 40/50 điểm để mở toàn bộ cấp này và học tiếp cấp độ tiếp theo."
                 if track.level != track.names[-1] else "Đạt 40/50 điểm để mở toàn bộ bài học và hoàn thành cấp độ này.", 13)
    note.font_name = "Roboto"
    note.color = rgb(WHITE)
    note.bind(height=lambda _,h:setattr(inset,"height",h+dp(12)))
    inset.add_widget(note)
    hero.add_widget(inset)
    start = panel(Tap(size_hint_y=None, height=dp(44)), WHITE, 12)
    start.add_widget(txt("Bắt đầu thi ngay   ›" if score is None else "Thi lại   ›", 15, "#BD3B2D", 44, "center", True))
    start.bind(on_release=lambda *_:track.start(None))
    hero.add_widget(start)
    body.add_widget(hero)

def vocab_rows(app,track,body,total,green,mint):
    from checkpoints import PASS
    from kivy.uix.stacklayout import StackLayout
    opened = sum(track.allowed(i) for i in range(total))
    section = BoxLayout(size_hint_y=None, height=dp(28))
    section.add_widget(txt("DANH SÁCH BÀI HỌC",12,MUTED,28,bold=True))
    section.add_widget(fixed(f"Mở: {opened}/{total}",12,MUTED,90,28))
    body.add_widget(section)
    for i,lesson in enumerate(track.items):
        locked = not track.allowed(i)
        best = track.scores.get(track.key(i))
        passed = best is not None and best >= PASS
        active = not locked and not passed and not track.cleared()
        state = "Đang khóa" if locked else "Đã đạt" if passed else "Ôn tập" if not active else "Thi lại" if best is not None else "Đang học"
        card = panel(Tap(orientation="vertical", size_hint_y=None, padding=[dp(14),dp(12)],spacing=dp(6)),
                     "#FCFCFC" if locked else WHITE, 16, "#A5ECD5" if active else None)
        card.bind(minimum_height=card.setter("height"),on_release=lambda _,n=i:track.open(n))
        row = BoxLayout(size_hint_y=None, height=dp(47),spacing=dp(6))
        row.add_widget(fixed(lesson["title"],16,INK,67,30))
        row.add_widget(fixed(state,11,MUTED if locked else green,76,23,"#F2F3F5" if locked else mint,11))
        row.add_widget(Widget())
        percent = best if best is not None else app.study.get("app_vocab_best",{}).get(lesson["id"],0)
        row.add_widget(lock_icon() if locked else Ring(percent, progress_color(percent)))
        card.add_widget(row)
        words = StackLayout(size_hint_y=None,spacing=dp(5))
        words.bind(minimum_height=words.setter("height"))
        for w in lesson["words"][:5]:
            han = w["hanzi"]
            words.add_widget(fixed(han,13,"#9099A4" if locked else INK,
                                   max(28,len(han)*14+12),25,"#F7F7F7" if locked else "#F7F5F1",7,False))
        card.add_widget(words)
        body.add_widget(card)


def progress_color(value):
    return "#079B77" if value > 80 else "#DC8200" if value else "#939BA5"


def course_list(track, back, page=0):
    from main import label, button
    from progress_rows import result
    a, k = track.app, track.kind
    items = track.load()
    total = len(items)
    size = 20 if k == "comprehension" else max(total, 1)
    page = max(0, min(page, (total-1)//size))
    level = re.sub(r"^Level ", "HSK ", track.level.split(" · ")[0])
    subtitle = f"{total} bài học" + (f" • Trang {page+1}/{(total+size-1)//size}" if size < total else "")
    body = a.page(level, back, subtitle, active="lessons" if k=="grammar" else "practice",catalog=True)
    exam_banner(body,track,level)
    opened = next((n+1 for n in range(total) if track.practice_score(n)<=80), total)
    if track.cleared():
        opened=total
    elif not track.allowed():
        opened=0
    body.add_widget(label("Luyện tập trên 80% để mở bài tiếp theo.",13))
    section = BoxLayout(size_hint_y=None,height=dp(28))
    section.add_widget(txt("DANH SÁCH BÀI HỌC",12,MUTED,28,bold=True))
    section.add_widget(fixed(f"Mở: {opened}/{total}",12,MUTED,90,28))
    body.add_widget(section)
    for i in range(page*size,min(total,(page+1)*size)):
        locked=i>=opened
        item=items[i]
        if k=="grammar":
            group,key="best",item["id"]
            preview=item["hantu"]+"  •  "+item.get("meaning","")
        elif k=="scene":
            group,key="scene_best",item["id"]
            preview=re.sub(r"^HSK\s*\d+\s*[-–]\s*","",item["title"])+f"  •  {len(item['turns'])} lượt thoại"
        elif k=="comprehension":
            group,key="listening_rows","dialogue|"+item["id"]
            preview=item["title"].split(" · ",1)[-1]+f"  •  {len(item['questions'])} câu hỏi"
        else:
            group,key="listening_rows",track.key(i)
            preview=f"{len(item['records'])} câu nghe  •  "+item["records"][0]["han"]
        score,done=result(a.study,group,key)
        state="Đang khóa" if locked else "Đã đạt" if score>80 else "Ôn tập" if track.cleared() else "Đang học"
        tile=panel(Tap(orientation="vertical",size_hint_y=None,padding=[dp(14),dp(10)]),
                   "#FCFCFC" if locked else WHITE,16,None if locked else "#C1F1E1")
        tile.bind(minimum_height=tile.setter("height"),on_release=lambda _,n=i:track.open(n))
        line=BoxLayout(size_hint_y=None,height=dp(47),spacing=dp(6))
        line.add_widget(fixed(f"Bài {i+1:02}",16,INK,68,30))
        line.add_widget(fixed(state,11,MUTED if locked else "#08785F",76,23,"#F2F3F5" if locked else "#E8FFF6",11))
        line.add_widget(Widget())
        line.add_widget(lock_icon() if locked else Ring(score,progress_color(score)))
        tile.add_widget(line)
        text=label(preview,14)
        text.color=rgb("#949DA7" if locked else MUTED)
        tile.add_widget(text)
        body.add_widget(tile)
    if page:
        body.add_widget(button("Trang trước",lambda *_:course_list(track,back,page-1)))
    if (page+1)*size<total:
        body.add_widget(button("Trang sau",lambda *_:course_list(track,back,page+1),True))
