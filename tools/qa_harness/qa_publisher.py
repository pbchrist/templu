#!/usr/bin/env python3
"""Phase 1A Observer-Side Automated Incremental QA Reporting & Git Publisher.

Runs strictly under Observer credentials/context (never exposed to Player).
- Maintains consolidated playtests/qa-queue.json + rendered playtests/QA_QUEUE.md.
- Deduplicates findings across agents, personas, and playthroughs via canonical
  fingerprint while preserving ALL supporting evidence (never overwrites tickets).
- Integrates playtests/human-qa/tickets.json (HQA-*) without ID collisions.
- Batches Minor/Major commits periodically to avoid GitHub spam, AND flushes
  Critical / Blocker findings immediately on a non-blocking background worker.
"""
from __future__ import annotations

import hmac
import json
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from .qa_queue import (
    compute_fingerprint,
    convert_human_ticket,
    cross_link_queues,
    render_unified_index_markdown,
    validate_qa_entry,
)

IMMEDIATE_FLUSH_SEVERITIES = frozenset({"Critical", "Blocker"})


class ConsolidatedQAQueue:
    """Thread-safe consolidated QA queue with cross-run deduplication."""

    def __init__(
        self,
        repo_root: Path,
        queue_json_rel: str = "playtests/qa-queue.json",
        queue_md_rel: str = "playtests/QA_QUEUE.md",
        human_tickets_rel: str = "playtests/human-qa/tickets.json",
    ) -> None:
        self.repo_root = Path(repo_root)
        self.queue_json_path = self.repo_root / queue_json_rel
        self.queue_md_path = self.repo_root / queue_md_rel
        self.human_tickets_path = self.repo_root / human_tickets_rel
        self._lock = threading.Lock()
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if self.queue_json_path.exists():
            return json.loads(self.queue_json_path.read_text(encoding="utf-8"))
        return {
            "schema": "templu.qa-queue.v1",
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "automated_tickets": [],
            "human_tickets": [],
            "cross_links": [],
        }

    def _next_auto_id(self) -> str:
        max_num = 0
        for t in self.data["automated_tickets"]:
            m = re.match(r"^QA-(\d+)$", str(t.get("id", "")))
            if m:
                max_num = max(max_num, int(m.group(1)))
        return f"QA-{max_num + 1:03d}"

    def seed_existing(self, entries: list[dict[str, Any]]) -> int:
        """Seed existing QA-* entries without overwriting any already present."""
        with self._lock:
            existing_ids = {t["id"] for t in self.data["automated_tickets"]}
            added = 0
            for e in entries:
                errs = validate_qa_entry(e)
                if errs:
                    raise ValueError(f"Invalid seed entry {e.get('id')}: {errs}")
                if e["id"] in existing_ids:
                    continue
                self.data["automated_tickets"].append(e)
                existing_ids.add(e["id"])
                added += 1
            self._save_locked()
            return added

    def sync_human_tickets(self) -> int:
        """Integrate playtests/human-qa/tickets.json (HQA-*) without colliding or overwriting."""
        with self._lock:
            if not self.human_tickets_path.exists():
                return 0
            raw_list = json.loads(self.human_tickets_path.read_text(encoding="utf-8"))
            existing_by_id = {t["id"]: t for t in self.data["human_tickets"]}
            added = 0
            for raw in raw_list:
                hid = str(raw.get("id", ""))
                if not hid or hid in existing_by_id:
                    continue
                converted = convert_human_ticket(raw)
                errs = validate_qa_entry(converted)
                if errs:
                    raise ValueError(f"Invalid human ticket {hid}: {errs}")
                self.data["human_tickets"].append(converted)
                existing_by_id[hid] = converted
                added += 1
            self.data["cross_links"] = cross_link_queues(
                self.data["automated_tickets"], self.data["human_tickets"]
            )
            self._save_locked()
            return added

    def ingest_finding(
        self,
        finding: dict[str, Any],
        *,
        agent: str = "Playtest Director",
        persona: str = "Newcomer (Begin)",
    ) -> dict[str, Any]:
        """Add or deduplicate an automated finding while preserving all supporting evidence."""
        with self._lock:
            loc = finding.get("location", {})
            room = str(loc.get("room") or finding.get("evidence", {}).get("room") or "unknown")
            world = loc.get("world")
            cat = str(finding.get("category") or "Other")
            sig = str(finding.get("defect_signature") or finding.get("title") or "")
            fp = finding.get("fingerprint") or compute_fingerprint(room, world, cat, sig)

            ev_record = {
                "run_id": finding["evidence"]["run_id"],
                "agent": agent,
                "persona": persona,
                "door": str(finding["evidence"].get("door") or loc.get("door") or ""),
                "precise_location": str(loc.get("precise_location") or ""),
                "artifact_pointers": list(finding["evidence"].get("artifact_pointers", [])),
                "observed_action": str(finding["evidence"].get("observed_action") or ""),
                "timestamp": str(
                    finding["evidence"].get("timestamp")
                    or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                ),
            }

            for existing in self.data["automated_tickets"]:
                if existing.get("fingerprint") == fp:
                    existing.setdefault("supporting_evidence", []).append(ev_record)
                    existing["repro_count"] = len(existing["supporting_evidence"])
                    for ptr in ev_record["artifact_pointers"]:
                        if ptr not in existing["evidence"]["artifact_pointers"]:
                            existing["evidence"]["artifact_pointers"].append(ptr)
                    self.data["cross_links"] = cross_link_queues(
                        self.data["automated_tickets"], self.data["human_tickets"]
                    )
                    self._save_locked()
                    return {
                        "action": "deduplicated",
                        "ticket_id": existing["id"],
                        "repro_count": existing["repro_count"],
                        "severity": existing["severity"],
                    }

            ticket = dict(finding)
            if not ticket.get("id"):
                ticket["id"] = self._next_auto_id()
            elif any(t["id"] == ticket["id"] for t in self.data["automated_tickets"]):
                raise ValueError(f"Ticket ID {ticket['id']} already exists; refusing to overwrite")

            ticket["fingerprint"] = fp
            ticket["repro_count"] = 1
            ticket["supporting_evidence"] = [ev_record]
            if ticket.get("finding_class") == "agent_capability_limitation" and not ticket.get("class"):
                ticket["class"] = "agent_limitation"
            if not ticket.get("player_impact"):
                conf = ticket.get("confidence") if isinstance(ticket.get("confidence"), dict) else {}
                if conf.get("impact"):
                    ticket["player_impact"] = conf.get("impact")
            try:
                from .qa_queue import require_publication_fields
            except ImportError:
                from qa_queue import require_publication_fields
            errs = require_publication_fields(ticket)
            if errs:
                raise ValueError(f"Finding failed QA execution-contract validation: {errs}")

            self.data["automated_tickets"].append(ticket)
            self.data["cross_links"] = cross_link_queues(
                self.data["automated_tickets"], self.data["human_tickets"]
            )
            self._save_locked()
            return {
                "action": "created",
                "ticket_id": ticket["id"],
                "repro_count": 1,
                "severity": ticket["severity"],
            }

    def _save_locked(self) -> None:
        self.data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.queue_json_path.parent.mkdir(parents=True, exist_ok=True)
        self.queue_json_path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        md = render_unified_index_markdown(
            self.data["automated_tickets"],
            self.data["human_tickets"],
            self.data["cross_links"],
        )
        self.queue_md_path.write_text(md, encoding="utf-8")


class IncrementalQAPublisher:
    """Non-blocking Observer-side git publisher with periodic batching + immediate critical flush."""

    def __init__(
        self,
        queue: ConsolidatedQAQueue,
        *,
        observer_token: str,
        expected_observer_token: str,
        batch_size: int = 3,
        batch_interval_s: float = 60.0,
        remote: str = "origin",
        branch: str | None = None,
        auto_push: bool = True,
    ) -> None:
        if not observer_token or not hmac.compare_digest(observer_token, expected_observer_token):
            raise PermissionError("IncrementalQAPublisher requires valid Observer credentials")
        self.queue = queue
        self.batch_size = max(1, int(batch_size))
        self.batch_interval_s = float(batch_interval_s)
        self.remote = remote
        self.branch = branch
        self.auto_push = auto_push

        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._pending: list[dict[str, Any]] = []
        self._needs_push: bool = False
        self._last_flush_at = time.monotonic()
        self.publish_history: list[dict[str, Any]] = []
        self._worker = threading.Thread(
            target=self._run_loop, name="observer-qa-publisher", daemon=True
        )
        self._worker.start()

    def record_finding(
        self,
        finding: dict[str, Any],
        *,
        agent: str = "Playtest Director",
        persona: str = "Newcomer (Begin)",
    ) -> dict[str, Any]:
        """Non-blocking ingest + schedule batch commit (or immediate flush on Critical/Blocker)."""
        result = self.queue.ingest_finding(finding, agent=agent, persona=persona)
        urgent = result["severity"] in IMMEDIATE_FLUSH_SEVERITIES
        with self._lock:
            self._pending.append({**result, "urgent": urgent})
            should_wake = urgent or len(self._pending) >= self.batch_size
        if should_wake:
            self._wake.set()
        return {**result, "urgent_flush": urgent}

    def sync_human_and_schedule(self) -> int:
        added = self.queue.sync_human_tickets()
        if added > 0:
            with self._lock:
                self._pending.append(
                    {"action": "human_sync", "ticket_id": f"HQA+{added}", "severity": "Major", "urgent": False}
                )
                should_wake = len(self._pending) >= self.batch_size
            if should_wake:
                self._wake.set()
        return added

    def flush(self, reason: str = "manual_flush") -> dict[str, Any] | None:
        with self._lock:
            if not self._pending:
                if not (self.auto_push and self._needs_push):
                    return None
                self._last_flush_at = time.monotonic()
                retry_only = True
                batch = []
            else:
                batch = list(self._pending)
                self._pending.clear()
                self._last_flush_at = time.monotonic()
                retry_only = False
        if retry_only:
            return self._retry_push(reason=reason)
        return self._git_commit_and_push(batch, reason=reason)

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(timeout=min(self.batch_interval_s, 0.25))
            self._wake.clear()
            should_flush = False
            reason = "batch"
            with self._lock:
                if self._pending:
                    if any(item.get("urgent") for item in self._pending):
                        should_flush = True
                        reason = "critical_immediate"
                    elif len(self._pending) >= self.batch_size:
                        should_flush = True
                        reason = "batch_size"
                    elif (time.monotonic() - self._last_flush_at) >= self.batch_interval_s:
                        should_flush = True
                        reason = "batch_interval"
                elif self.auto_push and self._needs_push and (time.monotonic() - self._last_flush_at) >= self.batch_interval_s:
                    should_flush = True
                    reason = "retry_push_interval"
            if should_flush:
                self.flush(reason=reason)

    def _git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=str(self.queue.repo_root),
            capture_output=True,
            text=True,
            check=False,
        )

    def _git_commit_and_push(self, batch: list[dict[str, Any]], reason: str) -> dict[str, Any]:
        rel_files = [
            str(self.queue.queue_json_path.relative_to(self.queue.repo_root)),
            str(self.queue.queue_md_path.relative_to(self.queue.repo_root)),
        ]
        add_res = self._git("add", *rel_files)
        if add_res.returncode != 0:
            rec = {"ok": False, "reason": reason, "stage": "git_add", "stderr": add_res.stderr.strip()}
            self.publish_history.append(rec)
            return rec

        ids = sorted({item["ticket_id"] for item in batch})
        prefix = "qa(critical)" if reason == "critical_immediate" else "qa(queue)"
        msg = f"{prefix}: update {', '.join(ids)} ({len(batch)} event(s), {reason})"
        commit_res = self._git("commit", "-m", msg)
        if commit_res.returncode != 0 and "nothing to commit" not in (commit_res.stdout + commit_res.stderr).lower():
            rec = {"ok": False, "reason": reason, "stage": "git_commit", "stderr": commit_res.stderr.strip()}
            self.publish_history.append(rec)
            return rec

        sha = self._git("rev-parse", "HEAD").stdout.strip()
        pushed = False
        push_err = ""
        if self.auto_push:
            push_args = ["push", self.remote] + ([self.branch] if self.branch else [])
            push_res = self._git(*push_args)
            pushed = push_res.returncode == 0
            push_err = push_res.stderr.strip()
            with self._lock:
                self._needs_push = not pushed

        rec = {
            "ok": (not self.auto_push) or pushed,
            "reason": reason,
            "tickets": ids,
            "commit": sha,
            "pushed": pushed,
            "push_err": push_err,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.publish_history.append(rec)
        return rec

    def _retry_push(self, reason: str) -> dict[str, Any]:
        sha = self._git("rev-parse", "HEAD").stdout.strip()
        push_args = ["push", self.remote] + ([self.branch] if self.branch else [])
        push_res = self._git(*push_args)
        pushed = push_res.returncode == 0
        push_err = push_res.stderr.strip()
        with self._lock:
            self._needs_push = not pushed
        rec = {
            "ok": pushed,
            "reason": f"{reason}_retry_push",
            "tickets": [],
            "commit": sha,
            "pushed": pushed,
            "push_err": push_err,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.publish_history.append(rec)
        return rec

    def stop(self, flush: bool = True) -> None:
        self._stop.set()
        self._wake.set()
        self._worker.join(timeout=5.0)
        if flush:
            self.flush(reason="shutdown_flush")
