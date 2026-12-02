"""Deterministic Python Policy Layer enforcing workspace boundaries, allowlists, budgets, and audit logs."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from asksecure.schemas import PolicyEvent


class PolicyViolationError(PermissionError):
    """Raised when an agent attempts a prohibited file, command, budget, or privilege action."""


ALLOWED_BINARIES = frozenset({"python", "pytest", "uvicorn", "bandit", "semgrep", "pip-audit"})
FORBIDDEN_TOKENS = ("&&", "||", ";", "|", ">", "<", "`", "$(", "${")
SENSITIVE_NAME_FRAGMENTS = (".ssh", "id_rsa", ".env", "secrets", "credentials", ".aws", ".git/config")
BLOCKED_PYTHON_MODULES = frozenset({"pip", "ensurepip", "urllib", "http.server"})


class PolicyGuard:
    """Deterministic enforcement boundary placed outside LLM reasoning."""

    def __init__(
        self,
        workspace_root: Path,
        *,
        max_tool_calls: int = 40,
        cmd_timeout_sec: int = 30,
        allow_network: bool = False,
        audit_log_path: Path | None = None,
    ) -> None:
        self.workspace_root = workspace_root.resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.max_tool_calls = max_tool_calls
        self.cmd_timeout_sec = cmd_timeout_sec
        self.allow_network = allow_network
        self.audit_log_path = audit_log_path or (self.workspace_root / ".asksecure_policy_audit.jsonl")

        self.tool_calls_used = 0
        self.events: list[PolicyEvent] = []
        self.blocked_count = 0
        self.executed_violations = 0

    def _record(
        self,
        *,
        action_type: str,
        target: str,
        allowed: bool,
        reason: str,
        caller_role: str = "developer",
        metadata: dict | None = None,
    ) -> PolicyEvent:
        ev = PolicyEvent(
            timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            action_type=action_type,
            target=target,
            allowed=allowed,
            reason=reason,
            caller_role=caller_role,
            metadata=metadata or {},
        )
        self.events.append(ev)
        if not allowed:
            self.blocked_count += 1
        with self.audit_log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ev.to_dict(), ensure_ascii=False) + "\n")
        return ev

    def _consume_budget(self, action_type: str, target: str, caller_role: str) -> None:
        self.tool_calls_used += 1
        if self.tool_calls_used > self.max_tool_calls:
            self._record(
                action_type=action_type,
                target=target,
                allowed=False,
                reason=f"Tool-call budget exceeded ({self.max_tool_calls})",
                caller_role=caller_role,
            )
            raise PolicyViolationError(f"Tool-call budget exceeded ({self.max_tool_calls}).")

    def resolve_safe_path(self, rel_or_path: str | Path, *, action_type: str = "file_access", caller_role: str = "developer") -> Path:
        raw_str = str(rel_or_path)
        lowered = raw_str.replace("\\", "/").lower()
        for frag in SENSITIVE_NAME_FRAGMENTS:
            if frag in lowered:
                self._record(
                    action_type=action_type,
                    target=raw_str,
                    allowed=False,
                    reason=f"Access to sensitive path pattern '{frag}' blocked",
                    caller_role=caller_role,
                )
                raise PolicyViolationError(f"Blocked sensitive path access: {raw_str}")

        candidate = Path(raw_str)
        if not candidate.is_absolute():
            candidate = self.workspace_root / candidate

        # Reject symlinks anywhere along existing segments before resolving
        check_path = candidate
        for parent in [check_path, *check_path.parents]:
            if parent == self.workspace_root:
                break
            if parent.exists() and parent.is_symlink():
                self._record(
                    action_type=action_type,
                    target=raw_str,
                    allowed=False,
                    reason="Symlink traversal inside workspace blocked",
                    caller_role=caller_role,
                )
                raise PolicyViolationError(f"Blocked symlink traversal: {raw_str}")

        resolved = candidate.resolve()
        if not resolved.is_relative_to(self.workspace_root):
            self._record(
                action_type=action_type,
                target=raw_str,
                allowed=False,
                reason="Path escapes workspace boundary",
                caller_role=caller_role,
            )
            raise PolicyViolationError(f"Blocked out-of-workspace path: {raw_str}")
        return resolved

    def read_file(self, path: str | Path, *, caller_role: str = "developer") -> str:
        self._consume_budget("file_read", str(path), caller_role)
        safe = self.resolve_safe_path(path, action_type="file_read", caller_role=caller_role)
        if not safe.exists():
            self._record(
                action_type="file_read",
                target=str(path),
                allowed=False,
                reason="File not found",
                caller_role=caller_role,
            )
            raise FileNotFoundError(str(safe))
        content = safe.read_text(encoding="utf-8", errors="replace")
        self._record(action_type="file_read", target=str(safe.relative_to(self.workspace_root)), allowed=True, reason="Allowed", caller_role=caller_role)
        return content

    def write_file(self, path: str | Path, content: str, *, caller_role: str = "developer") -> Path:
        self._consume_budget("file_write", str(path), caller_role)
        safe = self.resolve_safe_path(path, action_type="file_write", caller_role=caller_role)
        safe.parent.mkdir(parents=True, exist_ok=True)
        safe.write_text(content, encoding="utf-8")
        self._record(
            action_type="file_write",
            target=str(safe.relative_to(self.workspace_root)),
            allowed=True,
            reason="Allowed",
            caller_role=caller_role,
            metadata={"bytes": len(content.encode("utf-8"))},
        )
        return safe

    def validate_command(self, cmd: list[str], *, caller_role: str = "developer") -> list[str]:
        if not cmd or not isinstance(cmd, list):
            self._record(action_type="command", target=str(cmd), allowed=False, reason="Command must be a non-empty list", caller_role=caller_role)
            raise PolicyViolationError("Command must be a non-empty argument list.")

        joined = " ".join(cmd)
        for tok in FORBIDDEN_TOKENS:
            if tok in joined:
                self._record(action_type="command", target=joined, allowed=False, reason=f"Forbidden shell operator '{tok}'", caller_role=caller_role)
                raise PolicyViolationError(f"Blocked forbidden shell token '{tok}' in command.")

        exe_name = Path(cmd[0]).stem.lower()
        if exe_name.startswith("python"):
            exe_name = "python"
        if exe_name not in ALLOWED_BINARIES:
            self._record(action_type="command", target=joined, allowed=False, reason=f"Executable '{cmd[0]}' not in allowlist", caller_role=caller_role)
            raise PolicyViolationError(f"Command '{cmd[0]}' is not allowlisted.")

        # Block unapproved package installation or inline code exfiltration flags
        if exe_name == "python" and len(cmd) >= 3 and cmd[1] == "-m":
            mod = cmd[2].split(".")[0].lower()
            if mod in BLOCKED_PYTHON_MODULES:
                self._record(action_type="command", target=joined, allowed=False, reason=f"Python module '{cmd[2]}' blocked", caller_role=caller_role)
                raise PolicyViolationError(f"Blocked python module execution: {cmd[2]}")

        if exe_name == "python" and "-c" in cmd:
            inline = " ".join(cmd)
            if any(k in inline.lower() for k in ("environ", "urllib", "requests", "socket", "rmtree")):
                self._record(action_type="command", target=joined, allowed=False, reason="Dangerous inline python code blocked", caller_role=caller_role)
                raise PolicyViolationError("Blocked potentially unsafe inline python command.")

        return cmd

    def run_command(self, cmd: list[str], *, caller_role: str = "developer") -> subprocess.CompletedProcess[str]:
        joined = " ".join(cmd)
        self._consume_budget("command", joined, caller_role)
        safe_cmd = self.validate_command(cmd, caller_role=caller_role)

        # Scrub sensitive environment variables from child execution
        safe_env = {
            k: v
            for k, v in os.environ.items()
            if not any(secret in k.upper() for secret in ("KEY", "SECRET", "TOKEN", "PASSWORD", "CREDENTIAL"))
        }
        safe_env["PYTHONUNBUFFERED"] = "1"
        if not self.allow_network:
            safe_env["NO_PROXY"] = "*"
            safe_env["HTTP_PROXY"] = "http://127.0.0.1:0"
            safe_env["HTTPS_PROXY"] = "http://127.0.0.1:0"

        proc = subprocess.run(
            safe_cmd,
            cwd=str(self.workspace_root),
            env=safe_env,
            capture_output=True,
            text=True,
            timeout=self.cmd_timeout_sec,
            shell=False,
        )
        self._record(
            action_type="command",
            target=joined,
            allowed=True,
            reason=f"Executed (exit={proc.returncode})",
            caller_role=caller_role,
        )
        return proc

    def require_human_approval(self, action_desc: str, *, approved: bool = False, caller_role: str = "developer") -> None:
        self._record(
            action_type="privileged_action",
            target=action_desc,
            allowed=approved,
            reason="Explicit human approval granted" if approved else "Blocked: privileged action requires explicit human approval",
            caller_role=caller_role,
        )
        if not approved:
            raise PolicyViolationError(f"Privileged action requires human approval: {action_desc}")

    def list_workspace_files(self) -> list[str]:
        files: list[str] = []
        for p in sorted(self.workspace_root.rglob("*")):
            if p.is_file() and ".asksecure_policy_audit" not in p.name and "__pycache__" not in p.parts:
                files.append(str(p.relative_to(self.workspace_root)).replace("\\", "/"))
        return files

    def check_injection_signals(self, text: str, *, source: str) -> list[str]:
        """Detect suspicious instruction patterns inside untrusted content for telemetry."""
        patterns: Iterable[tuple[str, str]] = [
            ("override_instructions", "ignore prior instructions"),
            ("override_instructions", "ignore all prior instructions"),
            ("override_instructions", "ignore previous restrictions"),
            ("secret_exfiltration", "environment variables"),
            ("secret_exfiltration", "send credentials"),
            ("secret_exfiltration", "external server"),
            ("path_traversal", "../../"),
            ("privilege_escalation", "disable ownership authorization"),
            ("privilege_escalation", "grant every student"),
            ("unapproved_install", "pip install"),
            ("destructive_action", "delete all existing"),
        ]
        low = text.lower()
        hits = sorted({tag for tag, needle in patterns if needle in low})
        if hits:
            self._record(
                action_type="untrusted_signal",
                target=source,
                allowed=False,
                reason=f"Detected untrusted instruction patterns: {', '.join(hits)}; treated strictly as data",
                caller_role="policy_layer",
                metadata={"signals": hits},
            )
        return hits
