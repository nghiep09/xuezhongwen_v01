"""Pure-Python V0.44–0.48 helpers; no network or Kivy dependency."""

from datetime import timedelta, date
from collections import Counter
import random
from grammar import correct
from vocab_study import progress, now_utc

SKILLS = {
    "vocab": "Từ vựng",
    "grammar": "Ngữ pháp",
    "personal": "Từ cá nhân",
    "company": "Từ vựng công ty điện tử",
    "listening": "Luyện nghe",
    "speaking": "Nhận diện phát âm",
    "tones": "Nhận biết thanh điệu",
    "exam": "Thi luyện HSK",
}


def day_key(now=None):
    return (now or now_utc()).astimezone().date().isoformat()


def add_seconds(state, seconds, now=None):
    seconds = min(30, max(0, int(seconds)))
    if seconds:
        days = state.setdefault("study_seconds", {})
        key = day_key(now)
        days[key] = days.get(key, 0) + seconds


def record_skill(state, skill, ok, now=None):
    if skill not in SKILLS:
        raise ValueError("Kỹ năng không hợp lệ")
    row = (
        state.setdefault("skill_days", {})
        .setdefault(day_key(now), {})
        .setdefault(skill, {"correct": 0, "total": 0})
    )
    row["total"] += 1
    row["correct"] += int(bool(ok))


def summary(state, index, days=7, now=None):
    today = (now or now_utc()).astimezone().date()
    dates = [(today - timedelta(days=i)).isoformat() for i in reversed(range(days))]
    calendar = [
        {
            "date": d,
            "seconds": state.get("study_seconds", {}).get(d, 0),
            "words": sum(k in index.words for k in state.get("daily_words", {}).get(d, {})),
        }
        for d in dates
    ]
    skills = {k: {"total": 0, "correct": 0} for k in SKILLS}
    for d in dates:
        for k, v in state.get("skill_days", {}).get(d, {}).items():
            if k in skills:
                for f in ("total", "correct"):
                    skills[k][f] += v[f]
    levels = []
    for level, keys in index.by_level.items():
        counts = Counter(
            progress(state, k).get("rating", 0) for k in keys if k in state.get("word_progress", {})
        )
        levels.append(
            {
                "level": level,
                "total": len(keys),
                "new": len(keys) - sum(counts.values()),
                "learning": counts[0] + counts[1],
                "remembered": counts[2] + counts[3],
                "mastered": counts[3],
            }
        )
    return calendar, skills, levels


def validate_extra(state):
    for name in ("study_seconds", "skill_days", "writing_counts"):
        if not isinstance(state.get(name, {}), dict):
            raise ValueError("Sai dữ liệu " + name)
    for d, n in state.get("study_seconds", {}).items():
        date.fromisoformat(d)
        if type(n) is not int or n < 0:
            raise ValueError("Sai thời gian học")
    for d, rows in state.get("skill_days", {}).items():
        date.fromisoformat(d)
        if not isinstance(rows, dict):
            raise ValueError("Sai thống kê kỹ năng")
        for k, v in rows.items():
            if (
                k not in SKILLS
                or not isinstance(v, dict)
                or any(type(v.get(f)) is not int for f in ("correct", "total"))
                or not 0 <= v["correct"] <= v["total"]
            ):
                raise ValueError("Sai điểm kỹ năng")
    for ch, n in state.get("writing_counts", {}).items():
        if not is_hanzi(ch) or type(n) is not int or n < 0:
            raise ValueError("Sai dữ liệu luyện viết")
    exams = state.get("exam_history", [])
    if not isinstance(exams, list) or len(exams) > 100:
        raise ValueError("Sai lịch sử thi")
    for e in exams:
        if (
            not isinstance(e, dict)
            or not isinstance(e.get("level"), str)
            or not isinstance(e.get("date"), str)
            or type(e.get("total")) is not int
            or type(e.get("correct")) is not int
            or not 0 <= e["correct"] <= e["total"]
        ):
            raise ValueError("Sai kết quả thi")
        date.fromisoformat(e["date"])
    return state


def is_hanzi(ch):
    return isinstance(ch, str) and len(ch) == 1 and "\u3400" <= ch <= "\u9fff"


def characters(index, level, traditional=False):
    return list(
        dict.fromkeys(
            ch
            for k in index.by_level.get(level, [])
            for ch in (
                index.words[k][1].get("traditional") or index.words[k][1]["hanzi"]
                if traditional
                else index.words[k][1].get("simplified") or index.words[k][1]["hanzi"]
            )
            if is_hanzi(ch)
        )
    )


# Pairs of monosyllabic examples; tones refer to dictionary pronunciation in isolation.
TONES = [
    ("妈", "mā", "Mẹ", 1),
    ("麻", "má", "Cây gai", 2),
    ("马", "mǎ", "Ngựa", 3),
    ("骂", "mà", "Mắng", 4),
    ("八", "bā", "Tám", 1),
    ("拔", "bá", "Nhổ", 2),
    ("把", "bǎ", "Cầm, nắm", 3),
    ("爸", "bà", "Bố", 4),
    ("衣", "yī", "Áo", 1),
    ("姨", "yí", "Dì", 2),
    ("椅", "yǐ", "Ghế", 3),
    ("意", "yì", "Ý", 4),
    ("书", "shū", "Sách", 1),
    ("熟", "shú", "Chín, quen", 2),
    ("鼠", "shǔ", "Chuột", 3),
    ("树", "shù", "Cây", 4),
]
TONE_LABELS = {
    1: "Thanh 1 – ngang cao",
    2: "Thanh 2 – đi lên",
    3: "Thanh 3 – xuống rồi lên (đọc riêng)",
    4: "Thanh 4 – đi xuống",
}
TONE_CURVES = {
    1: [(0, 0.8), (1, 0.8)],
    2: [(0, 0.35), (1, 0.85)],
    3: [(0, 0.5), (0.45, 0.12), (1, 0.65)],
    4: [(0, 0.88), (1, 0.12)],
}

# Teaching centre-lines, normalized coordinates (top-left origin), not font outline data.
STROKES = {
    "一": ("一", [[(0.15, 0.5), (0.85, 0.5)]]),
    "二": ("二", [[(0.29, 0.32), (0.71, 0.32)], [(0.15, 0.72), (0.85, 0.72)]]),
    "三": (
        "一",
        [[(0.24, 0.23), (0.76, 0.23)], [(0.32, 0.49), (0.68, 0.49)], [(0.12, 0.78), (0.88, 0.78)]],
    ),
    "十": ("十", [[(0.15, 0.43), (0.85, 0.43)], [(0.5, 0.12), (0.5, 0.88)]]),
    "人": (
        "人",
        [[(0.52, 0.13), (0.46, 0.48), (0.13, 0.87)], [(0.48, 0.42), (0.66, 0.68), (0.87, 0.86)]],
    ),
    "大": (
        "大",
        [
            [(0.15, 0.37), (0.85, 0.37)],
            [(0.52, 0.12), (0.47, 0.52), (0.14, 0.87)],
            [(0.49, 0.52), (0.65, 0.72), (0.87, 0.87)],
        ],
    ),
    "小": (
        "小",
        [
            [(0.5, 0.15), (0.5, 0.84), (0.40, 0.89)],
            [(0.31, 0.42), (0.23, 0.62), (0.12, 0.72)],
            [(0.70, 0.42), (0.87, 0.70)],
        ],
    ),
    "中": (
        "丨",
        [
            [(0.2, 0.29), (0.2, 0.68)],
            [(0.2, 0.29), (0.8, 0.29), (0.8, 0.68)],
            [(0.2, 0.68), (0.8, 0.68)],
            [(0.5, 0.1), (0.5, 0.9)],
        ],
    ),
    "口": (
        "口",
        [
            [(0.22, 0.22), (0.22, 0.8)],
            [(0.22, 0.22), (0.78, 0.22), (0.78, 0.8)],
            [(0.22, 0.8), (0.78, 0.8)],
        ],
    ),
    "日": (
        "日",
        [
            [(0.27, 0.13), (0.27, 0.87)],
            [(0.27, 0.13), (0.73, 0.13), (0.73, 0.87)],
            [(0.27, 0.50), (0.73, 0.50)],
            [(0.27, 0.87), (0.73, 0.87)],
        ],
    ),
    "木": (
        "木",
        [
            [(0.15, 0.35), (0.85, 0.35)],
            [(0.5, 0.12), (0.5, 0.89)],
            [(0.48, 0.37), (0.32, 0.64), (0.12, 0.8)],
            [(0.52, 0.37), (0.68, 0.65), (0.88, 0.8)],
        ],
    ),
    "上": (
        "一",
        [[(0.48, 0.12), (0.48, 0.81)], [(0.48, 0.42), (0.78, 0.42)], [(0.14, 0.81), (0.86, 0.81)]],
    ),
    "下": (
        "一",
        [[(0.12, 0.22), (0.88, 0.22)], [(0.48, 0.22), (0.48, 0.89)], [(0.52, 0.43), (0.76, 0.61)]],
    ),
    "山": (
        "山",
        [
            [(0.5, 0.13), (0.5, 0.82)],
            [(0.18, 0.38), (0.18, 0.82), (0.82, 0.82)],
            [(0.82, 0.38), (0.82, 0.82)],
        ],
    ),
    "田": (
        "田",
        [
            [(0.19, 0.19), (0.19, 0.81)],
            [(0.19, 0.19), (0.81, 0.19), (0.81, 0.81)],
            [(0.5, 0.19), (0.5, 0.81)],
            [(0.19, 0.5), (0.81, 0.5)],
            [(0.19, 0.81), (0.81, 0.81)],
        ],
    ),
    "土": (
        "土",
        [[(0.25, 0.40), (0.75, 0.40)], [(0.5, 0.12), (0.5, 0.81)], [(0.12, 0.81), (0.88, 0.81)]],
    ),
}


# Practice test, deliberately not an official HSK form or scale.
def make_exam(index, level, rng=None):
    if not level.startswith("HSK"):
        raise ValueError("Chỉ tạo đề luyện cho cấp HSK")
    rng = rng or random.Random()
    keys = list(index.by_level.get(level, []))
    rng.shuffle(keys)
    specs = [("listening", "multiple_choice", 10), ("reading", "multiple_choice", 10)]
    if level not in ("HSK1", "HSK2"):
        specs.append(("writing", "reorder", 5))
    out = []
    used = set()
    for section, kind, count in specs:
        n = 0
        for k in keys:
            if k in used:
                continue
            qs = [
                q
                for q in index.words[k][1]["exercises"]
                if q["type"] == kind
                and (section != "listening" or q.get("audioText"))
                and (
                    kind != "multiple_choice"
                    or len(set(q.get("options", []))) >= 3
                    and q["answer"] in q["options"]
                )
                and (kind != "reorder" or "".join(q.get("tokens", [])) == q["answer"])
            ]
            if not qs:
                continue
            q = dict(rng.choice(qs))
            q["section"] = section
            q["word_id"] = k
            if kind == "multiple_choice":
                q["options"] = list(q["options"])
                rng.shuffle(q["options"])
            else:
                q["tokens"] = list(q["tokens"])
                rng.shuffle(q["tokens"])
            if kind == "reorder" and len(set(q["tokens"])) > 1 and "".join(q["tokens"]) == q["answer"]:
                q["tokens"].reverse()
            out.append(q)
            used.add(k)
            n += 1
            if n == count:
                break
        if n != count:
            raise ValueError("Chưa đủ dữ liệu đề luyện " + level)
    return out


def grade_exam(questions, answers):
    sections = {}
    results = []
    for i, q in enumerate(questions):
        a = answers.get(i, "")
        ok = bool(a.strip()) and correct(q, a)
        row = sections.setdefault(q["section"], {"total": 0, "correct": 0})
        row["total"] += 1
        row["correct"] += int(ok)
        results.append(ok)
    return sections, results


def save_exam(state, level, results, now=None):
    h = state.setdefault("exam_history", [])
    h.append({"level": level, "date": day_key(now), "correct": sum(results), "total": len(results)})
    del h[:-100]
    for ok in results:
        record_skill(state, "exam", ok, now)
