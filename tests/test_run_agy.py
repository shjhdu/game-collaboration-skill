"""Offline tests for the two-turn handoff and the real local hook."""

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from scripts import run_agy as runner


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.workspace = self.root / "visuals"
        self.files = runner.prepare_session(self.workspace, "sample")
        self.info = {
            "agent": "sample", "cwd": str(self.workspace),
            "permission_mode": "strict", "tools": sorted(runner.CLI_CATALOG),
        }
        self.receipt = {
            "hookEventName": "SessionStart", "conversationId": "one",
            "rootConversationId": "one", "cwd": str(self.workspace),
            "workspacePaths": [str(self.workspace)], "lastUserInput": "private input",
        }
        self.first = {"conversation_id": "one", "status": "SUCCESS", "response": "READY\n"}
        self.last = dict(self.first, response="visual result")
        self.messages = []

    def hook(self, action, payload):
        command = [sys.executable, "-I", "-S", str(self.root / "agy_guard.py"), action]
        result = subprocess.run(command, input=payload, capture_output=True, check=True, timeout=10)
        return json.loads(result.stdout)

    def start(self):
        self.assertEqual(self.hook("start", json.dumps(self.receipt).encode()), {})
        self.assertNotIn("private input", (self.root / "started.json").read_text(encoding="utf-8"))

    def session(self, brief="approved", before=(), after=()):
        events = [
            {"event": "init", "conversation_id": "one", "init": self.info},
            *before, {"event": "result", "result": self.first},
            *after, {"event": "result", "result": self.last},
        ]
        process = MagicMock()
        process.__enter__.return_value = process
        process.stdout = io.StringIO("".join(json.dumps(event) + "\n" for event in events))
        process.stdin.write.side_effect = lambda line: self.messages.append(json.loads(line)["message"]["content"])
        process.wait.return_value = 0
        with patch.object(runner.subprocess, "Popen", return_value=process):
            return runner.run_session(["agy"], self.workspace, brief, 1, "sample", self.files)

    def withheld(self, reason, **kwargs):
        self.messages.clear()
        with self.assertRaisesRegex(RuntimeError, "Brief withheld.*" + reason):
            self.session(**kwargs)
        self.assertEqual(self.messages, [runner.PROBE])

    def test_catalog_requires_receipt_and_allows_text_handoff(self):
        self.withheld("SessionStart")
        self.start()
        self.messages.clear()
        self.assertEqual(self.session(), "visual result")
        self.assertEqual(self.messages, [runner.PROBE, "approved"])

    def test_check_only_does_not_send_second_message(self):
        self.start()
        self.assertIn("OK", self.session(brief=None))
        self.assertEqual(self.messages, [runner.PROBE])

    def test_scoped_tool_list_still_works(self):
        self.start()
        self.info["tools"] = []
        self.assertEqual(self.session(), "visual result")

    def test_init_mismatches(self):
        self.start()
        for field, bad_value, reason in [
            ("agent", "default", "agent"), ("cwd", str(self.root), "cwd"),
            ("permission_mode", "always-proceed", "strict"),
            ("tools", None, "malformed"), ("tools", [123], "malformed"),
            ("tools", ["run_command"], "Unrecognized"),
            ("tools", ["finish", "finish"], "Unrecognized"),
            ("tools", self.info["tools"][:-1] + ["unknown"], "Unrecognized"),
        ]:
            with self.subTest(field=field, value=bad_value), patch.dict(self.info, {field: bad_value}):
                self.withheld(reason)

    def test_wrong_conversation_or_mounted_folder(self):
        for field, value in [
            ("conversationId", "two"), ("rootConversationId", "parent"),
            ("workspacePaths", [str(self.workspace), str(self.root)]), ("cwd", str(self.root)),
        ]:
            with self.subTest(field=field), patch.dict(self.receipt, {field: value}):
                (self.root / "started.json").write_text(json.dumps(self.receipt), encoding="utf-8")
                self.withheld("hook reported")

    def test_changed_profile_blocks_handoff(self):
        self.start()
        profile = self.workspace / ".agents" / "agents" / "sample.md"
        profile.write_text("tools: [read_file]", encoding="utf-8")
        self.withheld("configuration changed")

    def test_deny_hook_handles_invalid_input_and_sets_block_flag(self):
        self.start()
        for payload in (b'{"hookEventName":"PreToolUse"}', b"invalid"):
            self.assertEqual(self.hook("deny", payload)["decision"], "deny")
        self.withheld("blocked tool")

    def test_unexpected_step_or_different_conversation(self):
        self.start()
        for extra in ({"step_type": "tool"}, {"tool_info": {}}, {"subagent_info": {}}):
            step = {"step_type": "agent_response", "conversation_id": "one", **extra}
            self.withheld("activity", before=[{"event": "step_update", "step_update": step}])
        self.first["conversation_id"] = "two"
        self.withheld("changed conversation")

    def test_unready_or_failed_probe(self):
        self.start()
        self.first["response"] = "wrong"
        self.withheld("READY")
        self.first.update(status="ERROR", error="quota exceeded")
        self.withheld("quota exceeded")

    def test_post_handoff_tool_activity_discards_result(self):
        self.start()
        step = {"conversation_id": "one", "step_type": "tool", "tool_name": "read_file"}
        with self.assertRaisesRegex(RuntimeError, "Result discarded.*activity"):
            self.session(after=[{"event": "step_update", "step_update": step}])
        self.assertEqual(self.messages, [runner.PROBE, "approved"])

    def test_brief_accepts_regular_utf8_with_or_without_bom(self):
        path = self.root / "brief.txt"
        for encoding in ("utf-8", "utf-8-sig"):
            path.write_text("配色方案", encoding=encoding)
            self.assertEqual(runner.read_brief(path), "配色方案")

    def test_brief_rejects_indirect_or_empty_input_before_cli_start(self):
        path = self.root / "brief.txt"
        path.write_text("  ", encoding="utf-8")
        for candidate in (path, self.workspace, self.workspace / ".." / path.name):
            with self.subTest(candidate=candidate), patch.object(runner, "run") as run:
                with patch.object(sys, "argv", ["runner", str(candidate)]), patch("sys.stderr", io.StringIO()):
                    self.assertEqual(runner.main(), 1)
                run.assert_not_called()

    def test_brief_rejects_hard_links(self):
        source = self.root / "data.txt"
        source.write_text("unapproved", encoding="utf-8")
        link = self.root / "brief.txt"
        os.link(source, link)
        with self.assertRaisesRegex(RuntimeError, "single link"):
            runner.read_brief(link)

    def test_brief_rejects_redirected_path(self):
        path = self.root / "brief.txt"
        path.write_text("unapproved", encoding="utf-8")
        with patch.object(Path, "resolve", return_value=self.root / "elsewhere"):
            with self.assertRaisesRegex(RuntimeError, "links or junctions"):
                runner.read_brief(path)

    def test_error_messages_omit_provider_details(self):
        self.first.update(status="ERROR", error="quota exceeded for private-account")
        with self.assertRaisesRegex(RuntimeError, "quota exceeded") as failure:
            self.session()
        self.assertNotIn("private-account", str(failure.exception))
        self.assertEqual(self.messages, [runner.PROBE])

    def test_error_after_brief_omits_reflected_content(self):
        self.start()
        self.last.update(status="ERROR", error="private project brief")
        with self.assertRaisesRegex(RuntimeError, "Result discarded") as failure:
            self.session(brief="private project brief")
        self.assertNotIn("private project brief", str(failure.exception))


if __name__ == "__main__":
    unittest.main()
