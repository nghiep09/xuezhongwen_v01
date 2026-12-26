"""Shared selection and grading cues for answer controls."""

from kivy.animation import Animation
from kivy.utils import get_color_from_hex as color

GREEN = "#137A45"
SELECTED = "#83E28E"
RED = "#BE2331"


def paint(b, shade):
    b.background_color = color(shade)
    b.color = color("#29450F" if shade == SELECTED else "#FFFFFF")
    b.disabled_color = b.color
    b.opacity = 1


def select(buttons, value):
    for b, v in buttons:
        if v == value:
            paint(b, SELECTED)
        else:
            b.background_color = color("#F3EBE9")
            b.color = color("#382D2D")
            b.opacity = 0.54 if value is not None else 1


def grade(b, ok):
    paint(b, GREEN if ok else RED)
    if ok:
        pulse = Animation(background_color=color("#26B961"), d=0.13) + Animation(
            background_color=color(GREEN), d=0.14
        )
        (
            pulse
            + Animation(background_color=color("#26B961"), d=0.12)
            + Animation(background_color=color(GREEN), d=0.13)
        ).start(b)


def result(buttons, value, ok):
    for b, v in buttons:
        if v == value:
            grade(b, ok)


def tokens(buttons, selected):
    for i, b in enumerate(buttons):
        if i in selected:
            paint(b, SELECTED)
        else:
            b.background_color = color("#FFF0F1")
            b.color = color("#271D21")
            b.opacity = 0.58 if selected else 1
