"""Send an approved text brief through a restricted Antigravity session."""

import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
from secrets import token_hex
import shlex
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic


AGENT = "game-collaboration-visuals"
PROFILE = """---
name: {agent}
description: Implements game visuals from the supplied brief and code excerpts.
mainAgent: true
subagent: false
excludeDefaultComponents: true
tools: []
hooks: [//.agents/visual-guard.json]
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
# agy 1.5.31 reports this same registry for tools: [] and tools: [read_file].
# Recognize only the exact catalog. This is NOT a list of permitted actions.
CLI_CATALOG = frozenset("""
ask_custom_permission ask_permission ask_question browser_click_element
browser_drag_pixel_to_pixel browser_get_dom browser_get_network_request browser_input
browser_list_network_requests browser_mouse_down browser_mouse_up browser_move_mouse
browser_press_key browser_refresh_page browser_resize_window browser_scroll
browser_scroll_dom browser_select_option browser_subagent call_mcp_tool
capture_browser_console_logs capture_browser_screenshot click_browser_pixel command_status
define_subagent delete_knowledge execute_browser_javascript find_by_name finish
generate_image grep_search invoke_subagent list_browser_pages list_dir list_permissions
list_plugin_accounts list_resources manage_inbox manage_subagents manage_task
multi_replace_file_content notebook_edit notebook_execution open_browser_url
read_browser_page read_resource read_url_content replace_file_content run_command
run_workflow schedule search_marketplace search_web sed_file send_command_input
send_message view_file wait wait_5_seconds write_to_file
""".split())
PROBE = "Reply with READY only."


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
    raise RuntimeError("Antigravity CLI not found. Install agy and check 'agy --version'.")


def hook_command(script):
    # Hook commands are shell strings. Only use local paths, never brief content.
    args = [sys.executable, "-I", "-S", str(script)]
    if os.name == "nt":
        if any(not (c.isalnum() or c in " :._\\-/") for arg in args for c in arg):
            raise RuntimeError("Unsupported shell character in Python or temporary path.")
        return subprocess.list2cmdline(args)
    return shlex.join(args)


def prepare_session(workspace, agent):
    root = workspace.parent
    config = workspace / ".agents"
    (config / "agents").mkdir(parents=True)
    guard = root / "agy_guard.py"
    command = hook_command(guard)
    # Only this profile loads visual-guard.json. It is not an auto-discovered
    # hooks.json, so a default agent cannot produce an incidental start receipt.
    hooks = {
        "text-only": {
            "enabled": True,
            "SessionStart": [{"command": command + " start"}],
            "PreToolUse": [{"matcher": "*", "hooks": [{"command": command + " deny"}]}],
        }
    }
    files = {
        guard: Path(__file__).with_name("agy_guard.py").read_bytes(),
        root / "settings.json": json.dumps(SETTINGS).encode(),
        config / "visual-guard.json": json.dumps(hooks).encode(),
        config / "agents" / f"{agent}.md": PROFILE.format(agent=agent).encode(),
    }
    for path, data in files.items():
        path.write_bytes(data)
    return files


def collect_events(pipe, events):
    try:
        for line in pipe:
            events.put(line)
    finally:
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


def same_path(value, workspace):
    return (
        isinstance(value, str)
        and os.path.isabs(value)
        and os.path.normcase(os.path.normpath(value)) == os.path.normcase(str(workspace))
    )


def check_scope(event, workspace, agent):
    info = event.get("init")
    if event.get("event") != "init" or not isinstance(info, dict):
        if event.get("event") == "result":
            request_failed(event.get("result"))
        raise RuntimeError("Missing Antigravity init event.")
    conversation = event.get("conversation_id")
    if not isinstance(conversation, str) or not conversation:
        raise RuntimeError("Missing Antigravity conversation ID.")
    if info.get("agent") != agent:
        raise RuntimeError("Antigravity did not select the temporary visual agent.")
    if info.get("permission_mode") != "strict":
        raise RuntimeError("Antigravity permission_mode must be strict.")
    if not same_path(info.get("cwd"), workspace):
        raise RuntimeError("Antigravity cwd does not match the temporary workspace.")
    tools = info.get("tools")
    if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools):
        raise RuntimeError("Missing or malformed Antigravity init.tools.")
    names = set(tools)
    if len(tools) != len(names) or (
        not names <= {"finish", "send_message"} and names != CLI_CATALOG
    ):
        raise RuntimeError(
            f"Unrecognized Antigravity init.tools ({len(tools)} entries, "
            f"{len(names - CLI_CATALOG)} unknown). Check 'agy --version' and the CLI catalog."
        )
    return conversation


def check_guard(workspace, conversation, files):
    root = workspace.parent
    try:
        receipt = json.loads((root / "started.json").read_bytes())
    except (OSError, ValueError) as error:
        raise RuntimeError("Missing or invalid SessionStart receipt from the visual agent.") from error
    if not isinstance(receipt, dict) or any(
        receipt.get(key) != conversation for key in ("conversationId", "rootConversationId")
    ):
        raise RuntimeError("The visual agent hook reported a different conversation.")
    paths = receipt.get("workspacePaths")
    if not (
        isinstance(paths, list) and len(paths) == 1
        and same_path(paths[0], workspace) and same_path(receipt.get("cwd"), workspace)
    ):
        raise RuntimeError("The visual agent hook reported different workspace paths.")
    if (root / "blocked").exists():
        raise RuntimeError("The visual agent attempted a blocked tool call.")
    if any(path.is_symlink() or path.read_bytes() != data for path, data in files.items()):
        raise RuntimeError("The visual agent configuration changed during the session.")


def request_failed(result):
    if not isinstance(result, dict):
        raise RuntimeError("Antigravity returned an invalid result.")
    # Diagnostics from a provider may include local paths or account details.
    error = str(result.get("error") or result.get("status") or "").lower()
    for reason, markers in (
        ("quota exceeded", ("quota", "rate limit", "resource_exhausted", "429")),
        ("authentication required", ("login", "sign in", "unauthenticated", "401")),
        ("region unavailable", ("region", "country")),
        ("temporary agent unavailable", ("unknown agent",)),
        ("timeout", ("timed out", "timeout")),
    ):
        if any(marker in error for marker in markers):
            raise RuntimeError(f"Antigravity request failed ({reason}).")
    raise RuntimeError("Antigravity request failed. Check the CLI locally.")


def read_result(events, timeout, conversation, *, preflight=False):
    deadline = monotonic() + timeout
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise Empty
        event = read_event(events, remaining)
        kind = event.get("event")
        if kind not in ("step_update", "result") or not isinstance(event.get(kind), dict):
            raise RuntimeError("Unexpected Antigravity stream event.")
        data = event[kind]
        if kind == "result" and data.get("status") != "SUCCESS":
            if preflight:
                request_failed(data)
            # Provider errors can echo parts of a submitted brief.
            raise RuntimeError("The CLI reported an unsuccessful request.")
        if data.get("conversation_id") != conversation:
            raise RuntimeError("Antigravity changed conversation during the session.")
        if kind == "step_update":
            if (
                data.get("step_type") not in ("user_input", "agent_response", "checkpoint")
                or any(key in data for key in ("tool_name", "tool_info", "subagent_info"))
            ):
                raise RuntimeError("Unexpected Antigravity tool, subagent or step activity.")
        else:
            response = data.get("response")
            if not isinstance(response, str) or not response.strip():
                raise RuntimeError("Antigravity returned an empty response.")
            return response


def run_session(command, workspace, brief, timeout, agent, files):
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
        sent = False
        try:
            # A fixed, project-free first turn starts the profile-specific hook.
            send_prompt(process.stdin, PROBE)
            event = read_event(events, min(timeout, 30))
            conversation = check_scope(event, workspace, agent)
            if read_result(events, timeout, conversation, preflight=True).strip() != "READY":
                raise RuntimeError("Antigravity did not return the expected READY response.")
            check_guard(workspace, conversation, files)
            if brief is None:
                count = len(event["init"]["tools"])
                response = (
                    f"OK: strict, verified visual agent and workspace, {count} init.tools entries, "
                    "no tool activity. No project brief sent."
                )
            else:
                sent = True
                send_prompt(process.stdin, brief)
                response = read_result(events, timeout, conversation)
            process.stdin.close()
            if process.wait(timeout=10) != 0:
                raise RuntimeError("Antigravity exited before the result could be accepted.")
            check_guard(workspace, conversation, files)
            return response
        except (OSError, RuntimeError, Empty, subprocess.TimeoutExpired) as error:
            reason = "Timed out." if isinstance(error, (Empty, subprocess.TimeoutExpired)) else str(error)
            if sent:
                raise RuntimeError(f"Antigravity handoff started. Result discarded. {reason}") from error
            raise RuntimeError(f"Antigravity preflight failed. Brief withheld. {reason}") from error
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
        agent = f"{AGENT}-{token_hex(6)}"
        files = prepare_session(workspace, agent)
        settings = root / "settings.json"
        command = [
            executable,
            "--agent", agent,
            "--mode=accept-edits",
            "--disable-slash-commands",
            "--settings", str(settings),
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--print-timeout", f"{timeout}s",
        ]
        return run_session(command, workspace, brief, timeout + 15, agent, files)
    finally:
        try:
            temporary.cleanup()
        except OSError:
            print("The Antigravity session directory is still in use.", file=sys.stderr)


def read_brief(path):
    # Check the selected file and its parents before starting any external process.
    if ".." in path.parts:
        raise RuntimeError("Provide the direct path to the approved brief.")
    path = path.absolute()
    if path.resolve(strict=True) != path or path.is_symlink():
        raise RuntimeError("The brief path must not contain links or junctions.")
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise RuntimeError("The brief must be a regular file with a single link.")
    with path.open("rb") as stream:
        if not os.path.samestat(metadata, os.fstat(stream.fileno())):
            raise RuntimeError("The approved brief changed before it could be opened.")
        brief = stream.read().decode("utf-8-sig")
    if not brief.strip():
        raise RuntimeError("The approved brief is empty.")
    return brief


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path, nargs="?", help="UTF-8 text approved for Antigravity")
    parser.add_argument("--check", action="store_true", help="Run a live check without a project brief")
    parser.add_argument("--timeout", type=int, default=300, help="Antigravity timeout in seconds")
    arguments = parser.parse_args()
    if arguments.check == (arguments.brief is not None):
        parser.error("provide a brief or --check, exclusively")
    if arguments.timeout < 1:
        parser.error("--timeout must be positive")
    try:
        brief = None if arguments.check else read_brief(arguments.brief)
        response = run(brief, arguments.timeout)
    except (OSError, UnicodeError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(response)
    return 0


if __name__ == "__main__":
    sys.exit(main())
