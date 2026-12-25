"""Qt offscreen tests: native compositor/focus behaviour needs Windows testing."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from sidenote.app import Controller, HOVER_MS, OPEN_MS, CLOSE_MS, DISMISS_MS, TAB_MS
from sidenote.model import load, State, save
from sidenote.themes import THEMES

class UITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "notes.json"
        self.c = Controller(self.app, self.path)
        self.inside = patch.object(self.c, "inside", return_value=True).start()
        self.addCleanup(patch.stopall)

    def tearDown(self):
        c = self.c
        c.dismiss()
        QTest.qWait(CLOSE_MS+60)
        c.plus.hide()
        c.flush()
        c.app.aboutToQuit.disconnect(c.flush)
        c.app.primaryScreenChanged.disconnect(c.screen_changed)
        c.screen.availableGeometryChanged.disconnect(c.refresh)
        for w in [c.plus, *c.tabs.values()]:
            w.deleteLater()
        c.tray.hide()
        c.tray.deleteLater()
        c.tray_menu.deleteLater()
        self.app.processEvents()
        self.tmp.cleanup()

    def test_fresh_install_only_plus(self):
        self.assertEqual(self.c.state.notes, [])
        self.assertEqual(self.c.tabs, {})
        self.assertIsNone(self.c.card)
        self.assertTrue(self.c.plus.isVisible())
        QTest.mouseClick(self.c.plus, Qt.MouseButton.LeftButton)
        self.assertEqual(len(self.c.tabs), 1)
        self.assertEqual(self.c.card.note.color, "obsidian")
        self.assertIsNone(self.c.card.parentWidget())

    def test_existing_tabs_permanent_plus_hover_is_inert(self):
        for _ in range(3):
            self.c.state.add()
        self.c.refresh()
        plus_position = self.c.plus.pos()
        self.assertTrue(all(t.isVisible() for t in self.c.tabs.values()))
        self.c.plus.enterEvent(None)
        QTest.qWait(HOVER_MS+TAB_MS+60)
        self.assertEqual(len(self.c.state.notes), 3)
        self.assertEqual(self.c.plus.pos(), plus_position)
        self.assertIsNone(self.c.card)
        self.assertFalse(self.c.monitor.isActive())
        self.assertTrue(all(t.isVisible() for t in self.c.tabs.values()))
        self.assertFalse(self.c.expanded_tabs)

    def test_saved_notes_restore_without_opening_card(self):
        path = Path(self.tmp.name) / "restart.json"
        state = State()
        for name, glyph in (("Study", "study"), ("Ideas", "idea")):
            n = state.add()
            n.title, n.icon = name, glyph
        save(path, state)
        restarted = Controller(self.app, path)
        try:
            self.assertEqual(set(restarted.tabs), {n.id for n in state.notes})
            self.assertTrue(all(t.isVisible() for t in restarted.tabs.values()))
            self.assertIsNone(restarted.card)
            self.assertFalse(restarted.monitor.isActive())
            self.assertTrue(restarted.plus.isVisible())
            self.assertEqual(restarted.state.notes[0].icon, "idea")
        finally:
            restarted.dismiss()
            self.app.aboutToQuit.disconnect(restarted.flush)
            self.app.primaryScreenChanged.disconnect(restarted.screen_changed)
            restarted.screen.availableGeometryChanged.disconnect(restarted.refresh)
            for w in [restarted.plus, *restarted.tabs.values()]:
                w.hide()
                w.deleteLater()
            restarted.tray.hide()
            restarted.tray.deleteLater()
            restarted.tray_menu.deleteLater()
            self.app.processEvents()

    def test_expanding_tab_keeps_edge_fixed(self):
        n = self.c.state.add()
        for side in ("right", "left"):
            self.c.set_side(side)
            tab = self.c.tabs[n.id]
            base = self.c.tab_targets[n.id]
            self.c.expand_tab(n.id, True)
            QTest.qWait(TAB_MS+50)
            self.assertGreater(tab.width(), base.width())
            self.assertEqual(tab.geometry().right() if side == "right" else tab.x(),
                             base.right() if side == "right" else base.x())
            self.assertFalse(tab.geometry().intersects(self.c.targets[n.id]))
            self.c.expand_tab(n.id, False)
            QTest.qWait(TAB_MS+50)
            self.assertEqual(tab.geometry(), base)
            self.assertTrue(tab.isVisible())

    def test_hover_delay_and_slide(self):
        n = self.c.state.add()
        self.c.refresh()
        with patch.object(self.c, "cursor_on_tab", return_value=True):
            self.c.request_hover(n.id)
            QTest.qWait(70)
            self.assertIsNone(self.c.card)
            QTest.qWait(HOVER_MS)
            self.assertEqual(self.c.active_id, n.id)
            card = self.c.card
            self.assertNotEqual(card.pos(), self.c.targets[n.id].topLeft())
            QTest.qWait(OPEN_MS+60)
            self.assertEqual(card.pos(), self.c.targets[n.id].topLeft())
            self.c.dismiss()
            QTest.qWait(50)
            self.assertTrue(card.isVisible())
            QTest.qWait(CLOSE_MS+50)
            self.assertIsNone(self.c.card)
            self.assertTrue(self.c.tabs[n.id].isVisible())
            self.assertTrue(self.c.plus.isVisible())
            QTest.qWait(TAB_MS+50)
            self.assertEqual(self.c.tabs[n.id].geometry(), self.c.tab_targets[n.id])

    def test_switch_independent_note(self):
        a,b = self.c.state.add(), self.c.state.add()
        self.c.refresh()
        self.c.open_note(a.id)
        QTest.qWait(OPEN_MS+30)
        with patch.object(self.c, "editing", return_value=False), patch.object(self.c, "cursor_on_tab", return_value=True):
            self.c.open_note(b.id)
            self.assertTrue(self.c.closing)
            self.assertEqual(self.c.active_id, a.id)
            QTest.qWait(CLOSE_MS+60)
            self.assertEqual(self.c.active_id,b.id)
            self.assertEqual(self.c.card.note.id,b.id)
            QTest.qWait(OPEN_MS+30)
            self.assertEqual(self.c.card.pos(),self.c.targets[b.id].topLeft())

    def test_cancel_hover(self):
        n = self.c.state.add()
        self.c.refresh()
        self.c.request_hover(n.id)
        self.c.cancel_hover(n.id)
        QTest.qWait(HOVER_MS+50)
        self.assertIsNone(self.c.card)

    def test_edit_hold_and_dismissal(self):
        n = self.c.state.add()
        self.c.refresh()
        self.c.open_note(n.id)
        self.inside.return_value = False
        with patch.object(self.c, "editing", return_value=True):
            self.c.poll()
            self.assertFalse(self.c.dismiss_timer.isActive())
            self.c.hide_if_outside()
            self.assertEqual(self.c.active_id, n.id)
        with patch.object(self.c, "editing", return_value=False):
            self.c.poll()
            self.assertTrue(self.c.dismiss_timer.isActive())
            QTest.qWait(DISMISS_MS+CLOSE_MS+100)
            self.assertIsNone(self.c.card)
        self.assertTrue(self.c.tabs[n.id].isVisible())
        self.assertFalse(self.c.monitor.isActive())

    def test_edit_recolor_reorder_save(self):
        a = self.c.state.add()
        self.c.add_note()
        card = self.c.card
        n = card.note
        card.title.setText("Economics")
        card.body.setPlainText("Finish chapter")
        for theme in THEMES:
            card.recolor(theme)
            self.assertEqual(self.c.tabs[n.id].note.color, theme)
        card.recolor("emerald")
        card.set_icon("study")
        self.c.move_note(n.id,1)
        QTest.qWait(400)
        state = load(self.path)
        self.assertEqual(state.notes[1].title,"Economics")
        self.assertEqual(state.notes[1].text,"Finish chapter")
        self.assertEqual(state.notes[1].color,"emerald")
        self.assertEqual(state.notes[1].icon,"study")

    def test_delete_and_overflow(self):
        for _ in range(50):
            self.c.state.add()
        self.c.refresh()
        self.assertLess(len(self.c.tabs),50)
        self.c.page(1)
        self.assertGreater(self.c.offset,0)
        n = self.c.state.notes[self.c.offset]
        self.c.delete_note(n.id)
        self.assertNotIn(n.id,self.c.tabs)
        self.c.set_side("left")
        self.assertEqual(self.c.plus.x(),self.c.screen.availableGeometry().x())

if __name__ == "__main__":
    unittest.main()
