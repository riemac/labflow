"""Race-free zero-CPU Linux inotify interrupt blocker (`labflow-a2a wait-irq`)."""

from __future__ import annotations

import ctypes
import json
import os
import select
import signal
import sys
import time
import urllib.parse
from typing import Any

from .config import AGENTS_CONFIG, atomic_write_json, session_dir_for, utc_now_iso
from .mcp_server import http_json
from .sessions import detect_self_session_id, list_antigravity_sessions, list_codex_sessions

IN_CLOEXEC = 0x00080000
IN_CLOSE_WRITE = 0x00000008
IN_MOVED_TO = 0x00000080
IN_CREATE = 0x00000100


TERMINAL_TASK_STATES = {"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED"}


def normalize_task_ids(task_id: str = "", task_ids: list[str] | None = None) -> list[str]:
    """Flatten repeatable or comma-separated `--task` values into a deduplicated ordered list."""
    raw_items: list[str] = []
    if task_id:
        raw_items.append(task_id)
    if task_ids:
        raw_items.extend(task_ids)
    out: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        for part in str(item).split(","):
            tid = part.strip()
            if tid and tid not in seen:
                seen.add(tid)
                out.append(tid)
    return out


def run_wait_irq(
    agent: str,
    session_spec: str,
    timeout_sec: float,
    task_id: str = "",
    task_ids: list[str] | None = None,
) -> int:
    """Block with 0% CPU via Linux inotify until an inbound A2A task arrives or any tracked task completes."""
    tracked_ids = normalize_task_ids(task_id=task_id, task_ids=task_ids)

    if session_spec in ("auto", ""):
        sid = detect_self_session_id(agent)
        if not sid:
            print("Error: could not auto-detect active session_id; pass --session <id|title>", file=sys.stderr)
            return 1
    else:
        sessions = (
            list_antigravity_sessions(query=session_spec, limit=5)
            if agent == "antigravity"
            else list_codex_sessions(query=session_spec, limit=5)
        )
        sid = sessions[0]["session_id"] if sessions else session_spec

    sdir = session_dir_for(agent, sid)
    armed_file = sdir / "armed.json"
    control_url = AGENTS_CONFIG["antigravity"]["url"]

    def fetch_pending() -> list[dict[str, Any]]:
        qs = urllib.parse.urlencode({"agent": agent, "session_id": sid})
        return http_json("GET", f"{control_url}/internal/inbox?{qs}", timeout=5.0).get("inbox", [])

    def fetch_tracked_task() -> tuple[dict[str, Any], list[str]] | None:
        for tid in tracked_ids:
            try:
                t = http_json("GET", f"{control_url}/tasks/{urllib.parse.quote(tid)}", timeout=5.0)
                state = (t.get("status") or {}).get("state", "")
                meta = t.get("metadata") or {}
                if state in TERMINAL_TASK_STATES or meta.get("turnCompletedWithoutReply"):
                    remaining = [x for x in tracked_ids if x != tid]
                    return t, remaining
            except Exception:
                continue
        return None

    # Arm inotify BEFORE checking pending inbox so no arrival can slip through the window.
    inotify_fd = -1
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        inotify_fd = libc.inotify_init1(IN_CLOEXEC)
        if inotify_fd >= 0:
            libc.inotify_add_watch(
                inotify_fd,
                str(sdir).encode("utf-8"),
                ctypes.c_uint32(IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE),
            )

    atomic_write_json(
        armed_file,
        {
            "pid": os.getpid(),
            "session_id": sid,
            "task_id": tracked_ids[0] if tracked_ids else "",
            "task_ids": tracked_ids,
            "armed_at": utc_now_iso(),
        },
    )

    def _cleanup(*_args: Any) -> None:
        armed_file.unlink(missing_ok=True)
        if inotify_fd >= 0:
            try:
                os.close(inotify_fd)
            except OSError:
                pass

    signal.signal(signal.SIGINT, lambda _s, _f: (_cleanup(), sys.exit(130)))
    signal.signal(signal.SIGTERM, lambda _s, _f: (_cleanup(), sys.exit(143)))

    def _emit_task_done(done_task: dict[str, Any], remaining: list[str]) -> int:
        payload: dict[str, Any] = {
            "event": "task_done",
            "agent": agent,
            "session_id": sid,
            "task": done_task,
        }
        if remaining:
            payload["remaining_task_ids"] = remaining
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    try:
        done_pair = fetch_tracked_task()
        if done_pair is not None:
            return _emit_task_done(*done_pair)
        pending = fetch_pending()
        if pending:
            print(json.dumps({"event": "inbound_task", "agent": agent, "session_id": sid, "inbox": pending}, ensure_ascii=False, indent=2))
            return 0

        deadline = (time.time() + timeout_sec) if timeout_sec > 0 else None
        while True:
            wait_s = None if deadline is None else max(0.0, deadline - time.time())
            if wait_s is not None and wait_s <= 0:
                print(json.dumps({"event": "timeout", "agent": agent, "session_id": sid, "task_ids": tracked_ids}, ensure_ascii=False))
                return 0

            if inotify_fd >= 0:
                rlist, _, _ = select.select([inotify_fd], [], [], wait_s)
                if rlist:
                    try:
                        os.read(inotify_fd, 4096)
                    except OSError:
                        pass
            else:
                time.sleep(min(1.0, wait_s if wait_s is not None else 1.0))

            done_pair = fetch_tracked_task()
            if done_pair is not None:
                return _emit_task_done(*done_pair)
            pending = fetch_pending()
            if pending:
                print(json.dumps({"event": "inbound_task", "agent": agent, "session_id": sid, "inbox": pending}, ensure_ascii=False, indent=2))
                return 0
    finally:
        _cleanup()
