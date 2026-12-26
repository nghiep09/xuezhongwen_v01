"""Scripted practice independent of the listening comprehension question bank."""

import json
import re
import time
from checkpoints import Track
from pathlib import Path
from functools import cached_property

from kivy.clock import Clock
from dialogue_voice import speech_preferences
from practice_engine import speech_match, chinese_only, SPEECH_PASS_SCORE


def script(lesson):
    roles = list(dict.fromkeys(turn["speaker"] for turn in lesson["turns"]))
    lines = []
    for turn in lesson["turns"]:
        for sentence in re.split(r"(?<=[。！？!?])(?=[^”’」』])", turn["text"]):
            if not sentence.strip():
                continue
            parts = [""]
            for clause in re.split(r"(?<=[，；、])", sentence):
                if len(parts[-1]) + len(clause) > 32 and parts[-1] and chinese_only(clause):
                    parts.append("")
                parts[-1] += clause
            for part in parts:
                if not chinese_only(part) and lines and lines[-1]["turn"] is turn:
                    lines[-1]["text"] += part
                else:
                    lines.append(dict(text=part, role=roles.index(turn["speaker"]), turn=turn))
    # Cache the bounds of each turn for sentence-level subtitles.
    start = 0
    for i, line in enumerate(lines):
        if i and line["turn"] is not lines[i - 1]["turn"]:
            start = i
        line["offset"] = i - start
        if i + 1 == len(lines) or lines[i + 1]["turn"] is not line["turn"]:
            for member in lines[start : i + 1]:
                member["count"] = i - start + 1
    return roles, lines


class ConversationUI:
    conversation = None

    def leave_conversation(self):
        if self.conversation:
            self.conversation.stop()
            self.conversation = None

    @cached_property
    def scenes(self):
        path = Path(__file__).parent / "assets" / "conversations.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def conversation_levels(self, *_):
        from course_cards import overview, level_card
        from progress_rows import aggregate

        body = self.page(
            "Hội thoại",
            self.show_home,
            f"Lộ trình {len(self.scenes)} cấp độ",
            active="practice",
            catalog=True,
        )

        def stats(items):
            return sum(len(l["turns"]) for l in items), aggregate(
                self.study, "scene_best", [l["id"] for l in items]
            )[0]

        lessons = [l for group in self.scenes.values() for l in group]
        count, total = stats(lessons)
        overview(body, "Tổng tiến độ hội thoại", f"{len(lessons)} bài • {count:,} lượt", total, "话")
        for key, items in self.scenes.items():
            count, percent = stats(items)
            body.add_widget(
                level_card(
                    key,
                    lambda _, k=key: self.scene_list(k),
                    f"{len(items)} bài",
                    f"{count:,} lượt" if Track(self,"scene",key).allowed() else "Đang khóa",
                    percent,
                )
            )

    def scene_list(self, level):
        from course_cards import course_list
        return course_list(Track(self,"scene",level),self.conversation_levels)


from scene_study import SceneStudy, marked, anchors


class Conversation(SceneStudy):
    def __init__(self, app, level, lesson):
        self.tab = 0
        self.stage = "listen"
        self.app = app
        self.level = level
        self.lesson = lesson
        self.roles, self.lines = script(lesson)
        self.event = None
        self.index = 0
        self.role = None
        self.scores = []

    def page(self, title, back):
        self.title = title
        self.body = self.app.page(title, back, active="practice",catalog=True)
        self.app.conversation = self

    def stop(self):
        if self.event:
            self.event.cancel()
            self.event = None
        self.app.stop_recognition()
        self.app.stop_dialogue_audio()

    def pause(self):
        if self.event:
            self.stop()
            self.play_controls()
        elif getattr(self.app, "speak_recognizer", None):
            self.stop()
            self.status.text = "Đã dừng micro. Bấm đọc lại để tiếp tục."

    def action(self, text, command, primary=True):
        from main import button
        from display_controls import playback

        factory = playback if text in ("Nghe mẫu", "Nghe lại từ đầu") else button
        self.body.add_widget(factory(text, lambda *_: command(), primary))

    def caption(self, hidden=False):
        from main import label, card

        line = self.lines[self.index]
        turn = line["turn"]
        self.body.clear_widgets()
        self.tabs(0)
        self.body.add_widget(label(f"{self.lesson['title']} · {self.index + 1}/{len(self.lines)}", 14))
        box = card()
        box.add_widget(label(turn["speaker"], 18))
        if hidden:
            box.add_widget(label("Đến lượt bạn nói", 21))
        else:
            words = {w["han"]: w for w in self.lesson["words"] if w["han"] in line["text"]}
            sentence, terms = marked(line["text"], words)
            sentence.bind(on_ref_press=lambda _, key: self.lookup(words[terms[int(key)]]))
            box.add_widget(sentence)
            if self.stage in ("listen", "done"):
                from display_controls import Reading

                box.add_widget(Reading(self.line_help("pinyin")))
                box.add_widget(label(self.line_help("vi"), 16))
        self.body.add_widget(box)
        self.status = label("", 15)
        self.body.add_widget(self.status)

    def line_help(self, key):
        turn = self.lines[self.index]["turn"]
        line = self.lines[self.index]
        text = re.sub(r"^[^:：]{1,40}[:：] *", "", turn[key])
        parts = re.split(r"(?<=[.!?。！？])\s*(?=[^”’」』])", text.strip())
        if len(parts) == line["count"]:
            return parts[line["offset"]]
        return "Cả lượt · " + text

    def reveal(self):
        from main import label
        from pinyin_lookup import to_pinyin

        text = self.lines[self.index]["text"]
        if self.step == 0:
            value = self.line_help("vi")
        elif self.step == 1:
            value = " · ".join(w["han"] for w in self.lesson["words"] if w["han"] in text)
            value = value or "Không có từ trọng tâm trùng nguyên văn."
        elif self.step == 2:
            patterns = self.lesson["patterns"]
            matches = [p["form"] for p in patterns if anchors(p) and all(a in text for a in anchors(p))]
            value = " · ".join(matches) or "Mẫu trong bài · " + " · ".join(p["form"] for p in patterns)
        elif self.step == 3:
            value = self.line_help("pinyin")
            if value.startswith("Cả lượt"):
                value = to_pinyin(text)
        else:
            value = text
        self.hints.add_widget(label(value, 21 if self.step == 4 else 16))
        self.step += 1
        self.hint_button()

    def hint_button(self):
        from main import button

        if self.step:
            self.body.remove_widget(self.more)
        if self.step == 3 and not self.app.show_pinyin:
            self.step = 4
        if self.step < 5:
            name = ["Nghĩa tiếng Việt", "Từ trọng tâm", "Mẫu câu", "Pinyin", "Câu gốc"][self.step]
            self.more = button(f"Gợi ý {self.step + 1}/5 · {name}", lambda *_: self.reveal())
            self.body.add_widget(self.more)

    def hint(self):
        turn = self.lines[self.index]["turn"]
        self.app.message(
            "Nghĩa cả lượt", (turn["pinyin"] + "\n\n" if self.app.show_pinyin else "") + turn["vi"]
        )

    def listen(self):
        self.stage, self.tab = "listen", 0
        self.page("Nghe hội thoại", lambda: self.app.scene_list(self.level))
        self.index = 0
        self.play(len(self.lines), self.listen_done)

    def transport(self):
        from main import button
        from scene_study import row

        if self.stage != "listen":
            self.action("Tạm dừng", self.pause, False)
            return

        def seek(delta):
            self.index = max(0, min(len(self.lines) - 1, self.index + delta))
            self.play(len(self.lines), self.listen_done)

        self.body.add_widget(
            row(
                button("‹ Trước", lambda *_: seek(-1)),
                button("Tạm dừng", lambda *_: self.pause(), True),
                button("Sau ›", lambda *_: seek(1)),
            )
        )

    def play_controls(self):
        self.caption()
        if self.stage == "listen":
            self.action("Xem bài học", lambda: self.switch_tab(1), False)
            self.action("Bỏ qua nghe · Đọc lại", lambda: self.practice(None), False)
        self.action("Tiếp tục nghe", lambda: self.play(self.end, self.after))
        self.action("Xem phiên âm và nghĩa", self.hint, False)

    def play(self, end, after):
        self.stop()
        self.end, self.after = end, after
        self.first = self.index
        batch = [dict(text=r["text"], role=r["role"]) for r in self.lines[self.first : end]]
        self.caption()
        self.status.text = "Đang chuẩn bị giọng đọc…"
        self.transport()
        try:
            self.track = self.app.ensure_mandarin_speech().play_scene(
                batch, speech_preferences(self.app.study)
            )
        except Exception:
            self.play_controls()
            self.status.text = "Cần giọng đọc tiếng Trung trên Android. Kiểm tra TTS rồi thử lại."
            return
        self.last = -1
        self.deadline = time.monotonic() + 60
        self.event = Clock.schedule_interval(self.poll, 0.05)

    def poll(self, dt):
        pos = self.track.getPosition()
        if pos == -2:
            self.event = None
            self.index = self.end - 1
            self.after()
            return False
        if pos == -3 or time.monotonic() > self.deadline:
            self.pause()
            self.status.text = "Giọng đọc bị gián đoạn. Bấm tiếp tục để nghe lại câu này."
            return False
        if pos >= 0 and pos != self.last:
            self.last = pos
            self.deadline = time.monotonic() + 60
            self.index = self.first + pos
            self.caption()
            self.status.text = "Đang nghe"
            self.transport()

    def listen_done(self):
        self.stage = "done"
        self.caption()
        self.status.text = "Đã nghe hết hội thoại."
        self.action("Tiếp theo · Từ vựng", lambda: self.switch_tab(1))
        self.action("Bỏ qua kiến thức · Đọc lại", lambda: self.practice(None), False)
        self.action("Nghe lại từ đầu", self.listen, False)

    def practice(self, role):
        self.stage, self.tab = "practice", 0
        self.saved_body = None
        self.page(
            "Đọc lại" if role is None else "Đóng vai · " + self.roles[role],
            self.listen if role is None else self.choose_role,
        )
        self.index, self.role, self.scores = 0, role, []
        self.advance()

    def advance(self):
        if self.index == len(self.lines):
            self.summary()
            return
        if self.role is not None and self.lines[self.index]["role"] != self.role:
            end = self.index + 1
            while end < len(self.lines) and self.lines[end]["role"] != self.role:
                end += 1
            self.play(end, self.next_line)
            return
        from main import vertical

        hidden = self.role is not None
        self.caption(hidden)
        self.status.text = (
            "Nói theo kịch bản hoặc mở từng gợi ý." if hidden else "Bấm micro và đọc câu trên."
        )
        self.action("Bật micro", self.record)
        if hidden:
            self.step = 0
            self.hints = vertical()
            self.body.add_widget(self.hints)
            self.hint_button()
        else:
            self.action("Nghe mẫu", lambda: self.play(self.index + 1, self.advance), False)
            self.action("Xem phiên âm và nghĩa", self.hint, False)

    def record(self):
        self.app.stop_dialogue_audio()
        self.app.begin_speech(self.compare, self.status)

    def compare(self, heard):
        score = speech_match(self.lines[self.index]["text"], heard)
        self.caption()
        self.status.text = f"Nhận dạng được: {heard}\nĐộ khớp lời đọc: {score}%"
        self.action("Tiếp tục", lambda: self.accept(score), score >= SPEECH_PASS_SCORE)
        self.action("Đọc lại câu này", self.advance, score < SPEECH_PASS_SCORE)
        self.action("Xem phiên âm và nghĩa", self.hint, False)

    def accept(self, score):
        self.scores.append(score)
        self.next_line()

    def next_line(self):
        self.index += 1
        self.advance()

    def summary(self):
        from main import label

        self.body.clear_widgets()
        average = round(sum(self.scores) / len(self.scores))
        from progress_rows import save_result
        save_result(self.app.study, "scene_best", self.lesson["id"], average)
        self.app.persist_study()
        self.body.add_widget(label(f"Độ khớp trung bình {average}%", 23))
        self.body.add_widget(
            label(
                f"{len(self.scores)} câu · So sánh lời nhận dạng với bản gốc, chưa chấm thanh điệu.", 15
            )
        )
        self.action("Chọn nhân vật" if self.role is None else "Đổi vai", self.choose_role)
        self.action("Luyện lại", lambda: self.practice(self.role), False)
        self.action(
            "Hoàn thành bài học" if self.role is not None else "Danh sách bài",
            lambda: self.app.scene_list(self.level),
            False,
        )

    def choose_role(self):
        self.page("Chọn nhân vật", lambda: self.app.scene_list(self.level))
        for i, name in enumerate(self.roles):
            self.action(name, lambda role=i: self.practice(role))
