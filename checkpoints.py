"""Sequential exams. Practice scores never unlock lessons."""

import random
from pathlib import Path
from vocab_navigation import group_lessons, level_key, COMPANY_LEVEL
from listening_repository import load_dialogues, available_levels
from listening_sentence_repository import (
    load_sentence_pack,
    prepare_sentence_question,
    available_sentence_levels,
)

ASSETS = Path(__file__).parent / "assets"
PASS = 80


def choices(prompt, answer, pool, key):
    others = list(dict.fromkeys(v for v in pool if v and v != answer))
    if not answer or not others:
        return None
    opts = [answer] + random.sample(others, min(3, len(others)))
    random.shuffle(opts)
    return dict(id=key, type="multiple_choice", question=prompt, answer=answer, options=opts)


def gaps(text, key):
    letters = list(dict.fromkeys(c for c in text if "一" <= c <= "鿿"))
    for i, c in enumerate(text):
        if c in letters:
            yield choices(
                "Điền chữ theo câu đã học\n" + text[:i] + "＿" + text[i + 1 :],
                c,
                letters + list("我你他是有在不的了"),
                key + str(i),
            )


def bank(kind, item, group):
    key = "TEST-" + item["id"] + "-"
    if kind in ("vocab", "company", "other"):
        words = item["words"]
        for w in words:
            yield from (q for q in w["exercises"] if q["type"] != "speak_repeat")
        for i, w in enumerate(words):
            yield choices(
                "Chọn nghĩa của " + w["hanzi"],
                w["meaning"],
                [v["meaning"] for v in words],
                key + "v" + str(i),
            )
        return
    if kind == "grammar":
        yield from item["exercises"]
        for field, question in [
            ("meaning", "Chọn nghĩa"),
            ("formula", "Chọn công thức"),
            ("description", "Chọn cách dùng"),
        ]:
            if item.get(field):
                yield choices(
                    question + " của " + item["hantu"],
                    item[field],
                    [v.get(field) for v in group],
                    key + field,
                )
                yield choices(
                    "Chọn cấu trúc phù hợp\n" + item[field],
                    item["hantu"],
                    [v["hantu"] for v in group],
                    key + "rev" + field,
                )
        for i, ex in enumerate(item.get("examples", [])):
            yield from gaps(ex["hantu"], key + f"g{i}-")
        if len(item["exercises"]) < 15 and item.get("examples"):
            fields = {
                "meaning": "nghĩa",
                "description": "cách dùng",
                "formula": "công thức",
                "example": "câu ví dụ",
            }

            def value(row, field):
                if field == "example":
                    return (row.get("examples") or [{}])[0].get("hantu")
                return row.get(field)

            for src in fields:
                for dest in fields:
                    if src != dest and value(item, src):
                        yield choices(
                            "Chọn "
                            + fields[dest]
                            + " phù hợp với "
                            + fields[src]
                            + " sau\n"
                            + value(item, src),
                            value(item, dest),
                            [value(v, dest) for v in group],
                            key + src + dest,
                        )
        return
    if kind == "scene":
        lines = [t["text"] for t in item["turns"]]
        vi = [t["vi"].split(":", 1)[-1].strip() for t in item["turns"]]
        for i, line in enumerate(lines):
            yield choices("Chọn nghĩa lời thoại\n" + line, vi[i], vi, key + "v" + str(i))
            yield choices("Chọn lời thoại\n" + vi[i], line, lines, key + "h" + str(i))
            if i:
                yield choices("Câu tiếp theo là gì?\n" + lines[i - 1], line, lines, key + "n" + str(i))
                yield choices("Câu ngay trước là gì?\n" + line, lines[i - 1], lines, key + "p" + str(i))
        for i, line in enumerate(lines):
            yield from gaps(line, key + f"g{i}-")
        return
    if kind == "comprehension":
        lines = item["lines"]
        vi = item.get("translations") or []

        def audio(q, text, whole=False):
            if q:
                q.update(
                    type="comprehension", level=item["level"], title=item["title"], audio_text=text
                )
                if whole:
                    q["dialogue_lines"] = lines
                random.shuffle(q["options"])
            return q

        for q in item["questions"]:
            yield audio(
                dict(q, id="LIST-comprehension-" + q["id"], options=q["options"][:]),
                " ".join(lines),
                True,
            )
        for i, line in enumerate(lines):

            def listen(prompt, answer, pool, tag):
                return audio(choices(prompt, answer, pool, key + tag + str(i)), line)

            yield listen("Chọn câu vừa nghe", line, lines, "h")
            if i < len(vi):
                yield listen("Chọn nghĩa câu vừa nghe", vi[i], vi, "v")
            if i:
                yield listen("Lời thoại ngay trước câu vừa nghe?", lines[i - 1], lines, "p")
            if i + 1 < len(lines):
                yield listen("Lời thoại tiếp theo là gì?", lines[i + 1], lines, "n")
        for i, line in enumerate(lines):
            yield (
                audio(
                    choices(
                        "Câu vừa nghe nằm ở lượt thứ mấy?",
                        str(i + 1),
                        [str(n + 1) for n in range(len(lines))],
                        key + "pos" + str(i),
                    ),
                    line,
                )
                if lines.count(line) == 1 and len(lines) <= 6
                else None
            )
        for i, line in enumerate(lines):
            for q in gaps(line, key + f"g{i}-"):
                q["question"] = q["question"].replace("theo câu đã học", "theo câu vừa nghe")
                yield audio(q, line)
        return
    for record in item["records"]:
        yield prepare_sentence_question(record, kind, random)


def exam(kind, items, index=None):
    final = index is None
    count = 50 if final else 20
    selected = random.sample(items, min(count, len(items))) if final else [items[index]]
    pools = []
    for lesson in selected:
        pool = [q for q in bank(kind, lesson, items) if q]
        # Keep core exercises and dialogue comprehension ahead of generated gaps.
        core = [q for q in pool if "＿" not in q["question"]]
        extra = [q for q in pool if "＿" in q["question"]]
        random.shuffle(core)
        random.shuffle(extra)
        pools.append(core + extra)
    result, seen = [], set()
    while any(pools) and len(result) < count:
        for pool in pools:
            if not pool:
                continue
            q = pool.pop(0)
            signature = (q["question"], q.get("audio_text"), q["answer"])
            if signature not in seen:
                seen.add(signature)
                result.append(q)
            if len(result) == count:
                break
    if len(result) < count and result:
        original = result[:]
        while len(result) < count:
            result.extend(random.sample(original, min(len(original), count - len(result))))
    random.shuffle(result)
    return result


def groups_for(app, kind):
    if kind == "grammar":
        return {v["name"]: v["lessons"] for v in app.grammar["levels"] if v["lessons"]}
    if kind == "scene":
        return app.scenes
    if kind == "company":
        groups = {}
        for v in app.vocab_lessons:
            if level_key(v) == COMPANY_LEVEL:
                groups.setdefault(v["group_id"], []).append(v)
        return groups
    if kind in ("vocab", "other"):
        return {
            k: v
            for k, v in group_lessons(app.vocab_lessons).items()
            if (k.startswith("HSK") if kind == "vocab" else k == "other")
        }
    names = available_levels(ASSETS) if kind == "comprehension" else available_sentence_levels(ASSETS)
    return dict.fromkeys(names)


def vocab_track(app, lesson):
    level = level_key(lesson)
    kind = "company" if level == COMPANY_LEVEL else "other" if level == "other" else "vocab"
    return Track(app, kind, lesson["group_id"] if kind == "company" else level)


class Track:
    def __init__(self, app, kind, level):
        self.app, self.kind, self.level = app, kind, level
        groups = groups_for(app, kind)
        self.names = list(groups)
        self.items = groups[level]
        self.scores = app.study.setdefault("checkpoint_best", {})
        self.prefix = f"{kind}|{level}|"
        self.listening = self.items is None

    def load(self):
        if self.items is None:
            if self.kind == "comprehension":
                self.items = load_dialogues(ASSETS, self.level)
            else:
                rows = load_sentence_pack(ASSETS, self.level)
                # Evenly distribute the remainder so every lesson has >=20 prompts.
                n = max(1, len(rows) // 20)
                self.items = [
                    dict(
                        id=str(i + 1),
                        title=f"Bài {i + 1:02}",
                        records=rows[i * len(rows) // n : (i + 1) * len(rows) // n],
                    )
                    for i in range(n)
                ]
        return self.items

    def key(self, i):
        return self.prefix + ("final" if i is None else self.load()[i]["id"])

    def cleared(self):
        # A higher placement score grants review access without inventing scores.
        return any(self.scores.get(f"{self.kind}|{name}|final", 0) >= PASS
                   for name in self.names[self.names.index(self.level):])

    def practice_key(self,i):
        item=self.load()[i]
        if self.kind=="grammar":
            return "best",item["id"]
        if self.kind=="scene":
            return "scene_best",item["id"]
        if self.kind=="comprehension":
            return "listening_rows","dialogue|"+item["id"]
        return "listening_rows",self.key(i)

    def practice_score(self,i):
        group,key=self.practice_key(i)
        return self.app.study.get(group,{}).get(key,0)

    def allowed(self, i=0):
        if i is None or self.cleared():
            return True
        pos = self.names.index(self.level)
        if pos and self.scores.get(f"{self.kind}|{self.names[pos - 1]}|final", 0) < PASS:
            return False
        if self.kind not in ("vocab","company","other"):
            return all(self.practice_score(j)>80 for j in range(i))
        return all(self.scores.get(self.key(j), 0) >= PASS for j in range(i))

    def index(self, item):
        return next(i for i, v in enumerate(self.load()) if v["id"] == item["id"])

    def guard(self, i=0):
        if self.allowed(i):
            return True
        if not self.allowed(0):
            msg = "Đạt 40/50 câu trong bài thi cuối cấp trước để mở cấp này."
        elif self.kind not in ("vocab","company","other"):
            msg = "Hãy đạt trên 80% luyện tập ở bài trước để tiếp tục."
        else:
            msg = "Đạt ít nhất 16/20 câu ở bài trước để tiếp tục."
        self.app.message("Chưa mở khóa", msg)
        return False

    def status(self, i):
        if not self.allowed(i):
            return "Đang khóa"
        score = self.scores.get(self.key(i))
        return (
            "Chưa thi"
            if score is None
            else ("Đạt " if score >= PASS else "Thi lại · ") + str(score) + "%"
        )

    def add(self, body, i=None):
        from main import button, label as note

        if i is None:
            body.add_widget(note("Có thể thi ngay. Đạt 40/50 để mở toàn bộ bài trong cấp này và các cấp trước." if self.level == self.names[-1] else "Có thể thi ngay. Đạt 40/50 để mở toàn bộ cấp này và vào học cấp tiếp theo.", 13))
        label = "Thi cuối cấp · 50 câu" if i is None else "Kiểm tra · 20 câu"
        b = button(label + " · " + self.status(i), lambda *_: self.start(i), self.allowed(i))
        body.add_widget(b)

    def menu(self, i=0):
        a, k, l = self.app, self.kind, self.level
        if k == "grammar":
            return a.show_level(next(v for v in a.grammar["levels"] if v["name"] == l))
        if k == "scene":
            return a.scene_list(l)
        if k == "company":
            return a.company_topics(l)
        if k == "comprehension":
            return a.dialogue_menu(level=l, page_index=(i or 0) // 20)
        if not self.listening:
            return a.app_vocab_topics(l)
        from course_cards import course_list
        course_list(self,lambda *_:a.listening_levels(k))

    def open(self, i):
        if not self.guard(i):
            return
        a, k, l = self.app, self.kind, self.level
        if i is None:
            return self.start(None)
        item = self.load()[i]
        if k == "grammar":
            return a.show_lesson(item, next(v for v in a.grammar["levels"] if v["name"] == l))
        if k == "scene":
            from conversations import Conversation

            return Conversation(a, l, item).listen()
        if k == "comprehension":
            return a.open_dialogue(item, item["questions"])
        if not self.listening:
            return a.app_vocab_lesson(item["id"])
        from main import button

        body = a.page(item["title"], self.menu, f"{len(item['records'])} câu luyện nghe", catalog=True)
        body.add_widget(
            button("Luyện nghe", lambda *_: self.run(i, list(bank(k, item, self.items)), True))
        )


    def start(self, i):
        if i is not None and self.kind not in ("vocab","company","other"):
            return
        if self.guard(i):
            self.run(i, exam(self.kind, self.load(), i))

    def run(self, i, questions, practice=False):
        a = self.app
        if not questions:
            return a.message("Chưa có đề", "Bài học chưa có câu hỏi.")
        back = lambda *_: self.menu(i)
        if self.listening:
            a.checkpoint_audio = (self, i, practice)
            a.listening_kind, a.listening_level = self.kind, self.level
            a.listening_data = questions
            a.listening_index = a.listening_score = 0
            a.listening_dialogue_id = None
            a.show_listening_card()
        else:
            a.start_quiz(questions, {"checkpoint": (self, i)}, back)

    def finish(self, i, right, total):
        from main import button, label

        if total != (50 if i is None else 20) or not self.guard(i):
            return
        score = 100 * right // total
        a = self.app
        key = self.key(i)
        self.scores[key] = max(score, self.scores.get(key, 0))
        a.persist_study()
        body = a.page("Đạt" if score >= PASS else "Chưa đạt", lambda *_: self.menu(i))
        body.add_widget(label(f"{right}/{total} câu đúng · {score}%", 24))
        body.add_widget(
            label(f"Cần đúng {total * PASS // 100} câu · Điểm cao nhất {self.scores[key]}%", 15)
        )
        if self.scores[key] >= PASS:
            pos = self.names.index(self.level)
            if i is not None:
                last = i + 1 == len(self.items)
                body.add_widget(
                    button(
                        "Thi cuối cấp · 50 câu" if last else "Bài tiếp theo",
                        lambda *_: self.open(None if last else i + 1),
                        True,
                    )
                )
            elif pos + 1 < len(self.names):
                body.add_widget(
                    button(
                        "Cấp tiếp theo",
                        lambda *_: Track(a, self.kind, self.names[pos + 1]).menu(),
                        True,
                    )
                )
            else:
                body.add_widget(label("Đã hoàn thành lộ trình này."))
        body.add_widget(button("Thi lại", lambda *_: self.start(i)))
        body.add_widget(button("Danh sách bài", lambda *_: self.menu(i)))
