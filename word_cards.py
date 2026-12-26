"""Vocabulary lesson cards and live per-word progress."""
import json
from pathlib import Path
from kivy.graphics import Color, Line
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.widget import Widget
from course_cards import panel, surface, Tap, Ring, txt, fixed, rgb, INK, MUTED, progress_color
from vocab_navigation import select_word_questions
from progress_rows import word_result
from pinyin_ui import RubyText

TAGS = json.loads((Path(__file__).parent / "assets/word_tags.json").read_text(encoding="utf8"))
RED = "#D84E40"
PINK = "#FFF0EB"


class WordFace(RubyText):
    # With the global setting enabled, the reading is in the definition line.
    def change_display(self, app, active):
        super().change_display(app, False)
        self.show_py = active
        self.update_line(app,active)

    def update_line(self,app,active):
        target=self.definition
        target.text=(f"[color=D64B3A]{target.reading}[/color]  •  " if active and target.reading else "")+target.translation

    def _build_items(self, width):
        active = self.show_py
        self.show_py = False
        super()._build_items(width)
        self.show_py = active
        for cell in self.cells:
            cell.han.color = rgb(getattr(self,"ink",RED))

    def _layout(self, *_):
        super()._layout()
        rows = {}
        for item in self._items:
            if item is not None:
                rows.setdefault(item.y, []).append(item)
        for row in rows.values():
            dx = max(0,(self.width-sum(w.width for w in row))/2)
            for w in row:
                w.x += dx


def bolt(ink="#FFFFFF"):
    w=Widget(size_hint=(None,None),size=(dp(22),dp(24)),pos_hint={"center_y":.5})
    with w.canvas:
        Color(*rgb(ink))
        line=Line(width=dp(1))
    def draw(*_):
        x,y=w.center
        line.points=[x+dp(2),y+dp(8),x-dp(6),y,x,y,x-dp(2),y-dp(8),x+dp(6),y+dp(1),x,y+dp(1),x+dp(2),y+dp(8)]
    w.bind(pos=draw)
    return w


def lesson_cards(app, lesson, track):
    from main import label
    from scene_study import InlineIcon
    key = lesson["id"]
    rows = list(zip(app.word_index.by_lesson[key],lesson["words"]))
    scores = [word_result(app.study,wk)[0] for wk,_ in rows]
    count = len(rows)
    level = track.level.replace("HSK","HSK ") if track.kind=="vocab" else "Từ vựng"
    body=app.page(lesson["title"],lambda:app.vocab_lesson_back(lesson),
                  f"{level} • {count} từ vựng hiển thị",catalog=True)
    total=round(sum(scores)/max(count,1))
    known=sum(s>80 for s in scores)
    new=sum(not s for s in scores)
    summary=panel(BoxLayout(size_hint_y=None,spacing=dp(8),padding=[dp(10),dp(8)]))
    icon=bolt(RED)
    icon.size=(dp(31),dp(34))
    summary.add_widget(surface(icon,PINK,9))
    block=BoxLayout(orientation="vertical",size_hint_y=None,pos_hint={"center_y":.5})
    block.bind(minimum_height=block.setter("height"))
    block.add_widget(txt("Tiến độ bài học",13,INK,20,bold=True))
    note=label(f"{known} từ sắp thuộc • {count-known-new} đang học • {new} chưa học",11)
    note.font_name="Roboto"
    note.color=rgb(MUTED)
    block.add_widget(note)
    summary.add_widget(block)
    summary.add_widget(fixed(f"{total}%",16,progress_color(total),50,26))
    block.bind(height=lambda _,h:setattr(summary,"height",max(dp(60),h+dp(16))))
    body.add_widget(summary)
    back=lambda:app.app_vocab_lesson(key)
    for (wk,word),score in zip(rows,scores):
        tile=panel(BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(10),padding=dp(12)))
        tile.bind(minimum_height=tile.setter("height"))
        top=BoxLayout(size_hint_y=None,spacing=dp(9))
        han=word["hanzi"]
        face=WordFace(han, 30 if len(han)==1 else 21 if len(han)==2 else 16,known=word.get("pinyin"))
        face.ink=RED if score else INK
        badge=surface(AnchorLayout(size_hint=(None,None),width=dp(62),pos_hint={"center_y":.5}),PINK if score else "#F7F5F1",14)
        badge.add_widget(face)
        top.add_widget(badge)
        info=BoxLayout(orientation="vertical",size_hint_y=None,pos_hint={"center_y":.5})
        info.bind(minimum_height=info.setter("height"))
        name="  •  ".join(filter(None,[word.get("traditional") or han,word.get("hanviet")]))
        heading=label(name,16,bold=True)
        heading.color=rgb(INK)
        tag=TAGS.get(han)
        first=BoxLayout(size_hint_y=None,spacing=dp(4))
        first.add_widget(heading)
        if tag:
            pill=fixed(tag,10,MUTED,59,20,"#F5F5F5",6,False)
            first.add_widget(pill)
            def adapt(line,width,b=pill,h=heading,long_name=len(name)>10):
                narrow=width<dp(154) or long_name
                line.orientation="vertical" if narrow else "horizontal"
                line.height=max(dp(24),h.height)+(dp(24) if narrow else 0)
            first.bind(width=adapt)
            heading.bind(height=lambda _,h,fn=adapt,line=first:fn(line,line.width))

        else:
            heading.bind(height=lambda _,h,line=first:setattr(line,"height",max(dp(24),h)))
        info.add_widget(first)
        definition=label("",14,markup=True)
        definition.color=rgb(INK)
        from kivy.utils import escape_markup
        py=escape_markup(word.get("pinyin",""))
        meaning=escape_markup(word["meaning"])
        definition.reading=py
        definition.translation=meaning
        face.definition=definition
        face.update_line(app,app.show_pinyin)
        info.add_widget(definition)
        top.add_widget(info)
        top.add_widget(Ring(score,progress_color(score)))
        def fit(*_,b=badge,f=face,m=info,row=top):
            b.height=max(dp(62),f.height+dp(6))
            row.height=max(b.height,m.height)
        face.bind(height=fit)
        info.bind(height=fit)
        fit()
        tile.add_widget(top)
        actions=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(7))
        practice=panel(Tap(padding=[dp(4),0]),RED,12)
        practice.add_widget(bolt())
        practice.add_widget(txt("Luyện tập",13,"#FFFFFF",42,"center",True))
        practice.bind(on_release=lambda _,w=word:app.start_quiz(select_word_questions(w),None,back))
        actions.add_widget(practice)
        detail=panel(Tap(),"#F7F5F1",12)
        detail.add_widget(txt("Chi tiết",13,INK,42,"center",True))
        detail.bind(on_release=lambda _,k=wk:app.show_word_detail(k,back))
        actions.add_widget(detail)
        sound=surface(BoxLayout(size_hint_x=None,width=dp(44)),PINK,12)
        sound.add_widget(InlineIcon("sound",lambda _,h=han:app.speak_grammar(h)))
        actions.add_widget(sound)
        tile.add_widget(actions)
        body.add_widget(tile)
    return body
