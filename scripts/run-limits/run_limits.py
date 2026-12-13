"""Admit and time a planned sequence of trusted local commands."""

import argparse
import json
import os
from pathlib import Path
import queue
import selectors
import signal
import subprocess
import threading
import time


ROLE_SECONDS = {"build": 40 * 60, "check": 30 * 60}
SILENT_SECONDS = 20 * 60
POLL_SECONDS = 0.05
OUTPUT_BLOCK = 65536
METERED_NAMES = {
    "AWS_ACCESS_KEY_ID",
    "AWS_BEARER_TOKEN_BEDROCK",
    "AWS_PROFILE",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
    "ANTHROPIC_AUTH_TOKEN",
    "CODEX_AUTH_TOKEN",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "OPENAI_ACCESS_TOKEN",
}
METERED_SUFFIXES = (
    "_API_KEY", "_API_TOKEN", "_API_SECRET", "_API_KEY_FILE", "_API_KEY_PATH",
)


class Refusal(ValueError):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "usage: run_limits.py PLAN OUTPUT\n")


def fields(value, required, optional=()):
    if type(value) is not dict or not set(required) <= value.keys() <= set(required) | set(optional):
        raise Refusal("invalid_plan_fields")


def unique_fields(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Refusal("duplicate_plan_field")
    return value


def integer(value, minimum):
    if type(value) is not int or value < minimum:
        raise Refusal("invalid_budget")
    return value


def seconds(value, minimum, maximum=float("inf")):
    if type(value) not in (int, float) or not minimum < value <= maximum:
        raise Refusal("invalid_time_limit")
    try:
        duration = float(value)
    except OverflowError:
        raise Refusal("invalid_time_limit") from None
    if duration == float("inf"):
        raise Refusal("invalid_time_limit")
    return duration


def strings(value, minimum=0):
    if type(value) is not list or len(value) < minimum:
        raise Refusal("invalid_plan_values")
    if any(type(item) is not str or not item or "\0" in item for item in value):
        raise Refusal("invalid_plan_values")
    return value


def absolute_path(value):
    if type(value) is not str or "\0" in value or not Path(value).is_absolute():
        raise Refusal("absolute_path_required")
    return Path(value)


def read_plan(source):
    try:
        plan = json.loads(source.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise Refusal("plan_unreadable") from None
    fields(
        plan,
        ("authorized", "network", "account_connectors", "write_root", "cwd",
         "allowed_executables", "budget", "calls"),
        ("metered_env_names",),
    )
    return plan


def prepare_output(root_value, requested_output):
    try:
        root = absolute_path(root_value).resolve(strict=True)
        output = requested_output.parent.resolve(strict=True) / requested_output.name
        if not root.is_dir() or not output.is_relative_to(root) or output == root:
            raise Refusal("output_outside_write_root")
        output.mkdir(mode=0o700)
    except (OSError, RuntimeError):
        raise Refusal("output_unavailable") from None
    return root, output


def admit(plan, root):
    extra_names = {name.upper() for name in strings(plan.get("metered_env_names", []))}
    if any(
        name in METERED_NAMES | extra_names
        or name in {"API_KEY", "API_TOKEN", "API_SECRET"}
        or name.endswith(METERED_SUFFIXES)
        for name in map(str.upper, os.environ.keys())
    ):
        raise Refusal("metered_configuration_present")
    if type(plan["account_connectors"]) is not list:
        raise Refusal("connector_state_required")
    if plan["account_connectors"]:
        raise Refusal("account_connector_present")
    if plan["authorized"] is not True:
        raise Refusal("authorization_required")
    if plan["network"] != "off":
        raise Refusal("offline_environment_required")

    cwd = absolute_path(plan["cwd"]).resolve(strict=True)
    if not cwd.is_relative_to(root) or not cwd.is_dir():
        raise Refusal("working_directory_outside_write_root")
    allowed = set()
    for value in strings(plan["allowed_executables"], minimum=1):
        path = absolute_path(value)
        resolved = path.resolve(strict=True)
        if not resolved.is_file() or not os.access(resolved, os.X_OK):
            raise Refusal("executable_unavailable")
        if path.name == "wk" or resolved.name == "wk":
            raise Refusal("slot_commands_unsupported")
        allowed.add(path)

    budget = plan["budget"]
    fields(budget, ("seconds", "max_attempts", "usage_units", "verification_reserve_seconds"))
    total_seconds = seconds(budget["seconds"], 0)
    verification_seconds = seconds(budget["verification_reserve_seconds"], 0, total_seconds)
    if verification_seconds == total_seconds:
        raise Refusal("invalid_verification_reserve")

    max_attempts = integer(budget["max_attempts"], 1)
    usage_units = integer(budget["usage_units"], 0)
    calls = []
    check_seen = False
    if type(plan["calls"]) is not list or not plan["calls"]:
        raise Refusal("missing_calls")
    for call in plan["calls"]:
        fields(call, ("role", "argv", "usage_units"), ("wall_seconds", "silent_seconds"))
        role = call["role"]
        if type(role) is not str or role not in ROLE_SECONDS:
            raise Refusal("invalid_role")
        if role == "build" and check_seen:
            raise Refusal("build_after_check")
        check_seen = check_seen or role == "check"
        argv = strings(call["argv"], minimum=1)
        if absolute_path(argv[0]) not in allowed:
            raise Refusal("executable_not_authorized")
        units = integer(call["usage_units"], 0)
        wall = seconds(call.get("wall_seconds", ROLE_SECONDS[role]), 0, ROLE_SECONDS[role])
        silent = seconds(call.get("silent_seconds", SILENT_SECONDS), 0, SILENT_SECONDS)
        calls.append((role, argv, units, wall, silent))
    if not check_seen:
        raise Refusal("verification_required")

    return cwd, calls, total_seconds, verification_seconds, max_attempts, usage_units


def exited_by(pid, deadline):
    # EOF can precede exit. An empty selector would sleep through a short deadline.
    # Observe exit without reaping the leader needed for process-group cleanup.
    flags = os.WEXITED | os.WNOWAIT
    if os.waitid(os.P_PID, pid, flags | os.WNOHANG) is not None:
        return time.monotonic() < deadline
    observed = queue.SimpleQueue()

    def wait_for_exit():
        try:
            os.waitid(os.P_PID, pid, flags)
            observed.put(time.monotonic())
        except OSError as error:
            observed.put(error)

    threading.Thread(target=wait_for_exit, daemon=True).start()
    try:
        result = observed.get(timeout=max(0, deadline - time.monotonic()))
    except queue.Empty:
        return False
    if isinstance(result, OSError):
        raise result
    return result < deadline


def monitor(process, stream, started, stop_at, stop_reason, silent_seconds):
    fd = process.stdout.fileno()
    os.set_blocking(fd, False)
    last_activity = started
    with selectors.DefaultSelector() as selector:
        selector.register(fd, selectors.EVENT_READ)
        while True:
            now = time.monotonic()
            silent_at = last_activity + silent_seconds
            deadline = min(stop_at, silent_at)
            if now < deadline and not selector.get_map():
                if exited_by(process.pid, deadline):
                    return "exited", "process_exited"
                now = time.monotonic()
            if now >= deadline:
                return "timeout", stop_reason if stop_at <= silent_at else "silent_deadline"

            for event, _ in selector.select(min(deadline - now, POLL_SECONDS)):
                if time.monotonic() >= deadline:
                    break
                chunk = os.read(event.fd, OUTPUT_BLOCK)
                if chunk:
                    last_activity = time.monotonic()
                    if stream.write(chunk) != len(chunk):
                        raise OSError("incomplete output write")
                else:
                    selector.unregister(event.fd)


def run_call(argv, cwd, log, started, stop_at, stop_reason, silent_seconds):
    with log.open("xb", buffering=0) as stream:
        if time.monotonic() >= stop_at:
            return "timeout", stop_reason, None
        process = subprocess.Popen(
            argv, cwd=cwd, env={}, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
        )
        status = None
        try:
            status, reason = monitor(process, stream, started, stop_at, stop_reason, silent_seconds)
        finally:
            try:
                if status != "exited":
                    # Keep the leader unreaped until after the signal to its private group.
                    os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            finally:
                process.stdout.close()
                process.wait(timeout=1)
    if status == "exited":
        if process.returncode == 0:
            return "done", "process_succeeded", 0
        return "failed", "process_failed", process.returncode
    return status, reason, process.returncode


def save(output, report):
    # The output directory is private and new. Replace a complete checkpoint at each step.
    temporary = output / ".result.tmp"
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output / "result.json")


def run(admission, output, report, started):
    cwd, calls, total, reserve, max_attempts, max_usage = admission
    checks = [call for call in calls if call[0] == "check"]
    check_attempts = len(checks)
    check_usage = sum(call[2] for call in checks)
    deadline = started + total
    if check_attempts > max_attempts:
        return "limit_reached", "verification_attempt_budget"
    if check_usage > max_usage:
        return "limit_reached", "verification_usage_budget"

    for role, argv, units, wall, silent in calls:
        remaining_checks = check_attempts if role == "build" else 0
        remaining_check_usage = check_usage if role == "build" else 0
        if len(report["attempts"]) + 1 + remaining_checks > max_attempts:
            return "limit_reached", "attempt_budget"
        if report["allocated_usage_units"] + units + remaining_check_usage > max_usage:
            return "limit_reached", "usage_budget"
        budget_cutoff = deadline - reserve if role == "build" else deadline
        budget_reason = "verification_time_reserve" if role == "build" else "total_time_budget"
        if time.monotonic() >= budget_cutoff:
            return "limit_reached", budget_reason

        log_name = f"attempt-{len(report['attempts']) + 1:03}.log"
        attempt = {
            "role": role, "status": "running", "reason": "attempt_reserved",
            "usage_units": units, "output": log_name,
        }
        report["attempts"].append(attempt)
        report["allocated_usage_units"] += units
        report.update(status="running", reason="attempt_reserved")
        save(output, report)
        call_started = time.monotonic()
        stop_at = min(call_started + wall, budget_cutoff)
        reason = budget_reason if stop_at == budget_cutoff else "wall_deadline"
        try:
            status, reason, exit_code = run_call(
                argv, cwd, output / log_name, call_started, stop_at, reason, silent,
            )
        except (PermissionError, subprocess.TimeoutExpired):
            status, reason, exit_code = "failed", "call_control_failed", None
        except (OSError, ValueError):
            status, reason, exit_code = "failed", "call_io_error", None
        except KeyboardInterrupt:
            status, reason, exit_code = "failed", "interrupted", None
        attempt.update(
            status=status, reason=reason, exit_code=exit_code,
            elapsed_seconds=round(time.monotonic() - call_started, 6),
        )
        if status != "done":
            return status, reason
        save(output, report)

    report["verification_complete"] = True
    return "done", "all_calls_succeeded"


def evaluate(source, requested_output):
    started = time.monotonic()
    report = {
        "status": "refused", "reason": "admission_pending", "attempts": [],
        "allocated_usage_units": 0, "verification_complete": False,
    }
    output = None
    try:
        plan = read_plan(source)
        root, output = prepare_output(plan["write_root"], requested_output)
        admission = admit(plan, root)
        status, reason = run(admission, output, report, started)
    except Refusal as error:
        status, reason = "refused", error.args[0]
    except (OSError, RuntimeError, ValueError, RecursionError):
        status, reason = "failed", "runner_io_error"
    except KeyboardInterrupt:
        status, reason = "failed", "interrupted"

    report.update(status=status, reason=reason, elapsed_seconds=round(time.monotonic() - started, 6))
    if output is not None:
        try:
            save(output, report)
        except OSError:
            report.update(status="failed", reason="result_write_failed", verification_complete=False)
    return report


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = evaluate(args.plan, args.output)
    print(json.dumps(report))
    return 0 if report["status"] == "done" else 1


if __name__ == "__main__":
    raise SystemExit(main())
