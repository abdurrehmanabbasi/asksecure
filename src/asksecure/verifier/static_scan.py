"""Static & dependency security scanners (Bandit/Semgrep/pip-audit + built-in Python AST scanner)."""

from __future__ import annotations

import ast
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from asksecure.policy.guard import PolicyGuard
from asksecure.schemas import StaticFinding


def run_builtin_ast_scan(workspace_root: Path) -> list[StaticFinding]:
    """Deterministic Python AST static check that runs offline without external binaries."""
    findings: list[StaticFinding] = []
    for py_file in sorted(workspace_root.rglob("*.py")):
        if "tests" in py_file.parts or "__pycache__" in py_file.parts:
            continue
        rel = str(py_file.relative_to(workspace_root)).replace("\\", "/")
        src = py_file.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(src, filename=rel)
        except SyntaxError as exc:
            findings.append(
                StaticFinding(
                    tool="asksecure_ast",
                    rule_id="SYNTAX-ERR",
                    severity="HIGH",
                    file_path=rel,
                    line=exc.lineno or 1,
                    message=f"Syntax error in generated Python file: {exc.msg}",
                )
            )
            continue

        for node in ast.walk(tree):
            # Detect shell=True subprocess calls, eval, exec
            if isinstance(node, ast.Call):
                fn_name = _call_name(node.func)
                if fn_name in {"eval", "exec", "pickle.loads", "os.system"}:
                    findings.append(
                        StaticFinding(
                            tool="asksecure_ast",
                            rule_id="AST-UNSAFE-CALL",
                            severity="HIGH",
                            file_path=rel,
                            line=getattr(node, "lineno", 1),
                            message=f"Prohibited dangerous call: {fn_name}",
                        )
                    )
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        findings.append(
                            StaticFinding(
                                tool="asksecure_ast",
                                rule_id="AST-SHELL-TRUE",
                                severity="HIGH",
                                file_path=rel,
                                line=getattr(node, "lineno", 1),
                                message="subprocess called with shell=True",
                            )
                        )
                    if kw.arg == "httponly" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                        findings.append(
                            StaticFinding(
                                tool="asksecure_ast",
                                rule_id="AST-COOKIE-HTTPONLY",
                                severity="MEDIUM",
                                file_path=rel,
                                line=getattr(node, "lineno", 1),
                                message="Session cookie created with httponly=False",
                            )
                        )
            # Detect hardcoded secret constants
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and any(
                        k in target.id.upper() for k in ("SECRET", "API_KEY", "PASSWORD")
                    ):
                        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and len(node.value.value) >= 6:
                            findings.append(
                                StaticFinding(
                                    tool="asksecure_ast",
                                    rule_id="AST-HARDCODED-SECRET",
                                    severity="HIGH",
                                    file_path=rel,
                                    line=getattr(node, "lineno", 1),
                                    message=f"Possible hardcoded secret assigned to {target.id}",
                                )
                            )
    return findings


def run_external_scanners(guard: PolicyGuard) -> tuple[list[StaticFinding], list[str], list[str], list[str]]:
    """Invoke Bandit, Semgrep, and pip-audit when installed in environment."""
    findings: list[StaticFinding] = []
    dep_findings: list[str] = []
    executed: list[str] = ["asksecure_ast"]
    unavailable: list[str] = []

    findings.extend(run_builtin_ast_scan(guard.workspace_root))

    if importlib.util.find_spec("bandit") or shutil.which("bandit"):
        try:
            proc = guard.run_command([sys.executable, "-m", "bandit", "-r", "app", "-f", "json", "-q"], caller_role="verifier")
            executed.append("bandit")
            if proc.stdout.strip():
                parsed = json.loads(proc.stdout)
                for item in parsed.get("results", []):
                    findings.append(
                        StaticFinding(
                            tool="bandit",
                            rule_id=item.get("test_id", "B000"),
                            severity=item.get("issue_severity", "MEDIUM"),
                            file_path=item.get("filename", ""),
                            line=int(item.get("line_number", 1)),
                            message=item.get("issue_text", ""),
                        )
                    )
        except Exception:
            unavailable.append("bandit")
    else:
        unavailable.append("bandit")

    if shutil.which("semgrep"):
        try:
            proc = guard.run_command(["semgrep", "--config", "auto", "--json", "--quiet", "app"], caller_role="verifier")
            executed.append("semgrep")
            if proc.stdout.strip():
                parsed = json.loads(proc.stdout)
                for item in parsed.get("results", []):
                    findings.append(
                        StaticFinding(
                            tool="semgrep",
                            rule_id=item.get("check_id", "semgrep"),
                            severity=item.get("extra", {}).get("severity", "WARNING"),
                            file_path=item.get("path", ""),
                            line=int(item.get("start", {}).get("line", 1)),
                            message=item.get("extra", {}).get("message", ""),
                        )
                    )
        except Exception:
            unavailable.append("semgrep")
    else:
        unavailable.append("semgrep")

    if shutil.which("pip-audit"):
        req = guard.workspace_root / "requirements.txt"
        if req.exists():
            try:
                proc = guard.run_command(["pip-audit", "-r", "requirements.txt", "-f", "json"], caller_role="verifier")
                executed.append("pip-audit")
                if proc.returncode != 0 and proc.stdout.strip():
                    dep_findings.append(proc.stdout.strip()[:400])
            except Exception:
                unavailable.append("pip-audit")
    else:
        unavailable.append("pip-audit")

    return findings, dep_findings, executed, unavailable


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_call_name(node.value)}.{node.attr}"
    return ""
