"""Dependency-free data model and atomic local storage."""
from dataclasses import dataclass, asdict, field
from pathlib import Path
import json
import os
import tempfile
from uuid import uuid4

from .themes import THEMES, LEGACY, DEFAULT

COLORS = {k: v.top for k, v in THEMES.items()}
ICONS = {"note": "Note", "study": "Study", "idea": "Ideas", "tasks": "Tasks"}

@dataclass
class Note:
    id: str = field(default_factory=lambda: uuid4().hex)
    title: str = ""
    text: str = ""
    color: str = DEFAULT
    icon: str = "note"

@dataclass
class State:
    notes: list[Note] = field(default_factory=list)
    side: str = "right"
    anchor: float = 0.5

    def add(self):
        note = Note()
        self.notes.insert(0, note)
        return note

    def delete(self, note_id):
        self.notes[:] = [n for n in self.notes if n.id != note_id]

    def move(self, note_id, delta):
        index = next((i for i, n in enumerate(self.notes) if n.id == note_id), -1)
        target = index + delta
        if index >= 0 and 0 <= target < len(self.notes):
            self.notes[index], self.notes[target] = self.notes[target], self.notes[index]
            return True
        return False

def load(path: Path):
    if not path.exists():
        return State()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") not in (1, 2):
        raise ValueError("Unsupported notes file format.")
    notes = []
    for n in data["notes"]:
        if not all(isinstance(n[k], str) for k in ("id", "title", "text", "color")):
            raise ValueError("Invalid note fields.")
        color = LEGACY.get(n["color"], n["color"]) if data["version"] == 1 else n["color"]
        if not n["id"] or color not in COLORS or any(old.id == n["id"] for old in notes):
            raise ValueError("Invalid note ID or colour.")
        glyph = n.get("icon", "note")
        if not isinstance(glyph, str) or glyph not in ICONS:
            glyph = "note"
        notes.append(Note(n["id"], n["title"], n["text"], color, glyph))
    side = data.get("side", "right")
    anchor = data.get("anchor", 0.5)
    if side not in ("left", "right") or not isinstance(anchor, (float, int)) or not 0 <= anchor <= 1:
        raise ValueError("Invalid edge settings.")
    return State(notes, side, anchor)

def save(path: Path, state: State):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep a rollback copy before the first upgrade write.
    if path.exists():
        original = path.read_bytes()
        if json.loads(original).get("version") == 1:
            backup = path.with_name("notes.v1-backup.json")
            if not backup.exists():
                backup_fd, backup_tmp = tempfile.mkstemp(prefix=".sidenote-backup-", dir=path.parent)
                try:
                    with os.fdopen(backup_fd, "wb") as f:
                        f.write(original)
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(backup_tmp, backup)
                finally:
                    if os.path.exists(backup_tmp):
                        os.unlink(backup_tmp)
    payload = {"version": 2, "notes": [asdict(n) for n in state.notes],
               "side": state.side, "anchor": state.anchor}
    fd, tmp = tempfile.mkstemp(prefix=".sidenote-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
