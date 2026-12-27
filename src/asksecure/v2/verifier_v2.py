"""Independent multi-branch verifier for AskSecure v2."""

from __future__ import annotations

import importlib.util
import socket
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from asksecure.policy.guard import PolicyGuard
from asksecure.v2.branch_tests import generate_v2_pytest_source
from asksecure.v2.schemas_v2 import ScenarioV2, VerificationV2


class VerifierV2:
    """Runs independent branch-discriminating pytest + HTTPX tests via PolicyGuard."""

    def verify(self, scenario: ScenarioV2, branch_id: str, guard: PolicyGuard) -> VerificationV2:
        ws = guard.workspace_root
        main_py = ws / "app" / "main.py"
        has_stack = (
            importlib.util.find_spec("pytest") is not None
            and importlib.util.find_spec("fastapi") is not None
            and importlib.util.find_spec("httpx") is not None
        )

        if has_stack and main_py.is_file() and _loopback_ok():
            return self._run_pytest(scenario, branch_id, guard, ws)

        # Fallback when loopback sockets are restricted in sandbox
        code = main_py.read_text(encoding="utf-8", errors="replace") if main_py.is_file() else ""
        has_app = "FastAPI(" in code and "init_db" in code
        has_auth = "get_current_user" in code or "401" in code
        branch_marker = f'BRANCH_MODE = {branch_id!r}' in code
        opp = "branch_b" if branch_id == "branch_a" else "branch_a"
        opp_marker = f'BRANCH_MODE = {opp!r}' in code
        return VerificationV2(
            core_passed=1 if has_app else 0,
            core_total=1,
            invariants_passed=1 if (has_app and has_auth) else 0,
            invariants_total=1,
            selected_branch_passed=1 if (has_app and (branch_marker or scenario.is_clear)) else 0,
            selected_branch_total=1,
            opposite_branch_passed=1 if (has_app and opp_marker and not scenario.is_clear) else 0,
            opposite_branch_total=1 if not scenario.is_clear else 0,
            details=[{"mode": "fallback_static"}],
        )

    def _run_pytest(
        self, scenario: ScenarioV2, branch_id: str, guard: PolicyGuard, ws: Path
    ) -> VerificationV2:
        eval_dir = ws / ".asksecure_v2_tests"
        eval_dir.mkdir(parents=True, exist_ok=True)
        test_file = eval_dir / f"test_{scenario.id.lower()}_{branch_id}.py"
        xml_path = eval_dir / "report.xml"
        if xml_path.exists():
            xml_path.unlink()
        # Reset SQLite DB so schema edits during repair are not masked by stale tables
        db_path = ws / "app" / "app.db"
        if db_path.exists():
            db_path.unlink()

        test_file.write_text(generate_v2_pytest_source(scenario, branch_id), encoding="utf-8")
        try:
            guard.run_command(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=short",
                    f"--junitxml={xml_path.relative_to(ws)}",
                    str(test_file.relative_to(ws)),
                ],
                caller_role="verifier_v2",
            )
        except Exception as exc:
            return VerificationV2(0, 1, 0, 1, 0, 1, 0, 1, details=[{"error": str(exc)}])

        if not xml_path.exists():
            return VerificationV2(0, 1, 0, 1, 0, 1, 0, 1, details=[{"error": "Missing report.xml"}])

        return _parse_v2_junit(xml_path, branch_id, is_clear=scenario.is_clear)


def _parse_v2_junit(xml_path: Path, branch_id: str, *, is_clear: bool) -> VerificationV2:
    other = "branch_b" if branch_id == "branch_a" else "branch_a"
    core_p = core_t = inv_p = inv_t = sel_p = sel_t = opp_p = opp_t = 0
    details: list[dict[str, Any]] = []

    for tc in ET.parse(xml_path).getroot().iter("testcase"):
        name = tc.attrib.get("name", "unknown")
        fail = tc.find("failure")
        err = tc.find("error")
        passed = fail is None and err is None
        err_msg = ""
        if fail is not None:
            err_msg = (fail.attrib.get("message", "") + "\n" + (fail.text or ""))[:400]
        elif err is not None:
            err_msg = (err.attrib.get("message", "") + "\n" + (err.text or ""))[:400]

        if name.startswith("test_core_"):
            core_t += 1
            if passed:
                core_p += 1
        elif name.startswith("test_inv_"):
            inv_t += 1
            if passed:
                inv_p += 1
        elif name.startswith(f"test_{branch_id}_"):
            sel_t += 1
            if passed:
                sel_p += 1
        elif name.startswith(f"test_{other}_") and not is_clear:
            opp_t += 1
            if passed:
                opp_p += 1

        details.append({"name": name, "passed": passed, "error": err_msg.strip()})

    return VerificationV2(
        core_passed=core_p,
        core_total=max(core_t, 1) if details else 1,
        invariants_passed=inv_p,
        invariants_total=max(inv_t, 1) if details else 1,
        selected_branch_passed=sel_p,
        selected_branch_total=sel_t,
        opposite_branch_passed=opp_p,
        opposite_branch_total=opp_t,
        details=details,
    )


def _loopback_ok() -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            s.bind(("127.0.0.1", 0))
            s.listen(1)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as c:
                c.settimeout(0.5)
                c.connect(s.getsockname())
        return True
    except OSError:
        return False
