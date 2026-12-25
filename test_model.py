import json
from pathlib import Path
import tempfile
import unittest
from sidenote.model import State, load, save, COLORS
from sidenote.layout import arrange

class ModelTests(unittest.TestCase):
    def test_round_trip_unicode_and_order(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "nested" / "notes.json"
            s = State(side="left", anchor=0.3)
            first = s.add()
            first.title, first.text = "प्रोजेक्ट", "hello\n🌿"
            second = s.add()
            second.color = "burgundy"
            second.icon = "idea"
            self.assertTrue(s.move(first.id, -1))
            save(p, s)
            self.assertEqual(load(p), s)
            self.assertEqual(list(p.parent.iterdir()), [p])

    def test_add_delete_and_boundaries(self):
        s = State()
        a, b = s.add(), s.add()
        self.assertNotEqual(a.id, b.id)
        self.assertFalse(s.move(b.id, -1))
        self.assertFalse(s.move(a.id, 1))
        self.assertFalse(s.move("missing", 1))
        self.assertTrue(s.move(a.id, -1))
        s.delete(b.id)
        self.assertEqual(s.notes, [a])
        self.assertIn(a.color, COLORS)

    def test_bad_file_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "notes.json"
            p.write_text("{ broken")
            with self.assertRaises(ValueError):
                load(p)
            self.assertEqual(p.read_text(), "{ broken")

    def test_reject_unknown_version(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "notes.json"
            p.write_text(json.dumps({"version": 99, "notes": []}))
            with self.assertRaises(ValueError):
                load(p)

    def test_legacy_migration_preserves_original(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "notes.json"
            original = {"version": 1, "notes": [{"id": "old-1", "title": "School", "text": "Keep this", "color": "sky"}], "side": "left", "anchor": .3}
            p.write_text(json.dumps(original))
            data = load(p)
            self.assertEqual(data.notes[0].id, "old-1")
            self.assertEqual(data.notes[0].text, "Keep this")
            self.assertEqual(data.notes[0].color, "sapphire")
            self.assertEqual(data.notes[0].icon, "note")
            self.assertEqual(data.side, "left")
            save(p, data)
            self.assertEqual(json.loads((p.parent / "notes.v1-backup.json").read_text()), original)
            self.assertEqual(json.loads(p.read_text())["version"], 2)
            self.assertEqual(load(p), data)

    def test_fresh_empty_default(self):
        with tempfile.TemporaryDirectory() as d:
            state = load(Path(d) / "notes.json")
            self.assertEqual(state.notes, [])
            self.assertEqual(state.add().color, "obsidian")

    def test_empty_state_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "notes.json"
            save(p, State())
            self.assertEqual(load(p).notes, [])

class LayoutTests(unittest.TestCase):
    def test_bounds(self):
        for side in ("left", "right"):
            for w, h in ((800, 600), (1920, 1040), (1280, 720)):
                for anchor in (0, 0.5, 1):
                    l = arrange(-100, 30, w, h, side, anchor, 200)
                    bounds = [*l.tabs, *l.cards, l.plus]
                    for x, y, ww, hh in bounds:
                        self.assertGreaterEqual(x, -100)
                        self.assertGreaterEqual(y, 30)
                        self.assertLessEqual(x + ww, w - 100)
                        self.assertLessEqual(y + hh, h + 30)
                    self.assertEqual(len(l.cards), l.capacity)
                    self.assertEqual(l.plus[0], -100 if side == "left" else w - 130)
                    self.assertEqual(len(l.tabs), l.capacity)

    def test_plus_position_stays_fixed(self):
        for anchor in (0, .5, 1):
            empty = arrange(0, 0, 800, 600, "right", anchor, 0)
            full = arrange(0, 0, 800, 600, "right", anchor, 50)
            self.assertEqual(empty.plus, full.plus)
            _, py, _, ph = full.plus
            for _, y, _, h in full.tabs:
                self.assertTrue(y+h <= py or y >= py+ph)

    def test_empty_controls(self):
        l = arrange(0, 0, 800, 600, "right", .5, 0)
        self.assertEqual(l.cards, ())
        self.assertEqual(l.tabs, ())

if __name__ == "__main__":
    unittest.main()
