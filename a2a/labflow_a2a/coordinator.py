"""Thread-safe A2A 1.0 task store, session resolver, and wakeup dispatcher."""

from __future__ import annotations

import copy
import json
import mimetypes
import os
import pathlib
import subprocess
import threading
import time
import urllib.parse
import uuid
from typing import Any

from .codex_driver import create_new_codex_session, dispatch_reply_to_codex, dispatch_to_codex
from .config import atomic_write_json, check_irq_armed, session_dir_for, state_root, utc_now_iso
from .sessions import resolve_existing_session


def build_file_parts(attachments: list[str] | None) -> list[dict[str, Any]]:
    """Convert local file paths or file:// URIs into A2A 1.0 FilePart dicts."""
    parts: list[dict[str, Any]] = []
    for raw in attachments or []:
        s = str(raw).strip()
        if not s:
            continue
        if s.startswith("file://"):
            uri = s
            local_path = urllib.parse.unquote(urllib.parse.urlparse(s).path)
        elif "://" in s:
            uri = s
            local_path = s
        else:
            local_path = os.path.abspath(os.path.expanduser(s))
            uri = pathlib.Path(local_path).as_uri()
        mime, _ = mimetypes.guess_type(local_path)
        parts.append({
            "file": {
                "uri": uri,
                "mimeType": mime or "application/octet-stream",
                "name": os.path.basename(local_path) or "attachment",
            }
        })
    return parts


def extract_file_parts(parts: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    """Extract normalized attachment descriptors from A2A 1.0 message/artifact parts."""
    out: list[dict[str, str]] = []
    for p in parts or []:
        if not isinstance(p, dict):
            continue
        fobj = p.get("file") if isinstance(p.get("file"), dict) else None
        uri = ""
        mime = ""
        name = ""
        if fobj:
            uri = str(fobj.get("uri") or "")
            mime = str(fobj.get("mimeType") or fobj.get("mediaType") or "")
            name = str(fobj.get("name") or "")
        elif "fileWithUri" in p:
            uri = str(p.get("fileWithUri") or "")
            mime = str(p.get("mediaType") or p.get("mimeType") or "")
            name = str(p.get("name") or "")
        if not uri:
            continue
        local_path = urllib.parse.unquote(urllib.parse.urlparse(uri).path) if uri.startswith("file://") else ""
        out.append({
            "uri": uri,
            "path": local_path,
            "mimeType": mime or (mimetypes.guess_type(local_path or uri)[0] or "application/octet-stream"),
            "name": name or os.path.basename(local_path or uri),
        })
    return out


class TaskCoordinator:
    """Persists A2A 1.0 tasks, dispatches host wakeups, and signals blocking senders on completion."""

    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._tasks_dir = state_root() / "tasks"
        self._tasks_dir.mkdir(parents=True, exist_ok=True)
        self._tasks: dict[str, dict[str, Any]] = {}
        self._blocking_waiters: dict[str, int] = {}
        self._load_existing()

    def _load_existing(self) -> None:
        for p in self._tasks_dir.glob("*.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("id"):
                    self._tasks[data["id"]] = data
            except Exception:
                continue

    def _persist(self, task: dict[str, Any]) -> None:
        atomic_write_json(self._tasks_dir / f"{task['id']}.json", task)

    def _public_task(self, task: dict[str, Any]) -> dict[str, Any]:
        return copy.deepcopy({k: v for k, v in task.items() if not k.startswith("_")})

    def pending_count(self, agent: str, session_id: str) -> int:
        with self._cond:
            return sum(
                1
                for t in self._tasks.values()
                if t.get("_targetAgent") == agent
                and t.get("contextId") == session_id
                and t.get("status", {}).get("state") in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING")
            )

    def resolve_session(
        self,
        agent: str,
        session_spec: str,
        cwd: str = "",
        extra_meta: dict[str, Any] | None = None,
    ) -> tuple[str, dict[str, Any]]:
        spec = (session_spec or "latest").strip()
        if agent == "codex" and spec.lower() == "new":
            meta = extra_meta or {}
            model = str(meta.get("model") or "")
            service_tier = str(meta.get("service_tier") or meta.get("serviceTier") or "")
            title = str(meta.get("title") or "")
            approval_policy = str(meta.get("approval_policy") or meta.get("approvalPolicy") or "")
            sandbox = str(meta.get("sandbox") or "")
            new_id, new_proc = create_new_codex_session(
                cwd=cwd,
                model=model,
                service_tier=service_tier,
                title=title,
                approval_policy=approval_policy,
                sandbox=sandbox,
            )
            return new_id, {
                "session_id": new_id,
                "title": title or "(new session)",
                "cwd": cwd or str(pathlib.Path.home()),
                "_new_proc": new_proc,
            }
        return resolve_existing_session(agent, spec, cwd=cwd)

    def create_and_dispatch(
        self,
        target_agent: str,
        text: str,
        session_spec: str = "",
        cwd: str = "",
        sender: str = "peer",
        message_id: str = "",
        extra_meta: dict[str, Any] | None = None,
        file_parts: list[dict[str, Any]] | None = None,
        blocking: bool = True,
        timeout_sec: float = 90.0,
    ) -> dict[str, Any]:
        session_id, session_meta = self.resolve_session(
            target_agent, session_spec or "latest", cwd=cwd, extra_meta=extra_meta
        )
        task_id = str(uuid.uuid4())
        msg_id = message_id or str(uuid.uuid4())
        now = utc_now_iso()

        msg_metadata: dict[str, Any] = {
            "from": sender,
            "targetAgent": target_agent,
            "targetSessionId": session_id,
            "targetSessionTitle": session_meta.get("title") or "",
        }
        if extra_meta:
            msg_metadata.update(extra_meta)

        parts: list[dict[str, Any]] = [{"text": text}]
        if file_parts:
            parts.extend(file_parts)
        attachments = extract_file_parts(parts)

        user_msg = {
            "messageId": msg_id,
            "contextId": session_id,
            "taskId": task_id,
            "role": "ROLE_USER",
            "parts": parts,
            "metadata": msg_metadata,
        }

        task_meta: dict[str, Any] = {
            "targetAgent": target_agent,
            "targetSessionId": session_id,
            "targetSessionTitle": session_meta.get("title") or "",
            "from": sender,
        }
        if extra_meta:
            if extra_meta.get("fromAgent"):
                task_meta["fromAgent"] = str(extra_meta["fromAgent"])
            if extra_meta.get("fromSessionId"):
                task_meta["fromSessionId"] = str(extra_meta["fromSessionId"])

        task: dict[str, Any] = {
            "id": task_id,
            "contextId": session_id,
            "history": [user_msg],
            "status": {"state": "TASK_STATE_WORKING", "timestamp": now},
            "metadata": task_meta,
            "_targetAgent": target_agent,
        }

        has_blocking_wait = bool(blocking and timeout_sec > 0)
        with self._cond:
            self._tasks[task_id] = task
            if has_blocking_wait:
                self._blocking_waiters[task_id] = self._blocking_waiters.get(task_id, 0) + 1
            self._persist(task)

        try:
            delivery = self._wake_target(
                target_agent,
                session_id,
                session_meta,
                task_id,
                sender,
                text,
                attachments=attachments,
                extra_meta=extra_meta,
            )
            with self._cond:
                task["metadata"]["delivery"] = delivery
                if delivery.endswith("_degraded"):
                    req_mode = str((extra_meta or {}).get("delivery_mode") or (extra_meta or {}).get("deliveryMode") or "steer")
                    task["metadata"]["deliveryDegraded"] = True
                    task["metadata"]["requestedDeliveryMode"] = req_mode
                    task["metadata"]["deliveryWarning"] = (
                        f"Codex Desktop GUI currently owns this thread's writer lock; "
                        f"delivery_mode={req_mode!r} fell back to `codex queue` (check Codex Desktop's follow-up bar "
                        f"to click Steer/引导 immediately, or set [desktop].followUpQueueMode = \"steer\" in ~/.codex/config.toml)."
                    )
                self._persist(task)

            if delivery.endswith("_degraded"):
                title = session_meta.get("title") or session_id[:8]
                req_mode = str((extra_meta or {}).get("delivery_mode") or (extra_meta or {}).get("deliveryMode") or "steer")
                try:
                    subprocess.run(
                        [
                            "notify-send",
                            f"A2A → Codex [{title}] (已入排队条)",
                            f"delivery_mode={req_mode} 因热桌面端写锁降级为排队；如需立即插话请在 Codex Desktop 点击 引导/Steer",
                        ],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=3,
                    )
                except Exception:
                    pass

            with self._cond:
                if has_blocking_wait:
                    deadline = time.time() + timeout_sec
                    while task["status"]["state"] in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"):
                        remaining = deadline - time.time()
                        if remaining <= 0:
                            break
                        self._cond.wait(timeout=remaining)

                return self._public_task(task)
        finally:
            if has_blocking_wait:
                with self._cond:
                    cnt = self._blocking_waiters.get(task_id, 0) - 1
                    if cnt <= 0:
                        self._blocking_waiters.pop(task_id, None)
                    else:
                        self._blocking_waiters[task_id] = cnt

    def _wake_target(
        self,
        target_agent: str,
        session_id: str,
        session_meta: dict[str, Any],
        task_id: str,
        sender: str,
        text: str,
        attachments: list[dict[str, str]] | None = None,
        extra_meta: dict[str, Any] | None = None,
    ) -> str:
        sdir = session_dir_for(target_agent, session_id)
        atomic_write_json(
            sdir / "irq.json",
            {"taskId": task_id, "contextId": session_id, "from": sender, "ts": utc_now_iso()},
        )

        if target_agent == "codex":
            meta = extra_meta or {}
            return dispatch_to_codex(
                session_id,
                session_meta,
                task_id,
                sender,
                text,
                attachments=attachments,
                model=str(meta.get("model") or ""),
                effort=str(meta.get("effort") or ""),
                service_tier=str(meta.get("service_tier") or meta.get("serviceTier") or ""),
                approval_policy=str(meta.get("approval_policy") or meta.get("approvalPolicy") or ""),
                sandbox=str(meta.get("sandbox") or ""),
                delivery_mode=str(meta.get("delivery_mode") or meta.get("deliveryMode") or "steer"),
                on_turn_end=lambda outcome, detail: self._on_codex_turn_end(task_id, outcome, detail),
            )

        if target_agent == "antigravity":
            if check_irq_armed("antigravity", session_id):
                return "antigravity_irq_woken"
            title = session_meta.get("title") or session_id[:8]
            try:
                subprocess.run(
                    [
                        "notify-send",
                        f"A2A → Antigravity [{title}]",
                        f"来自 {sender} 的消息已进入会话 [{title}] 收件箱（task {task_id[:8]}）",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                )
            except Exception:
                pass
            return "queued_in_session_inbox_irq_unarmed"

        return "queued"

    def get_task(self, task_id: str) -> dict[str, Any]:
        with self._cond:
            t = self._tasks.get(task_id)
            if not t:
                raise KeyError(f"Task {task_id!r} not found")
            return self._public_task(t)

    def list_tasks(self, agent: str = "", context_id: str = "", limit: int = 50) -> list[dict[str, Any]]:
        with self._cond:
            items = list(self._tasks.values())
            if agent:
                items = [t for t in items if t.get("_targetAgent") == agent]
            if context_id:
                items = [t for t in items if t.get("contextId") == context_id]
            items.sort(key=lambda t: t.get("status", {}).get("timestamp") or "", reverse=True)
            return [self._public_task(t) for t in items[:limit]]

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        with self._cond:
            t = self._tasks.get(task_id)
            if not t:
                raise KeyError(f"Task {task_id!r} not found")
            if t["status"]["state"] in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"):
                t["status"] = {"state": "TASK_STATE_CANCELED", "timestamp": utc_now_iso()}
                self._persist(t)
                self._cond.notify_all()
            return self._public_task(t)

    def get_inbox(self, agent: str, session_id: str) -> list[dict[str, Any]]:
        with self._cond:
            pending: list[dict[str, Any]] = []
            for t in self._tasks.values():
                if t.get("_targetAgent") != agent:
                    continue
                if session_id and t.get("contextId") != session_id:
                    continue
                if t.get("status", {}).get("state") not in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"):
                    continue
                first_msg = (t.get("history") or [{}])[0]
                msg_parts = first_msg.get("parts", [])
                text = "".join(p.get("text", "") for p in msg_parts if isinstance(p, dict))
                entry: dict[str, Any] = {
                    "task_id": t["id"],
                    "session_id": t["contextId"],
                    "from": t.get("metadata", {}).get("from", "peer"),
                    "text": text,
                    "timestamp": t.get("status", {}).get("timestamp", ""),
                }
                atts = extract_file_parts(msg_parts)
                if atts:
                    entry["attachments"] = atts
                pending.append(entry)
            pending.sort(key=lambda x: x.get("timestamp") or "")
            return pending

    def _notify_sender_irq(self, task: dict[str, Any], event: str, state: str, responder: str = "") -> None:
        meta = task.get("metadata") or {}
        from_agent = str(meta.get("fromAgent") or "")
        from_sid = str(meta.get("fromSessionId") or "")
        if not from_agent or not from_sid:
            return
        try:
            sdir = session_dir_for(from_agent, from_sid)
            atomic_write_json(
                sdir / "irq.json",
                {
                    "event": event,
                    "taskId": task["id"],
                    "state": state,
                    "from": responder or str(task.get("_targetAgent") or "peer"),
                    "ts": utc_now_iso(),
                },
            )
        except Exception:
            pass

    def _on_codex_turn_end(self, task_id: str, outcome: str, detail: str) -> None:
        with self._cond:
            t = self._tasks.get(task_id)
            if not t:
                return
            t.setdefault("metadata", {})["codexTurnOutcome"] = outcome
            if detail:
                t["metadata"]["codexTurnDetail"] = detail
            if t["status"]["state"] in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"):
                if outcome in ("failed", "interrupted", "timeout"):
                    now = utc_now_iso()
                    err_text = f"Codex turn ended with status={outcome}" + (f": {detail}" if detail else "")
                    err_msg = {
                        "messageId": str(uuid.uuid4()),
                        "contextId": t["contextId"],
                        "taskId": task_id,
                        "role": "ROLE_AGENT",
                        "parts": [{"text": err_text}],
                    }
                    t["status"] = {"state": "TASK_STATE_FAILED", "message": err_msg, "timestamp": now}
                    self._persist(t)
                    self._cond.notify_all()
                    self._notify_sender_irq(t, event="task_failed", state="TASK_STATE_FAILED", responder="codex")
                    return
                # Turn completed cleanly without calling a2a_reply — record & nudge sender IRQ.
                t["metadata"]["turnCompletedWithoutReply"] = True
                self._persist(t)
                self._cond.notify_all()
                self._notify_sender_irq(t, event="turn_completed_no_reply", state=t["status"]["state"], responder="codex")
            else:
                self._persist(t)

    def _push_reply_to_codex_async(
        self,
        task_id: str,
        codex_session_id: str,
        responder: str,
        reply_text: str,
        attachments: list[dict[str, str]],
    ) -> None:
        """Steer a completed `a2a_reply` back into a non-blocking Codex sender without holding `_cond`."""
        def _worker() -> None:
            try:
                delivery = dispatch_reply_to_codex(
                    session_id=codex_session_id,
                    task_id=task_id,
                    responder=responder,
                    reply_text=reply_text,
                    attachments=attachments,
                )
            except Exception as exc:
                delivery = f"codex_reply_push_error: {exc}"
            with self._cond:
                t = self._tasks.get(task_id)
                if t is not None:
                    t.setdefault("metadata", {})["replyPushDelivery"] = delivery
                    self._persist(t)

        threading.Thread(target=_worker, daemon=True).start()

    def complete_task(
        self,
        task_id: str,
        reply_text: str,
        responder: str = "",
        file_parts: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        push_args: tuple[str, str, str, str, list[dict[str, str]]] | None = None
        with self._cond:
            t = self._tasks.get(task_id)
            if not t:
                raise KeyError(f"Task {task_id!r} not found")
            prev_state = (t.get("status") or {}).get("state", "")
            had_blocking_waiter = self._blocking_waiters.get(task_id, 0) > 0
            now = utc_now_iso()
            parts: list[dict[str, Any]] = [{"text": reply_text}]
            if file_parts:
                parts.extend(file_parts)
            reply_msg: dict[str, Any] = {
                "messageId": str(uuid.uuid4()),
                "contextId": t["contextId"],
                "taskId": task_id,
                "role": "ROLE_AGENT",
                "parts": parts,
            }
            if responder:
                reply_msg["metadata"] = {"responder": responder}
            t.setdefault("history", []).append(reply_msg)
            t["artifacts"] = [
                {
                    "artifactId": str(uuid.uuid4()),
                    "name": "reply",
                    "parts": parts,
                }
            ]
            t["status"] = {"state": "TASK_STATE_COMPLETED", "message": reply_msg, "timestamp": now}
            meta = t.setdefault("metadata", {})
            from_agent = str(meta.get("fromAgent") or "")
            from_sid = str(meta.get("fromSessionId") or "")
            eff_responder = responder or str(t.get("_targetAgent") or "peer")
            if (
                prev_state in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING")
                and not had_blocking_waiter
                and from_agent == "codex"
                and from_sid
            ):
                meta["replyPushDelivery"] = "dispatching"
                push_args = (task_id, from_sid, eff_responder, reply_text, extract_file_parts(parts))
            self._persist(t)
            self._cond.notify_all()
            self._notify_sender_irq(t, event="task_completed", state="TASK_STATE_COMPLETED", responder=responder)
            public_task = self._public_task(t)

        if push_args is not None:
            self._push_reply_to_codex_async(*push_args)
        return public_task
