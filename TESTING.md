# SideNote v1.3 — verification

Automated tests: Linux, Python 3.12, PySide6 Essentials 6.12.1, Qt offscreen.
The 20 automated tests cover:
- Empty first-run storage and plus-only interface.
- Permanent tabs for user-created notes, including restoration from disk.
- Inert plus hover, click-to-create, title expansion and symmetric edge anchoring.
- Tab stays visible after card dismissal, icon selection and persistence.
- Fixed plus handle location while notes are added.
- New notes default to Obsidian Black.
- Independent tab/card geometry and overflow.
- Cancelled hover and timed hover opening.
- Position-based opening and closing animations.
- Switching between different notes without displaying both.
- Editing holds visibility; dismissal when outside.
- Editing title/body, all eight themes, order, deletion and autosave.
- Persistence, Unicode, malformed-file retention, and v1 migration/backup.

The offscreen compositor does not implement native raise() and related
capabilities, so emitted Qt warnings about those features are expected.
Rendered v1.3 tabs and card were visually inspected using a composite of real Qt offscreen widget captures. Windows compositor behaviour remains unverified.

## Windows acceptance checklist (not yet run)

1. Quit v1.0 first. Run v1.3 with an existing notes file; verify the same note
   titles, contents, order and edge settings. Modify a note, check that the
   version-1 backup exists. Test a separate empty app-data folder for fresh
   install: only + should show.
2. Create two notes with different themes and icons. Move away and confirm
   their compact tabs remain visible. Hover over + and confirm nothing opens.
   The + tab stays in the same position.
3. Hover over one tab for 150 ms. Confirm a real horizontal slide, not a
   static popup or fade. Move to the note and check it stays visible.
4. Leave the region. Confirm the card slides away and the active tab returns to compact width after the dismissal delay.
5. Hover over another tab while editing. Confirm current note stays open;
   click the other tab to switch. Escape should dismiss from the editor.
6. Repeat with a theme menu open; confirm menus do not cause dismissal.
7. Reorder, recolour, delete, and restart. Ensure tabs and notes persist.
8. Drag the + tab and use the tray menu to change screen edges. Check
   visibility with different taskbar locations and display scaling.
9. Add more notes than fit and scroll through tabs. Confirm + is always
   available and no note is lost.
10. Test tray Quit and second-instance prevention.
11. Run build.ps1 and test the portable package on a clean Windows computer.
12. Check Task Manager idle CPU, memory, and animations on your own machine.
    Native Windows performance has not been benchmarked.
