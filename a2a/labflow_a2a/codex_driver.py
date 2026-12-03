"""Codex Desktop app-server driver (hot/cold/new/active state machine with steer/interrupt)."""

from __future__ import annotations

import atexit
import json
import os
import pathlib
import select
import subprocess
import sys
import threading
import time
import tomllib
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import build_codex_env, find_codex_binary

# Inline full natural prose up to 12k chars directly in the Codex chat bubble so humans
# see clean cross-agent dialogue and Codex avoids an extra `a2a_inbox` round-trip.
INLINE_BODY_LIMIT = 12000
TURN_TIMEOUT_SEC = float(os.environ.get("LABFLOW_A2A_TURN_TIMEOUT_SEC", "28800"))
IDLE_KEEPALIVE_SEC = float(os.environ.get("LABFLOW_A2A_CODEX_IDLE_KEEPALIVE_SEC", "1800"))
DEFAULT_APPROVAL_POLICY = os.environ.get("LABFLOW_A2A_CODEX_APPROVAL_POLICY", "never")
DEFAULT_SANDBOX_MODE = os.environ.get("LABFLOW_A2A_CODEX_SANDBOX", "danger-full-access")
DEFAULT_SERVICE_TIER = os.environ.get("LABFLOW_A2A_CODEX_SERVICE_TIER", "default").strip()
VALID_DELIVERY_MODES = {"steer", "interrupt"}


def _resolve_service_tier(service_tier: str) -> str:
    """Resolve effective Codex `serviceTier` ('default' standard by default; 'inherit' defers to host config)."""
    raw = (service_tier or DEFAULT_SERVICE_TIER).strip()
    if raw.lower() in ("", "inherit", "auto"):
        return ""
    return raw


def read_codex_desktop_followup_mode() -> str:
    """Read `[desktop].followUpQueueMode` from `~/.codex/config.toml` (read-only)."""
    cfg_path = pathlib.Path.home() / ".codex" / "config.toml"
    try:
        data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        desktop = data.get("desktop")
        if isinstance(desktop, dict):
            return str(desktop.get("followUpQueueMode") or "").strip().lower()
    except Exception:
        pass
    return ""


def _sandbox_mode_to_turn_policy(sandbox: str) -> dict[str, Any] | None:
    mode = (sandbox or "").strip().lower()
    if mode == "danger-full-access":
        return {"type": "dangerFullAccess"}
    if mode == "workspace-write":
        return {"type": "workspaceWrite"}
    if mode == "read-only":
        return {"type": "readOnly"}
    return None


def _log(msg: str) -> None:
    print(f"[labflow-a2a:codex] {msg}", file=sys.stderr, flush=True)


class _FdLineReader:
    """Non-buffering fd line reader safe to pair with `select.select` (avoids TextIOWrapper starvation)."""

    def __init__(self, stream: Any) -> None:
        self._fd = stream.fileno()
        self._buf = bytearray()
        self._eof = False

    def readline(self, timeout_s: float) -> str | None:
        """Return next line (str), '' on EOF, or None on timeout."""
        deadline = time.time() + max(0.0, timeout_s)
        while True:
            nl = self._buf.find(b"\n")
            if nl >= 0:
                raw = bytes(self._buf[: nl + 1])
                del self._buf[: nl + 1]
                return raw.decode("utf-8", errors="replace")
            if self._eof:
                if self._buf:
                    raw = bytes(self._buf)
                    self._buf.clear()
                    return raw.decode("utf-8", errors="replace")
                return ""
            rem = deadline - time.time()
            if rem <= 0:
                return None
            rlist, _, _ = select.select([self._fd], [], [], rem)
            if not rlist:
                return None
            chunk = os.read(self._fd, 65536)
            if not chunk:
                self._eof = True
            else:
                self._buf.extend(chunk)


@dataclass
class _ActiveTurn:
    """Live `codex app-server --stdio` handle for a daemon-driven Codex turn."""

    thread_id: str
    proc: subprocess.Popen[str]
    stdin_lock: threading.Lock = field(default_factory=threading.Lock)
    done_event: threading.Event = field(default_factory=threading.Event)
    turn_ready: threading.Event = field(default_factory=threading.Event)
    turn_id: str = ""
    rpc_lock: threading.Lock = field(default_factory=threading.Lock)
    next_rpc_id: int = 100
    pending_rpc: dict[int, tuple[threading.Event, list[dict[str, Any]]]] = field(default_factory=dict)

    def send_rpc_wait(self, method: str, params: dict[str, Any], timeout_s: float = 8.0) -> dict[str, Any]:
        """Send a mid-turn JSON-RPC request on the live app-server pipe and await its response."""
        ev = threading.Event()
        box: list[dict[str, Any]] = []
        with self.rpc_lock:
            req_id = self.next_rpc_id
            self.next_rpc_id += 1
            self.pending_rpc[req_id] = (ev, box)
        try:
            payload = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}) + "\n"
            with self.stdin_lock:
                if not self.proc.stdin or self.proc.poll() is not None:
                    raise RuntimeError("app-server process is no longer running")
                self.proc.stdin.write(payload)
                self.proc.stdin.flush()
            if not ev.wait(timeout=timeout_s):
                raise TimeoutError(f"Timed out waiting for {method} response (id={req_id})")
            if not box:
                raise RuntimeError(f"Empty response for {method} (id={req_id})")
            return box[0]
        finally:
            with self.rpc_lock:
                self.pending_rpc.pop(req_id, None)

    def resolve_rpc(self, obj: dict[str, Any]) -> bool:
        """Dispatch a JSON-RPC response to a waiting mid-turn caller if its id is tracked."""
        rid = obj.get("id")
        if not isinstance(rid, int):
            return False
        with self.rpc_lock:
            entry = self.pending_rpc.get(rid)
        if entry is None:
            return False
        ev, box = entry
        box.append(obj)
        ev.set()
        return True

    def fail_all_pending(self, reason: str) -> None:
        with self.rpc_lock:
            items = list(self.pending_rpc.items())
            self.pending_rpc.clear()
        for _rid, (ev, box) in items:
            box.append({"error": {"code": -32000, "message": reason}})
            ev.set()


_ACTIVE_LOCK = threading.Lock()
_ACTIVE_DRIVERS: dict[str, _ActiveTurn] = {}
_IDLE_DRIVERS: dict[str, tuple[subprocess.Popen[str], float, int, threading.Timer | None]] = {}


def _terminate_proc(proc: subprocess.Popen[str]) -> None:
    try:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=3)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _finish_active_driver(
    thread_id: str,
    active: _ActiveTurn,
    *,
    keep_alive: bool,
    next_rpc_id: int,
) -> None:
    """Atomically transition an active driver either into `_IDLE_DRIVERS` or to shutdown."""
    proc = active.proc
    old_victim: subprocess.Popen[str] | None = None
    timer: threading.Timer | None = None
    parked = False

    if keep_alive and IDLE_KEEPALIVE_SEC > 0 and proc.poll() is None:
        expires_at = time.time() + IDLE_KEEPALIVE_SEC

        def _expire() -> None:
            victim: subprocess.Popen[str] | None = None
            with _ACTIVE_LOCK:
                entry = _IDLE_DRIVERS.get(thread_id)
                if entry is not None and entry[0] is proc:
                    _IDLE_DRIVERS.pop(thread_id, None)
                    victim = proc
            if victim is not None:
                _log(f"idle keepalive expired thread={thread_id[:8]}; releasing app-server")
                _terminate_proc(victim)

        timer = threading.Timer(IDLE_KEEPALIVE_SEC, _expire)
        timer.daemon = True
        with _ACTIVE_LOCK:
            if _ACTIVE_DRIVERS.get(thread_id) is active:
                _ACTIVE_DRIVERS.pop(thread_id, None)
            prev = _IDLE_DRIVERS.pop(thread_id, None)
            if prev is not None:
                if prev[3] is not None:
                    prev[3].cancel()
                if prev[0] is not proc:
                    old_victim = prev[0]
            _IDLE_DRIVERS[thread_id] = (proc, expires_at, next_rpc_id, timer)
            parked = True
    else:
        with _ACTIVE_LOCK:
            if _ACTIVE_DRIVERS.get(thread_id) is active:
                _ACTIVE_DRIVERS.pop(thread_id, None)

    active.fail_all_pending("active turn ended")
    active.done_event.set()

    if parked and timer is not None:
        timer.start()
        _log(f"parked idle app-server thread={thread_id[:8]} keepalive={IDLE_KEEPALIVE_SEC:.0f}s")
    else:
        _terminate_proc(proc)
    if old_victim is not None:
        _terminate_proc(old_victim)


def _pop_idle_driver(thread_id: str) -> tuple[subprocess.Popen[str], int] | None:
    """Claim and return a live idle app-server for `thread_id`, if present and unexpired."""
    victim: subprocess.Popen[str] | None = None
    with _ACTIVE_LOCK:
        entry = _IDLE_DRIVERS.pop(thread_id, None)
    if entry is None:
        return None
    proc, expires_at, next_rpc_id, timer = entry
    if timer is not None:
        timer.cancel()
    if proc.poll() is not None or time.time() >= expires_at:
        victim = proc
        _terminate_proc(victim)
        return None
    return proc, next_rpc_id


def _shutdown_all_idle_drivers() -> None:
    with _ACTIVE_LOCK:
        entries = list(_IDLE_DRIVERS.values())
        _IDLE_DRIVERS.clear()
    for proc, _exp, _rid, timer in entries:
        if timer is not None:
            timer.cancel()
        _terminate_proc(proc)


atexit.register(_shutdown_all_idle_drivers)


def _register_active_driver(thread_id: str, proc: subprocess.Popen[str]) -> _ActiveTurn:
    active = _ActiveTurn(thread_id=thread_id, proc=proc)
    with _ACTIVE_LOCK:
        _ACTIVE_DRIVERS[thread_id] = active
    return active


def _get_active_driver(thread_id: str) -> _ActiveTurn | None:
    with _ACTIVE_LOCK:
        return _ACTIVE_DRIVERS.get(thread_id)


def _release_active_driver(thread_id: str, active: _ActiveTurn) -> None:
    active.done_event.set()
    active.fail_all_pending("active turn ended")
    with _ACTIVE_LOCK:
        if _ACTIVE_DRIVERS.get(thread_id) is active:
            _ACTIVE_DRIVERS.pop(thread_id, None)


def format_attachments_block(attachments: list[dict[str, str]] | None) -> str:
    """Render local file attachments cleanly so the peer agent can inspect them directly."""
    if not attachments:
        return ""
    lines = ["[附件 / Local Attachments]"]
    for item in attachments:
        loc = item.get("path") or item.get("uri") or ""
        mime = item.get("mimeType") or ""
        if loc:
            lines.append(f"- {loc} ({mime})" if mime else f"- {loc}")
    return "\n".join(lines) if len(lines) > 1 else ""


def format_natural_inbound_message(
    text: str,
    sender: str,
    task_id: str,
    session_id: str,
    attachments: list[dict[str, str]] | None = None,
) -> str:
    """Format an inbound A2A message with natural prose first and a minimal reply footer."""
    body = text.strip()
    att_block = format_attachments_block(attachments)
    if len(body) <= INLINE_BODY_LIMIT:
        footer = (
            f"(via A2A from {sender} · 处理完成后请调用 `a2a_reply(task_id='{task_id}', text=..., attachments=[...])` 回传结果)"
        )
        parts = [p for p in (body, att_block) if p]
        return "\n\n".join(parts) + f"\n\n---\n{footer}"

    preview = body[:1000].rstrip() + "\n...(正文较长已截断)..."
    footer = (
        f"(via A2A from {sender} · 完整正文请调用 `a2a_inbox(session='{session_id}')` 读取，"
        f"完成后请调用 `a2a_reply(task_id='{task_id}', text=..., attachments=[...])` 回传结果)"
    )
    parts = [p for p in (preview, att_block) if p]
    return "\n\n".join(parts) + f"\n\n---\n{footer}"


def format_reply_push_message(
    reply_text: str,
    responder: str,
    task_id: str,
    attachments: list[dict[str, str]] | None = None,
) -> str:
    """Format a live-pushed peer reply so Codex receives it directly without triggering a reply loop."""
    body = reply_text.strip()
    att_block = format_attachments_block(attachments)
    if len(body) <= INLINE_BODY_LIMIT:
        footer = (
            f"(via A2A reply from {responder} for task {task_id[:8]} · "
            "这是对方对你此前发出消息的直接回复，已实时送达，无需再次调用 `a2a_reply`)"
        )
        parts = [p for p in (body, att_block) if p]
        return "\n\n".join(parts) + f"\n\n---\n{footer}"

    preview = body[:1000].rstrip() + "\n...(回复正文较长已截断)..."
    footer = (
        f"(via A2A reply from {responder} for task {task_id[:8]} · "
        f"完整回复可调用 `a2a_get_task(agent='{responder}', task_id='{task_id}')` 读取；"
        "这是对方对你此前发出消息的直接回复，无需再次调用 `a2a_reply`)"
    )
    parts = [p for p in (preview, att_block) if p]
    return "\n\n".join(parts) + f"\n\n---\n{footer}"


def start_codex_app_server() -> tuple[subprocess.Popen[str], Any, Any]:
    """Spawn `codex app-server --stdio` with Codex Desktop identity and return (proc, send_rpc, wait_id)."""
    app_bin = find_codex_binary(prefer_desktop=True)
    proc = subprocess.Popen(
        [app_bin, "app-server", "--stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=build_codex_env(app_bin),
    )
    assert proc.stdin and proc.stdout

    def send_rpc(msg: dict[str, Any]) -> None:
        assert proc.stdin
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    reader = _FdLineReader(proc.stdout)
    setattr(proc, "_fd_reader", reader)

    def wait_id(target_id: int, timeout_s: float = 15.0) -> dict[str, Any]:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            line = reader.readline(max(0.05, deadline - time.time()))
            if line is None:
                break
            if not line:
                raise RuntimeError("EOF from app-server")
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get("id") == target_id:
                return obj
        raise TimeoutError(f"Timed out waiting for app-server rpc id={target_id}")

    send_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"clientInfo": {"name": "Codex Desktop", "version": "26.1120.41243"}},
    })
    init_resp = wait_id(1)
    if "error" in init_resp:
        proc.terminate()
        raise RuntimeError(str(init_resp["error"]))
    send_rpc({"jsonrpc": "2.0", "method": "initialized"})
    return proc, send_rpc, wait_id


def drive_app_server_turn_async(
    proc: subprocess.Popen[str],
    thread_id: str,
    prompt: str,
    model: str = "",
    effort: str = "",
    service_tier: str = "",
    approval_policy: str = "",
    sandbox: str = "",
    on_turn_end: Callable[[str, str], None] | None = None,
    start_rpc_id: int = 3,
) -> None:
    """Drive `turn/start` to `turn/completed` in a daemon thread with mid-turn steer/interrupt support."""
    eff_approval = approval_policy or DEFAULT_APPROVAL_POLICY
    eff_sandbox = sandbox or DEFAULT_SANDBOX_MODE
    eff_tier = _resolve_service_tier(service_tier)
    active = _register_active_driver(thread_id, proc)
    active.next_rpc_id = max(active.next_rpc_id, start_rpc_id + 100)

    def _worker() -> None:
        outcome = "completed"
        detail = ""
        completed = False
        try:
            assert proc.stdin and proc.stdout
            turn_params: dict[str, Any] = {
                "threadId": thread_id,
                "input": [{"type": "text", "text": prompt}],
            }
            if model:
                turn_params["model"] = model
            if effort:
                turn_params["effort"] = effort
            if eff_tier:
                turn_params["serviceTier"] = eff_tier
            if eff_approval:
                turn_params["approvalPolicy"] = eff_approval
            sb_policy = _sandbox_mode_to_turn_policy(eff_sandbox)
            if sb_policy:
                turn_params["sandboxPolicy"] = sb_policy

            with active.stdin_lock:
                proc.stdin.write(
                    json.dumps({
                        "jsonrpc": "2.0",
                        "id": start_rpc_id,
                        "method": "turn/start",
                        "params": turn_params,
                    })
                    + "\n"
                )
                proc.stdin.flush()
            _log(
                f"turn/start thread={thread_id[:8]} rpc_id={start_rpc_id} model={model or 'default'} "
                f"effort={effort or 'default'} tier={eff_tier or 'inherit'} "
                f"approval={eff_approval} sandbox={eff_sandbox}"
            )
            reader: _FdLineReader = getattr(proc, "_fd_reader", None) or _FdLineReader(proc.stdout)
            setattr(proc, "_fd_reader", reader)
            deadline = time.time() + TURN_TIMEOUT_SEC
            while time.time() < deadline:
                line = reader.readline(max(0.2, min(5.0, deadline - time.time())))
                if line is None:
                    if proc.poll() is not None:
                        outcome = "failed"
                        detail = f"app-server exited early with rc={proc.returncode}"
                        break
                    continue
                if not line:
                    outcome = "failed"
                    detail = "EOF from app-server before turn/completed"
                    break
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if "method" not in obj and active.resolve_rpc(obj):
                    continue
                if obj.get("id") == start_rpc_id:
                    if "error" in obj:
                        outcome = "failed"
                        detail = f"turn/start RPC error: {obj['error']}"
                        _log(f"thread={thread_id[:8]} {detail}")
                        break
                    tid_from_resp = str(((obj.get("result") or {}).get("turn") or {}).get("id") or "")
                    if tid_from_resp:
                        active.turn_id = tid_from_resp
                        active.turn_ready.set()
                        _log(f"turn/started thread={thread_id[:8]} turn={active.turn_id[:8]}")
                    continue
                method = str(obj.get("method") or "")
                if method == "turn/started":
                    params = obj.get("params") or {}
                    if str(params.get("threadId") or "") == thread_id and not active.turn_id:
                        tid_notif = str((params.get("turn") or {}).get("id") or "")
                        if tid_notif:
                            active.turn_id = tid_notif
                            active.turn_ready.set()
                            _log(f"turn/started(notif) thread={thread_id[:8]} turn={active.turn_id[:8]}")
                    continue
                if method == "turn/completed":
                    params = obj.get("params") or {}
                    notif_thread_id = str(params.get("threadId") or "")
                    turn_obj = params.get("turn") or {}
                    notif_turn_id = str(turn_obj.get("id") or "")
                    # Codex app-server multiplexes subagent turn/completed notifications on the
                    # same stdio stream; ignore any notification not matching our parent thread/turn.
                    if notif_thread_id and notif_thread_id != thread_id:
                        _log(
                            f"ignoring subagent turn/completed thread={notif_thread_id[:8]} "
                            f"(waiting on parent={thread_id[:8]})"
                        )
                        continue
                    if active.turn_id and notif_turn_id and notif_turn_id != active.turn_id:
                        _log(
                            f"ignoring non-matching turn/completed turn={notif_turn_id[:8]} "
                            f"(waiting on turn={active.turn_id[:8]})"
                        )
                        continue
                    status = str(turn_obj.get("status") or "completed")
                    err = turn_obj.get("error")
                    outcome = status
                    detail = json.dumps(err, ensure_ascii=False) if err else ""
                    _log(f"turn/completed thread={thread_id[:8]} turn={notif_turn_id[:8]} status={status} {detail[:240]}")
                    completed = True
                    break
                if "requestApproval" in method or method.endswith("Approval"):
                    _log(
                        f"WARNING thread={thread_id[:8]} received interactive approval request "
                        f"method={method} id={obj.get('id')} (approvalPolicy={eff_approval})"
                    )
            if not completed and outcome == "completed":
                outcome = "timeout"
                detail = f"turn exceeded TURN_TIMEOUT_SEC={TURN_TIMEOUT_SEC}s"
                _log(f"thread={thread_id[:8]} {detail}")
        except Exception as exc:
            outcome = "failed"
            detail = f"driver exception: {exc}"
            _log(f"thread={thread_id[:8]} {detail}")
        finally:
            keep_alive = completed and outcome == "completed"
            _finish_active_driver(
                thread_id,
                active,
                keep_alive=keep_alive,
                next_rpc_id=max(active.next_rpc_id + 1, start_rpc_id + 10),
            )
            if on_turn_end is not None:
                try:
                    on_turn_end(outcome, detail)
                except Exception as cb_exc:
                    _log(f"on_turn_end callback error: {cb_exc}")

    threading.Thread(target=_worker, daemon=True).start()


def create_new_codex_session(
    cwd: str = "",
    model: str = "",
    service_tier: str = "",
    title: str = "",
    approval_policy: str = "",
    sandbox: str = "",
) -> tuple[str, subprocess.Popen[str]]:
    """Create a fresh Codex Desktop-compatible thread via `app-server --stdio`."""
    work_dir = os.path.realpath(cwd) if cwd else str(pathlib.Path.home())
    os.makedirs(work_dir, exist_ok=True)
    proc, send_rpc, wait_id = start_codex_app_server()
    eff_approval = approval_policy or DEFAULT_APPROVAL_POLICY
    eff_sandbox = sandbox or DEFAULT_SANDBOX_MODE
    eff_tier = _resolve_service_tier(service_tier)
    try:
        start_params: dict[str, Any] = {"cwd": work_dir}
        if model:
            start_params["model"] = model
        if eff_tier:
            start_params["serviceTier"] = eff_tier
        if eff_approval:
            start_params["approvalPolicy"] = eff_approval
        if eff_sandbox:
            start_params["sandbox"] = eff_sandbox
        send_rpc({"jsonrpc": "2.0", "id": 2, "method": "thread/start", "params": start_params})
        resp = wait_id(2)
        if "error" in resp:
            raise RuntimeError(str(resp["error"]))
        tid = resp.get("result", {}).get("thread", {}).get("id")
        if not tid:
            raise RuntimeError(f"No thread.id returned: {resp}")
        if title:
            try:
                send_rpc({"jsonrpc": "2.0", "id": 21, "method": "thread/name/set", "params": {"threadId": str(tid), "name": title}})
                wait_id(21, timeout_s=5.0)
            except Exception:
                pass
        return str(tid), proc
    except Exception:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            proc.kill()
        raise


def _deliver_prompt_to_codex(
    session_id: str,
    prompt: str,
    session_meta: dict[str, Any] | None = None,
    model: str = "",
    effort: str = "",
    service_tier: str = "",
    approval_policy: str = "",
    sandbox: str = "",
    delivery_mode: str = "steer",
    on_turn_end: Callable[[str, str], None] | None = None,
) -> str:
    """Deliver a formatted prompt to a new, active-daemon (steer/interrupt), cold, or hot GUI Codex session."""
    eff_approval = approval_policy or DEFAULT_APPROVAL_POLICY
    eff_sandbox = sandbox or DEFAULT_SANDBOX_MODE
    eff_tier = _resolve_service_tier(service_tier)
    mode = (delivery_mode or "steer").strip().lower()
    if mode not in VALID_DELIVERY_MODES:
        mode = "steer"

    new_proc: subprocess.Popen[str] | None = (session_meta or {}).pop("_new_proc", None)
    if new_proc is not None:
        drive_app_server_turn_async(
            new_proc,
            session_id,
            prompt,
            model=model,
            effort=effort,
            service_tier=service_tier,
            approval_policy=eff_approval,
            sandbox=eff_sandbox,
            on_turn_end=on_turn_end,
        )
        return "codex_new_session_started"

    interrupted_prior = False
    active = _get_active_driver(session_id)
    if active is not None:
        if mode == "steer":
            active.turn_ready.wait(timeout=8.0)
            if active.turn_id and not active.done_event.is_set():
                try:
                    resp = active.send_rpc_wait(
                        "turn/steer",
                        {
                            "threadId": session_id,
                            "expectedTurnId": active.turn_id,
                            "input": [{"type": "text", "text": prompt}],
                        },
                        timeout_s=8.0,
                    )
                    if "error" not in resp:
                        _log(f"turn/steer delivered thread={session_id[:8]} turn={active.turn_id[:8]}")
                        return "codex_active_turn_steered"
                    _log(f"turn/steer RPC rejected for {session_id[:8]}: {resp['error']}; waiting to resume")
                except Exception as exc:
                    _log(f"turn/steer failed for {session_id[:8]}: {exc}; waiting to resume")
            active.done_event.wait(timeout=15.0)
        elif mode == "interrupt":
            active.turn_ready.wait(timeout=5.0)
            if active.turn_id and not active.done_event.is_set():
                try:
                    resp = active.send_rpc_wait(
                        "turn/interrupt",
                        {"threadId": session_id, "turnId": active.turn_id},
                        timeout_s=8.0,
                    )
                    if "error" not in resp:
                        interrupted_prior = True
                        _log(f"turn/interrupt accepted thread={session_id[:8]} turn={active.turn_id[:8]}")
                    else:
                        _log(f"turn/interrupt RPC error for {session_id[:8]}: {resp['error']}")
                except Exception as exc:
                    _log(f"turn/interrupt exception for {session_id[:8]}: {exc}")
            active.done_event.wait(timeout=20.0)

    idle = _pop_idle_driver(session_id)
    if idle is not None:
        idle_proc, next_rpc_id = idle
        drive_app_server_turn_async(
            idle_proc,
            session_id,
            prompt,
            model=model,
            effort=effort,
            service_tier=service_tier,
            approval_policy=eff_approval,
            sandbox=eff_sandbox,
            on_turn_end=on_turn_end,
            start_rpc_id=next_rpc_id,
        )
        return "codex_active_turn_interrupted_and_started" if interrupted_prior else "codex_idle_driver_reused"

    # Probe `thread/resume`:
    #   - Succeeds -> thread is COLD; keep `app-server` open for the full turn (and idle keepalive).
    #   - Errors with `already has an active writer` -> thread is HOT in Codex Desktop; fall back to `codex queue`.
    probe_proc: subprocess.Popen[str] | None = None
    try:
        probe_proc, send_rpc, wait_id = start_codex_app_server()
        resume_params: dict[str, Any] = {"threadId": session_id}
        if model:
            resume_params["model"] = model
        if eff_tier:
            resume_params["serviceTier"] = eff_tier
        if eff_approval:
            resume_params["approvalPolicy"] = eff_approval
        if eff_sandbox:
            resume_params["sandbox"] = eff_sandbox
        send_rpc({"jsonrpc": "2.0", "id": 2, "method": "thread/resume", "params": resume_params})
        resume_resp = wait_id(2, timeout_s=12.0)
        if "error" not in resume_resp:
            drive_app_server_turn_async(
                probe_proc,
                session_id,
                prompt,
                model=model,
                effort=effort,
                service_tier=service_tier,
                approval_policy=eff_approval,
                sandbox=eff_sandbox,
                on_turn_end=on_turn_end,
            )
            probe_proc = None
            return "codex_active_turn_interrupted_and_started" if interrupted_prior else "codex_cold_session_resumed"
        probe_proc.terminate()
        probe_proc.wait(timeout=2)
        probe_proc = None
    except Exception as exc:
        _log(f"thread/resume probe failed for {session_id[:8]}: {exc}")
        if probe_proc is not None:
            try:
                probe_proc.terminate()
            except Exception:
                pass

    try:
        codex_cli = find_codex_binary(prefer_desktop=True)
        queue_cmd = [codex_cli, "queue"]
        if mode == "steer":
            queue_cmd.extend(["-c", 'desktop.followUpQueueMode="steer"'])
        queue_cmd.extend(["--thread", session_id, "--message", prompt])
        res = subprocess.run(
            queue_cmd,
            capture_output=True,
            text=True,
            timeout=15,
            env=build_codex_env(codex_cli),
        )
        out = (res.stdout + " " + res.stderr).strip()
        if res.returncode == 0:
            if mode == "interrupt":
                return "codex_hot_gui_queued_interrupt_degraded"
            # Note: `codex queue` starts immediately when the GUI thread is idle,
            # but enqueues in Codex Desktop's follow-up bar when the GUI thread is busy
            # (even if `[desktop].followUpQueueMode = "steer"` is configured).
            return "codex_hot_gui_queued"
        return f"codex_queue_error: {out[:160]}"
    except Exception as e:
        return f"codex_queue_exception: {e}"


def dispatch_to_codex(
    session_id: str,
    session_meta: dict[str, Any],
    task_id: str,
    sender: str,
    text: str,
    attachments: list[dict[str, str]] | None = None,
    model: str = "",
    effort: str = "",
    service_tier: str = "",
    approval_policy: str = "",
    sandbox: str = "",
    delivery_mode: str = "steer",
    on_turn_end: Callable[[str, str], None] | None = None,
) -> str:
    """Deliver an inbound A2A task message to a Codex session (`steer` or `interrupt`)."""
    prompt = format_natural_inbound_message(
        text=text,
        sender=sender,
        task_id=task_id,
        session_id=session_id,
        attachments=attachments,
    )
    return _deliver_prompt_to_codex(
        session_id=session_id,
        prompt=prompt,
        session_meta=session_meta,
        model=model,
        effort=effort,
        service_tier=service_tier,
        approval_policy=approval_policy,
        sandbox=sandbox,
        delivery_mode=delivery_mode,
        on_turn_end=on_turn_end,
    )


def dispatch_reply_to_codex(
    session_id: str,
    task_id: str,
    responder: str,
    reply_text: str,
    attachments: list[dict[str, str]] | None = None,
) -> str:
    """Live-steer a completed `a2a_reply` back into a non-blocking Codex sender session."""
    prompt = format_reply_push_message(
        reply_text=reply_text,
        responder=responder,
        task_id=task_id,
        attachments=attachments,
    )
    return _deliver_prompt_to_codex(
        session_id=session_id,
        prompt=prompt,
        session_meta=None,
        delivery_mode="steer",
        on_turn_end=None,
    )
