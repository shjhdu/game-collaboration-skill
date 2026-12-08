"""Send an approved text brief through a restricted Antigravity session."""

import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic


AGENT = "game-collaboration-visuals"
PROFILE = """---
name: game-collaboration-visuals
description: Implements game visuals from the supplied brief and code excerpts.
mainAgent: true
subagent: false
excludeDefaultComponents: true
tools: [finish]
commandExecutionPolicy: "off"
inheritMcp: false
inheritCustomizations: false
---

# Game visual implementation

Use the supplied brief and excerpts. Return the requested visual code or review
in your response. Preserve the stated interfaces and file boundaries.
"""
SETTINGS = {
    "allowNonWorkspaceAccess": False,
    "toolPermission": "strict",
    "permissions": {
        "allow": [],
        "deny": [
            "read_file(*)",
            "write_file(*)",
            "command(*)",
            "read_url(*)",
            "execute_url(*)",
            "download_url(*)",
            "mcp(*)",
        ],
    },
}
SAFE_TOOLS = {"finish", "send_message"}


def find_agy():
    local_app_data = os.environ.get("LOCALAPPDATA")
    if os.name == "nt" and local_app_data:
        default_binary = Path(local_app_data) / "agy" / "bin" / "agy.exe"
        if default_binary.is_file():
            return str(default_binary.resolve())
    binary = "agy.exe" if os.name == "nt" else "agy"
    for directory in map(Path, os.get_exec_path()):
        if directory.is_absolute():
            executable = shutil.which(str(directory / binary))
            if executable:
                return str(Path(executable).resolve())
    raise RuntimeError("Antigravity CLI is unavailable.")


def collect_events(pipe, events):
    for line in pipe:
        events.put(line)
    events.put(None)


def read_event(events, timeout):
    line = events.get(timeout=timeout)
    if line is None:
        raise RuntimeError("Antigravity ended before returning the expected event.")
    try:
        event = json.loads(line)
    except json.JSONDecodeError as error:
        raise RuntimeError("Antigravity returned an invalid event.") from error
    if not isinstance(event, dict):
        raise RuntimeError("Antigravity returned an invalid event.")
    return event


def send_prompt(pipe, content):
    message = {"event": "user", "message": {"content": content}}
    pipe.write(json.dumps(message) + "\n")
    pipe.flush()


def check_scope(event, workspace):
    info = event.get("init")
    if event.get("event") != "init" or not isinstance(info, dict):
        raise RuntimeError("Antigravity did not confirm its tool scope. The brief was withheld.")
    tools = info.get("tools")
    if (
        info.get("agent") != AGENT
        or info.get("permission_mode") != "strict"
        or not isinstance(info.get("cwd"), str)
        or os.path.normcase(os.path.normpath(info["cwd"])) != os.path.normcase(str(workspace))
        or not isinstance(tools, list)
        or any(not isinstance(tool, str) or tool not in SAFE_TOOLS for tool in tools)
    ):
        raise RuntimeError("Antigravity reported a different workspace or tool scope. The brief was withheld.")


def read_result(events, timeout):
    deadline = monotonic() + timeout
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise Empty
        event = read_event(events, remaining)
        if event.get("event") == "step_update":
            step = event.get("step_update", {})
            if not isinstance(step, dict) or step.get("subagent_info") or (
                step.get("step_type") == "tool" and step.get("tool_name") != "finish"
            ):
                raise RuntimeError("Antigravity reported unexpected tool activity. The result was discarded.")
        if event.get("event") == "result":
            result = event.get("result", {})
            if not isinstance(result, dict):
                raise RuntimeError("Antigravity returned an invalid result.")
            response = result.get("response")
            if result.get("status") == "SUCCESS" and isinstance(response, str) and response.strip():
                return response
            reason = result.get("error") or result.get("status") or "no response"
            raise RuntimeError(f"Antigravity request failed ({str(reason).splitlines()[0][:240]}).")


def run_session(command, workspace, brief, timeout):
    with subprocess.Popen(
        command,
        cwd=workspace,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    ) as process:
        events = Queue()
        Thread(target=collect_events, args=(process.stdout, events), daemon=True).start()
        try:
            try:
                event = read_event(events, 5)
                bootstrap = False
            except Empty:
                send_prompt(process.stdin, "Reply with READY only.")
                event = read_event(events, min(timeout, 30))
                bootstrap = True
            check_scope(event, workspace)
            if bootstrap:
                read_result(events, timeout)
            send_prompt(process.stdin, brief)
            response = read_result(events, timeout)
            process.stdin.close()
            if process.wait(timeout=10) != 0:
                raise RuntimeError("Antigravity exited before the result could be accepted.")
            return response
        finally:
            if process.poll() is None:
                process.kill()


def run(brief, timeout):
    executable = find_agy()
    temporary = TemporaryDirectory(prefix="game-collaboration-")
    try:
        root = Path(temporary.name).resolve()
        if any((path / ".git").exists() for path in root.parents):
            raise RuntimeError("Use a system temporary directory outside Git repositories.")
        workspace = root / "visuals"
        agent_dir = workspace / ".agents" / "agents"
        agent_dir.mkdir(parents=True)
        (agent_dir / f"{AGENT}.md").write_text(PROFILE, encoding="utf-8")
        settings = root / "settings.json"
        settings.write_text(json.dumps(SETTINGS), encoding="utf-8")
        command = [
            executable,
            "--agent", AGENT,
            "--mode=accept-edits",
            "--disable-slash-commands",
            "--settings", str(settings),
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--print-timeout", f"{timeout}s",
        ]
        return run_session(command, workspace, brief, timeout + 15)
    finally:
        try:
            temporary.cleanup()
        except OSError:
            print("The Antigravity session directory is still in use.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path, help="UTF-8 text approved for Antigravity")
    parser.add_argument("--timeout", type=int, default=300, help="Antigravity timeout in seconds")
    arguments = parser.parse_args()
    if arguments.timeout < 1:
        parser.error("--timeout must be positive")
    try:
        brief = arguments.brief.read_text(encoding="utf-8")
        if not brief.strip():
            raise RuntimeError("The approved brief is empty.")
        response = run(brief, arguments.timeout)
    except (OSError, UnicodeError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    except (Empty, subprocess.TimeoutExpired):
        print("Antigravity timed out. Use the fallback in the plan.", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(response)
    return 0


if __name__ == "__main__":
    sys.exit(main())
