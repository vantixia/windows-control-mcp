# windows-control — Windows desktop controller MCP

Lets Claude Code drive this Windows PC the way a person does: see the screen,
move/click/drag/scroll, type, use hotkeys, click UI elements by name, manage
windows, and open/close programs without overloading the hardware.

## Install (Windows 10/11)
Requires Python 3.14 and the [Claude Code](https://claude.com/claude-code) CLI.
```powershell
git clone https://github.com/vantixia/windows-control-mcp
cd windows-control-mcp
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
`setup.ps1` builds a virtualenv, installs `requirements.txt`, runs the tests and
registers the server with `claude mcp add windows-control --scope user`.
Restart Claude Code and run `/mcp` to confirm it is connected.

**Warning:** this server can see your screen and control your mouse and keyboard.
Read the safety section below and know the kill switch (Ctrl+Alt+K) before use.

Registered (user scope) as `windows-control`. Restart Claude Code, then just ask, e.g.
"open Spotify and play my liked songs" or "snap VS Code left and Chrome right".

## Kill switch
Press **Ctrl+Alt+K** (or click the tray icon: green = active, red = paused) to pause
all of Claude's control instantly; press again to resume. While paused every tool
refuses, and there is no tool Claude can use to un-pause. The state survives
restarts and is shared by all Claude sessions
(`%LOCALAPPDATA%\windows-control\control-state.json`).

Emergency stop (still works): slam the mouse into the **top-left corner** of the
main screen.

## Claude's own cursor
You keep your mouse and keyboard focus; Claude works beside you. Input tools run
in the background by default (`mode="auto"`), and an orange **Claude** arrow shows
where Claude is acting. That arrow is click-through and hidden from screenshots.
Design: `docs/claude-cursor-spec.md`.

| Route | Used for | Your cursor/focus |
|---|---|---|
| UI Automation | buttons, links, checkboxes, list items; text in Chrome/Edge/Electron fields | untouched |
| Window messages | clicks, scrolling, typing in classic Win32 apps | untouched |
| Borrow | hotkeys, drags, Enter in Chromium, apps that ignore the above | taken for a moment, then put back |

`mode="real"` forces the real cursor; `mode="background"` never touches it.
Known limits: Tk and some games/UWP surfaces ignore background input (auto mode
borrows), and in Chromium text is appended at the end of the clicked field.

## Tools (24)
| Area | Tools |
|---|---|
| Mouse | `mouse_click` `mouse_move` `mouse_drag` `mouse_scroll` `mouse_position` |
| Keyboard | `type_text` (any Unicode) `press_key` `hotkey` |
| Vision | `screenshot` (grid labelled in real coords, per-monitor/window/region) `find_on_screen` (OpenCV) `pixel_color` |
| UI Automation | `ui_find` `ui_click` — click "Save", "OK", menu items by name |
| Windows | `list_windows` `focus_window` `window_action` (min/max/restore/close/move/resize/snap) |
| Programs | `launch_program` `close_program` `list_running_apps` `system_status` `reclaim_memory` `wait` |
| Gated | `privileged_action` — downloads/installs, only after you click **Yes** |
| Status | `control_status` — active/paused, Claude's target window (works while paused) |

## Safety model
* **No downloads/installs without you.** Install/download commands (winget,
  choco, pip, npm/npx, msiexec, curl/wget/iwr, git clone, ...), installer files
  (`*.msi`, `*setup*.exe`), direct-download URLs, the Store, and
  Download/Install buttons are blocked in `launch_program`, `type_text` and
  `ui_click`. The only way through is `privileged_action`, which pops a native
  Windows Yes/No dialog (default **No**, auto-No after 2 min). While it is open
  all input tools are locked, so Claude can't click Yes itself. This works even
  with Claude Code's bypass-permissions mode on.
* **Hardware protection.** Before launching, RAM/CPU are checked in two tiers:
  heavy apps (browsers, IDEs, Office, unknown) need ≥1500 MB free and ≤88% RAM;
  light apps (Notepad, Calculator, Explorer, Settings, URLs) only need ≥600 MB
  and ≤95%. Under pressure Claude closes background windows **it opened itself**
  (never yours), or refuses and lists the biggest memory users.
* **Never kills** system processes (lsass, csrss, explorer, svchost, dwm, ...) or
  Claude/the terminal hosting it. Force-closing an app also needs your Yes.
* **Audit trail**: every action goes to `actions.log`.

### Known limit
Pixel clicks (`mouse_click` at coordinates) can't be inspected for meaning, so a
determined click on a website's "Download" link isn't technically preventable;
the server instructions forbid it, and downloads still can't be *run/installed*
without the dialog. Check `actions.log` if in doubt.

## Tuning (env vars in the MCP config)
`WINCTL_MIN_FREE_MB` `WINCTL_MAX_MEM_PERCENT` `WINCTL_HARD_MIN_FREE_MB`
`WINCTL_HARD_MAX_MEM_PERCENT` `WINCTL_MAX_CPU_PERCENT` `WINCTL_MAX_APPS`
`WINCTL_SHOT_MAX_WIDTH`

## Dev
```
.venv\Scripts\python -m pytest -q        # 78 policy/routing/kill-switch tests
claude mcp remove windows-control --scope user    # uninstall
```

## License
MIT. See `LICENSE`.
