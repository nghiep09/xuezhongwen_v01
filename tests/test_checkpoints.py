import json
import unittest
from types import SimpleNamespace
from checkpoints import ASSETS, Track, exam


class Checkpoints(unittest.TestCase):
    def setUp(self):
        grammar = json.loads((ASSETS / "grammar.json").read_text(encoding="utf-8"))
        app = SimpleNamespace(study={}, grammar=grammar)
        self.first, self.second = [Track(app, "grammar", level["name"])
                                   for level in grammar["levels"][:2]]

    def test_thresholds(self):
        t = self.first
        self.assertTrue(t.allowed(0))
        self.assertFalse(t.allowed(1))
        group,key=t.practice_key(0)
        t.app.study[group]={key:80}
        self.assertFalse(t.allowed(1))
        t.app.study[group][key]=81
        self.assertTrue(t.allowed(1))
        self.assertFalse(t.allowed(2))
        self.assertTrue(t.allowed(None))
        for i in range(len(t.items)):
            t.scores[t.key(i)] = 80
        self.assertTrue(t.allowed(None))
        t.scores[t.key(None)] = 78
        self.assertFalse(self.second.allowed())
        t.scores[t.key(None)] = 80
        self.assertTrue(self.second.allowed())

    def test_direct_placement(self):
        t = self.second
        self.assertFalse(t.allowed())
        self.assertTrue(t.allowed(None))
        t.scores[t.key(None)] = 78
        self.assertFalse(t.allowed())
        t.scores[t.key(None)] = 80
        self.assertTrue(t.allowed(len(t.items)-1))
        self.assertTrue(self.first.allowed(1))
        self.assertNotIn(self.first.key(None), t.scores)
        self.assertTrue(Track(t.app, "grammar", t.names[2]).allowed())
        self.assertFalse(Track(t.app, "grammar", t.names[2]).allowed(1))

    def test_short_lesson(self):
        for i, count in [(0,20),(None,50)]:
            questions = exam("grammar", self.first.items, i)
            self.assertEqual(len(questions),count)
            self.assertEqual(len({q["id"] for q in questions}),count)
