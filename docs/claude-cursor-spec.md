# Spec: Claude's own cursor + kill switch

## Goal
The user keeps their mouse and keyboard focus on their screen while Claude works on
another screen of the same PC. Claude gets a visible cursor of its own, and the user
can pause all of Claude's control instantly.

## Behaviour

### Input routing (`mode` on input tools: `auto` default, `background`, `real`)
| Action | Background route (cursor untouched) | Fallback ("borrow") |
|---|---|---|
| click / double / right | 1. UI Automation pattern on the element at the point (Invoke, Toggle, SelectionItem, ExpandCollapse) — left single click only. 2. Window messages (WM_*BUTTON*) posted to the deepest window under the point | Real cursor via SendInput, then the cursor is put back |
| ui_click | UIA pattern on the found element | Real cursor at its centre |
| scroll | WM_MOUSEWHEEL posted to the window under the point | Real wheel, cursor put back |
| type_text / press_key | WM_CHAR / WM_KEYDOWN posted to the focused control of Claude's target window | Briefly focus target, SendInput, give focus back |
| hotkey, drag | — (apps read real modifier/button state) | Always borrow |

- `auto` borrows automatically when the background route is impossible or fails
  detectably (no window, PostMessage rejected by UIPI, no UIA pattern and no message
  target). The result string always says which route ran, so Claude can retry with
  `mode="real"` if a screenshot shows nothing happened.
- Borrowing waits (≤1 s) while the user holds a mouse button, so it never breaks the
  user's own drag, and restores the cursor position / foreground window afterwards.
- **Claude's target window**: the last window Claude clicked, focused or launched.
  Keyboard tools act on it (or on `window=` if given). `focus_window` raises it
  without activating it, so the user's focus is not stolen.
- `screenshot(monitor="active")` follows Claude's target window, not the user's.

### Claude cursor overlay
- Small orange arrow labelled "Claude", topmost, click-through, never activatable,
  shown at Claude's last action point, glides between points, hides after 15 s idle.
- Excluded from screen capture (`WDA_EXCLUDEFROMCAPTURE`), so it is never in
  Claude's own screenshots.
- Grey while paused.

### Kill switch
- **Ctrl+Alt+K** toggles; clicking the tray icon toggles. Tray icon green = active,
  red = paused; tooltip shows the state.
- Paused → every tool except `control_status` refuses with a "PAUSED by the user"
  message. No tool can un-pause. The state survives server restarts and is shared by
  all server instances (state file in `%LOCALAPPDATA%\windows-control\`).
- Pausing while Claude is borrowing the real cursor puts the cursor back first.
- The old emergency stop (pointer in the top-left corner) still works, now checked
  explicitly so it also covers background actions.

## Out of scope
- A second hardware pointer (Windows has one cursor per session).
- Elevated (admin) windows: Windows blocks input from a normal process to them
  (UIPI), for messages and SendInput alike — unchanged from today.
- Defending against a model that edits the state file through its own shell. The kill
  switch stops runaway tool use; it is not a sandbox.

## Tests
- Unit: lparam packing, wheel wparam, route decision, kill-switch state/toggle/
  persistence, guard refuses when paused.
- Live: background click + typing into a test window and Notepad with the real cursor
  verified unmoved; borrow restores cursor and focus; hotkey toggles; overlay is absent
  from an mss capture.
