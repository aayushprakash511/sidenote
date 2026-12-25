"""SideNote Obsidian Edition: one native edge tab per note, no sidebar."""
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QRect, QRectF, QPoint, QPointF, QPropertyAnimation, QEasingCurve, QStandardPaths, QLockFile
from PySide6.QtGui import QColor, QCursor, QIcon, QPainter, QPixmap, QShortcut, QKeySequence, QLinearGradient, QPen, QPainterPath, QFont, QFontMetrics
from PySide6.QtWidgets import (QApplication, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLineEdit, QPlainTextEdit, QMenu, QSystemTrayIcon,
                             QMessageBox, QGraphicsDropShadowEffect)
from .model import load, save, ICONS
from .themes import THEMES
from .layout import arrange

FLAGS = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
HOVER_MS, OPEN_MS, CLOSE_MS, DISMISS_MS = 150, 240, 200, 350
TAB_MS = 180

def icon():
    p = QPixmap(64, 64)
    p.fill(Qt.GlobalColor.transparent)
    q = QPainter(p)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setPen(Qt.PenStyle.NoPen)
    for c, rect in [("#354961", QRect(16, 5, 43, 43)), ("#98765D", QRect(10, 11, 43, 43)), ("#303238", QRect(4, 17, 43, 43))]:
        q.setBrush(QColor(c))
        q.drawRoundedRect(rect, 8, 8)
    q.setPen(QColor("#F2F3F5"))
    q.drawLine(13, 31, 37, 31)
    q.drawLine(13, 39, 32, 39)
    q.end()
    return QIcon(p)

class Floating(QWidget):
    def __init__(self):
        super().__init__(None, FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

class EdgeTab(Floating):
    def __init__(self, c, note=None):
        super().__init__()
        self.c, self.note = c, note
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.press = None
        self.dragged = False
        self.update_label()

    def update_label(self):
        # Drawing the title inside the expanded tab avoids a separate tooltip.
        self.setToolTip("" if self.note else "Click: add note • Drag: move • Right-click: settings")
        self.setAccessibleName((self.note.title or "Untitled") if self.note else "Add note")
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        right = self.c.state.side == "right"
        t = THEMES[self.note.color] if self.note else None
        accent = QColor(t.accent if t else "#DCE4EF")
        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0, QColor("#414752" if self.underMouse() else "#343A44"))
        grad.setColorAt(.43, QColor("#272C35"))
        grad.setColorAt(1, QColor("#13161C"))
        r = QRectF(.6, 1, w-1.2, h-2)
        # Round the exposed edge, flush against the desktop boundary.
        path = QPainterPath()
        path.addRoundedRect(r, 10, 10)
        square = QPainterPath()
        square.addRect(QRectF(w-11 if right else .6, 1, 10.4, h-2))
        path = path.united(square)
        p.setBrush(grad)
        p.setPen(QPen(QColor(186, 201, 222, 104 if self.underMouse() else 65), .8))
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        if self.note:
            strip_x = 4 if right else w-7
            halo = QColor(accent)
            halo.setAlpha(40)
            p.setBrush(halo)
            p.drawRoundedRect(QRectF(strip_x-1, 7, 5, h-14), 2.5, 2.5)
            p.setBrush(accent)
            p.drawRoundedRect(QRectF(strip_x, 9, 2.5, h-18), 1.2, 1.2)
        # Icon sits near the exposed end of the tab as the title expands.
        center_x = (17 if right else w-17) if self.note else w/2
        p.save()
        p.translate(center_x, h/2)
        p.scale(.63 if self.note else .85, .63 if self.note else .85)
        pen = QPen(accent if self.note else QColor("#E6ECF3"), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        glyph = self.note.icon if self.note else "plus"
        if glyph == "plus":
            p.drawLine(QPointF(-6, 0), QPointF(6, 0))
            p.drawLine(QPointF(0, -6), QPointF(0, 6))
        elif glyph == "study":
            glyph_path = QPainterPath(QPointF(-9,-7))
            glyph_path.quadTo(-4,-9,0,-6)
            glyph_path.quadTo(4,-9,9,-7)
            glyph_path.lineTo(9,7)
            glyph_path.quadTo(4,5,0,8)
            glyph_path.quadTo(-4,5,-9,7)
            glyph_path.closeSubpath()
            glyph_path.moveTo(0,-6); glyph_path.lineTo(0,8)
            p.drawPath(glyph_path)
        elif glyph == "idea":
            glyph_path = QPainterPath(QPointF(-4,5))
            glyph_path.cubicTo(-4,2,-8,0,-8,-4)
            glyph_path.cubicTo(-8,-14,8,-14,8,-4)
            glyph_path.cubicTo(8,0,4,2,4,5)
            glyph_path.lineTo(-4,5)
            p.drawPath(glyph_path)
            p.drawLine(QPointF(-3,8), QPointF(3,8))
        elif glyph == "tasks":
            glyph_path = QPainterPath(QPointF(-8,0))
            glyph_path.lineTo(-2,6); glyph_path.lineTo(8,-6)
            p.drawPath(glyph_path)
        else:
            p.drawRoundedRect(QRectF(-7,-9,14,18),3,3)
            for y in (-3,1,5):
                p.drawLine(QPointF(-3,y),QPointF(3 if y!=5 else 1,y))
        p.restore()
        if self.note and w > 48:
            font = QFont("Segoe UI", 9)
            font.setWeight(QFont.Weight.DemiBold)
            p.setFont(font)
            p.setPen(QColor("#EFF2F7"))
            label = QFontMetrics(font).elidedText(self.note.title or "Untitled", Qt.TextElideMode.ElideRight, max(0,w-40))
            rect = QRectF(31 if right else 8, 0, max(0,w-39), h)
            p.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)
        p.end()

    def enterEvent(self, event):
        self.update()
        if self.note:
            self.c.request_hover(self.note.id)

    def leaveEvent(self, event):
        self.update()
        if self.note:
            self.c.cancel_hover(self.note.id)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.c.show_tray_menu()
        elif event.button() == Qt.MouseButton.LeftButton:
            self.press = event.globalPosition().toPoint()
            self.dragged = False

    def mouseMoveEvent(self, event):
        if self.press is not None and self.note is None:
            pos = event.globalPosition().toPoint()
            if self.dragged or (pos - self.press).manhattanLength() > 5:
                self.dragged = True
                self.c.set_anchor(pos.y())

    def mouseReleaseEvent(self, event):
        if self.press is not None and not self.dragged:
            if self.note:
                self.c.open_note(self.note.id, explicit=True)
            else:
                self.c.add_note()
        self.press = None

    def wheelEvent(self, event):
        if event.angleDelta().y():
            self.c.page(-1 if event.angleDelta().y() > 0 else 1)
            event.accept()

class Card(Floating):
    def __init__(self, c, note):
        super().__init__()
        self.c, self.note = c, note
        self.setWindowTitle("SideNote — " + (note.title or "Untitled"))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(9, 9, 9, 9)
        self.paper = QFrame()
        self.paper.setObjectName("paper")
        outer.addWidget(self.paper)
        shadow = QGraphicsDropShadowEffect(self.paper)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 92))
        self.paper.setGraphicsEffect(shadow)
        layout = QVBoxLayout(self.paper)
        layout.setContentsMargins(13, 10, 11, 11)
        layout.setSpacing(6)
        header = QHBoxLayout()
        header.setSpacing(6)
        self.title = QLineEdit(note.title)
        self.title.setPlaceholderText("Untitled")
        self.title.setMaxLength(160)
        self.title.textChanged.connect(self.changed)
        header.addWidget(self.title, 1)
        self.more = QPushButton("⋯")
        self.more.setFixedSize(28, 25)
        self.more.setToolTip("Theme, reorder or delete")
        self.more.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.more.clicked.connect(self.menu)
        header.addWidget(self.more)
        layout.addLayout(header)
        self.rule = QFrame()
        self.rule.setFixedHeight(1)
        layout.addWidget(self.rule)
        self.body = QPlainTextEdit(note.text)
        self.body.setPlaceholderText("Write something…")
        self.body.setTabChangesFocus(True)
        self.body.textChanged.connect(self.changed)
        layout.addWidget(self.body, 1)
        self.apply_theme()
        self.escape = QShortcut(QKeySequence("Escape"), self)
        self.escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.escape.activated.connect(c.dismiss)

    def changed(self):
        self.note.title = self.title.text()
        self.note.text = self.body.toPlainText()
        self.setWindowTitle("SideNote — " + (self.note.title or "Untitled"))
        self.c.update_tab(self.note.id)
        self.c.schedule_save()

    def apply_theme(self):
        t = THEMES[self.note.color]
        border = "rgba(20,20,20,45)" if t.light else "rgba(255,255,255,48)"
        line = "rgba(20,20,20,35)" if t.light else "rgba(255,255,255,37)"
        self.paper.setStyleSheet(f"QFrame#paper {{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {t.top},stop:1 {t.bottom}); border:1px solid {border};border-radius:12px;}}")
        self.title.setStyleSheet(f"QLineEdit {{background:transparent;border:0;color:{t.text};placeholder-text-color:{t.muted};font-family:'Segoe UI Variable','Segoe UI';font-size:14px;font-weight:600;selection-background-color:{t.accent};selection-color:{t.text};}}")
        self.body.setStyleSheet(f"QPlainTextEdit {{background:transparent;border:0;color:{t.text};placeholder-text-color:{t.muted};font-family:'Segoe UI Variable','Segoe UI';font-size:13px;selection-background-color:{t.accent};selection-color:{t.text};}} QScrollBar:vertical {{background:transparent;width:7px;}} QScrollBar::handle:vertical {{background:{line};min-height:18px;border-radius:3px;}} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}")
        self.rule.setStyleSheet(f"background:{line};border:0;")
        self.more.setStyleSheet(f"QPushButton {{color:{t.text};background:{line};border:0;border-radius:7px;font:600 17px 'Segoe UI';}} QPushButton:hover {{background:{border};}}")
        self.c.update_tab(self.note.id)

    def menu(self):
        menu = QMenu(self)
        palette = menu.addMenu("Theme")
        for key, t in THEMES.items():
            swatch = QPixmap(18, 18)
            swatch.fill(QColor(t.top))
            a = palette.addAction(QIcon(swatch), t.name)
            a.setCheckable(True)
            a.setChecked(key == self.note.color)
            a.triggered.connect(lambda checked=False, value=key: self.recolor(value))
        glyph_menu = menu.addMenu("Tab icon")
        for key, label in ICONS.items():
            action = glyph_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(key == self.note.icon)
            action.triggered.connect(lambda checked=False, value=key: self.set_icon(value))
        menu.addSeparator()
        i = next(i for i, n in enumerate(self.c.state.notes) if n.id == self.note.id)
        up = menu.addAction("Move tab up")
        down = menu.addAction("Move tab down")
        up.setEnabled(i > 0)
        down.setEnabled(i < len(self.c.state.notes)-1)
        up.triggered.connect(lambda: self.c.move_note(self.note.id, -1))
        down.triggered.connect(lambda: self.c.move_note(self.note.id, 1))
        menu.addSeparator()
        menu.addAction("Delete note", lambda: self.c.delete_note(self.note.id))
        menu.exec(self.more.mapToGlobal(QPoint(0, self.more.height())))

    def set_icon(self, value):
        self.note.icon = value
        self.c.update_tab(self.note.id)
        self.c.schedule_save()

    def recolor(self, color):
        self.note.color = color
        self.apply_theme()
        self.c.schedule_save()

class Controller:
    def __init__(self, app, path):
        self.app, self.path = app, path
        self.state = load(path)
        self.dirty = not path.exists()
        self.tabs = {}
        self.targets = {}
        self.tab_targets = {}
        self.tab_animations = {}
        self.expanded_tabs = set()
        self.offset = 0
        self.card = None
        self.active_id = None
        self.closing = False
        self.animation = None
        self.pending_hover = None
        self.next_open = None
        self.plus = EdgeTab(self)
        self.save_timer = self.timer(300, self.flush, True)
        self.hover_timer = self.timer(HOVER_MS, self.hover_ready, True)
        self.dismiss_timer = self.timer(DISMISS_MS, self.hide_if_outside, True)
        self.monitor = self.timer(50, self.poll)
        self.tray = QSystemTrayIcon(icon(), app)
        self.tray.setToolTip("SideNote — Obsidian")
        self.tray_menu = QMenu()
        self.tray_menu.addAction("New note", self.add_note)
        self.tray_menu.addAction("Hide open note", self.dismiss)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Previous tabs", lambda: self.page(-1))
        self.tray_menu.addAction("Next tabs", lambda: self.page(1))
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Move to left edge", lambda: self.set_side("left"))
        self.tray_menu.addAction("Move to right edge", lambda: self.set_side("right"))
        self.tray_menu.addAction("Centre tabs", lambda: self.set_anchor_fraction(0.5))
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Quit SideNote", self.quit)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.setContextMenu(self.tray_menu)
            self.tray.show()
        app.aboutToQuit.connect(self.flush)
        app.primaryScreenChanged.connect(self.screen_changed)
        self.screen = None
        self.screen_changed()

    def timer(self, ms, callback, single=False):
        timer = QTimer()
        timer.setInterval(ms)
        timer.setTimerType(Qt.TimerType.PreciseTimer)
        timer.setSingleShot(single)
        timer.timeout.connect(callback)
        return timer

    def screen_changed(self, *_):
        if self.screen is not None:
            try:
                self.screen.availableGeometryChanged.disconnect(self.refresh)
            except (RuntimeError, TypeError):
                pass
        self.screen = self.app.primaryScreen()
        self.screen.availableGeometryChanged.connect(self.refresh)
        self.refresh()

    def layout(self):
        g = self.screen.availableGeometry()
        return arrange(g.x(), g.y(), g.width(), g.height(), self.state.side, self.state.anchor, len(self.state.notes)-self.offset)

    def refresh(self, *_):
        self.offset = min(max(self.offset, 0), max(0, len(self.state.notes)-1))
        layout = self.layout()
        shown = self.state.notes[self.offset:self.offset+layout.capacity]
        ids = {n.id for n in shown}
        for key in list(self.tabs):
            if key not in ids:
                tab = self.tabs.pop(key)
                self.stop_tab_animation(key)
                self.expanded_tabs.discard(key)
                tab.hide()
                tab.deleteLater()
        self.targets = {}
        self.tab_targets = {}
        for note, tab_rect, card_rect in zip(shown, layout.tabs, layout.cards):
            tab = self.tabs.get(note.id)
            if tab is None:
                tab = self.tabs[note.id] = EdgeTab(self, note)
            self.stop_tab_animation(note.id)
            self.tab_targets[note.id] = QRect(*tab_rect)
            tab.setGeometry(self.tab_geometry(note.id, note.id in self.expanded_tabs))
            tab.show()
            tab.raise_()
            self.targets[note.id] = QRect(*card_rect)
        self.plus.setGeometry(QRect(*layout.plus))
        self.plus.show()
        self.plus.raise_()
        if self.card and not self.closing:
            if self.active_id not in self.targets:
                self.next_open = None
                self.begin_close()
            else:
                self.stop_animation()
                self.card.setGeometry(self.targets[self.active_id])

    def tab_geometry(self, note_id, expanded):
        rect = QRect(self.tab_targets[note_id])
        if expanded:
            width = min(148, max(rect.width(), self.screen.availableGeometry().width() // 4))
            edge = rect.right()
            rect.setWidth(width)
            if self.state.side == "right":
                rect.moveRight(edge)
        return rect

    def stop_tab_animation(self, note_id):
        animation = self.tab_animations.pop(note_id, None)
        if animation:
            animation.stop()
            animation.deleteLater()

    def expand_tab(self, note_id, expanded):
        tab = self.tabs.get(note_id)
        if tab is None:
            return
        if expanded:
            self.expanded_tabs.add(note_id)
        else:
            self.expanded_tabs.discard(note_id)
        self.stop_tab_animation(note_id)
        target = self.tab_geometry(note_id, expanded)
        if tab.geometry() == target:
            return
        a = QPropertyAnimation(tab, b"geometry")
        a.setDuration(TAB_MS)
        a.setStartValue(tab.geometry())
        a.setEndValue(target)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.tab_animations[note_id] = a
        def done():
            if self.tab_animations.get(note_id) is a:
                self.tab_animations.pop(note_id, None)
                a.deleteLater()
        a.finished.connect(done)
        a.start()

    def update_tab(self, note_id):
        if note_id in self.tabs:
            self.tabs[note_id].update_label()

    def cursor_on_tab(self, note_id):
        tab = self.tabs.get(note_id)
        return bool(tab and tab.isVisible() and tab.geometry().contains(QCursor.pos()))

    def request_hover(self, note_id):
        self.expand_tab(note_id, True)
        if self.active_id == note_id and not self.closing:
            self.dismiss_timer.stop()
            return
        self.pending_hover = note_id
        self.hover_timer.start()

    def cancel_hover(self, note_id):
        if self.pending_hover == note_id:
            self.pending_hover = None
            self.hover_timer.stop()
        if self.active_id != note_id:
            self.expand_tab(note_id, False)

    def hover_ready(self):
        note_id, self.pending_hover = self.pending_hover, None
        if note_id and self.cursor_on_tab(note_id):
            self.open_note(note_id)

    def editing(self):
        return bool(self.card and self.app.activeWindow() == self.card and
                    self.app.focusWidget() in (self.card.title, self.card.body))

    def inside(self):
        if not self.card or self.active_id not in self.tab_targets:
            return False
        pos = QCursor.pos()
        # Include the active tab, card and gap, but do not keep a note open
        # just because the pointer is near an unrelated tab.
        rect = self.tab_geometry(self.active_id, True).united(self.targets[self.active_id])
        return rect.adjusted(-5, -5, 5, 5).contains(pos)

    def popup_active(self):
        return bool(self.app.activePopupWidget() or self.app.activeModalWidget())

    def poll(self):
        if not self.card or self.closing:
            return
        if self.inside() or self.editing() or self.popup_active():
            self.dismiss_timer.stop()
        elif not self.dismiss_timer.isActive():
            self.dismiss_timer.start()

    def hide_if_outside(self):
        if not self.inside() and not self.editing() and not self.popup_active():
            self.dismiss()

    def offscreen(self, rect):
        g = self.screen.geometry()
        return QPoint(g.x()+g.width() if self.state.side == "right" else g.x()-rect.width(), rect.y())

    def stop_animation(self):
        if self.animation:
            self.animation.stop()
            self.animation.deleteLater()
            self.animation = None

    def animate(self, end, opening, callback=None):
        self.stop_animation()
        a = QPropertyAnimation(self.card, b"pos")
        a.setDuration(OPEN_MS if opening else CLOSE_MS)
        a.setStartValue(self.card.pos())
        a.setEndValue(end)
        a.setEasingCurve(QEasingCurve.Type.OutCubic if opening else QEasingCurve.Type.InCubic)
        self.animation = a
        def finished():
            if self.animation is a:
                self.animation = None
                a.deleteLater()
                if callback:
                    callback()
        a.finished.connect(finished)
        a.start()

    def open_note(self, note_id, explicit=False, focus=False):
        if note_id not in self.targets:
            return
        self.expand_tab(note_id, True)
        if self.card and self.active_id == note_id:
            self.dismiss_timer.stop()
            if self.closing:
                self.next_open = None
                self.closing = False
                self.animate(self.targets[note_id].topLeft(), True)
                self.monitor.start()
            if focus:
                self.card.activateWindow()
                self.card.title.setFocus()
            return
        if self.editing() and not explicit:
            return
        if self.card:
            self.next_open = (note_id, explicit, focus)
            if not self.closing:
                self.begin_close()
            return
        note = next((n for n in self.state.notes if n.id == note_id), None)
        if not note:
            return
        self.active_id = note_id
        self.card = Card(self, note)
        target = self.targets[note_id]
        self.card.resize(target.size())
        self.card.move(self.offscreen(target))
        self.card.show()
        self.card.raise_()
        self.closing = False
        self.dismiss_timer.stop()
        self.animate(target.topLeft(), True)
        self.monitor.start()
        if focus:
            self.card.activateWindow()
            self.card.title.setFocus()
        elif explicit:
            self.card.activateWindow()
            self.card.body.setFocus()

    def begin_close(self):
        if not self.card or self.closing:
            return
        self.closing = True
        self.monitor.stop()
        self.dismiss_timer.stop()
        focus = self.app.focusWidget()
        if focus in (self.card.title, self.card.body):
            focus.clearFocus()
        self.animate(self.offscreen(self.card.geometry()), False, self.finish_close)
        self.flush()

    def finish_close(self):
        old_id = self.active_id
        if old_id is not None:
            self.expand_tab(old_id, False)
        if self.card:
            self.card.hide()
            self.card.deleteLater()
        self.card, self.active_id = None, None
        self.closing = False
        pending, self.next_open = self.next_open, None
        if pending:
            note_id, explicit, focus = pending
            if explicit or self.cursor_on_tab(note_id):
                self.open_note(note_id, explicit, focus)

    def dismiss(self):
        self.next_open = None
        self.pending_hover = None
        self.hover_timer.stop()
        self.dismiss_timer.stop()
        self.monitor.stop()
        for key in list(self.expanded_tabs):
            if key != self.active_id:
                self.expand_tab(key, False)
        self.begin_close()

    def add_note(self):
        note = self.state.add()
        self.offset = 0
        self.schedule_save()
        self.refresh()
        self.open_note(note.id, explicit=True, focus=True)

    def delete_note(self, note_id):
        note = next((n for n in self.state.notes if n.id == note_id), None)
        if note is None:
            return
        if note.title.strip() or note.text.strip():
            if QMessageBox.question(self.card, "Delete note?", "Delete this note permanently?") != QMessageBox.StandardButton.Yes:
                return
        self.state.delete(note_id)
        if self.active_id == note_id:
            self.next_open = None
            self.stop_animation()
            self.dismiss_timer.stop()
            self.finish_close()
        self.schedule_save()
        self.refresh()

    def move_note(self, note_id, delta):
        if self.state.move(note_id, delta):
            idx = next(i for i, n in enumerate(self.state.notes) if n.id == note_id)
            capacity = self.layout().capacity
            self.offset = max(0, min(self.offset, idx))
            if idx >= self.offset + capacity:
                self.offset = idx-capacity+1
            self.schedule_save()
            self.refresh()

    def page(self, direction):
        capacity = self.layout().capacity
        last = max(0, ((len(self.state.notes)-1)//capacity)*capacity)
        self.offset = max(0, min(self.offset + direction*capacity, last))
        self.refresh()

    def set_side(self, side):
        self.state.side = side
        self.schedule_save()
        self.refresh()

    def set_anchor(self, y):
        g = self.screen.availableGeometry()
        self.set_anchor_fraction((y-g.y())/max(1, g.height()))

    def set_anchor_fraction(self, value):
        self.state.anchor = min(1.0, max(0.0, value))
        self.schedule_save()
        self.refresh()

    def schedule_save(self):
        self.dirty = True
        self.save_timer.start()

    def flush(self):
        self.save_timer.stop()
        if not self.dirty:
            return True
        try:
            save(self.path, self.state)
            self.dirty = False
            return True
        except (OSError, ValueError) as exc:
            if self.tray.isVisible():
                self.tray.showMessage("SideNote", f"Could not save notes: {exc}", QSystemTrayIcon.MessageIcon.Warning)
            return False

    def show_tray_menu(self):
        self.tray_menu.popup(QCursor.pos())

    def quit(self):
        if not self.flush():
            QMessageBox.warning(None, "SideNote", "Could not save notes. Resolve the storage issue before quitting.")
            return
        self.tray.hide()
        self.app.quit()

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SideNote")
    app.setOrganizationName("SideNote")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(icon())
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "instance.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "SideNote", "SideNote is already running. Check the edge or system tray.")
        return 0
    try:
        controller = Controller(app, folder / "notes.json")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        QMessageBox.critical(None, "SideNote", f"Could not open notes. Your original file has not been changed.\n\n{exc}\n\n{folder}")
        return 1
    return app.exec()
