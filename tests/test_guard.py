"""Feeds agy_guard.py the JSON the harness would send and checks its answers.

    python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "gemini", "config", "hooks", "agy_guard.py")


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.script = os.path.join(self.tmp, "agy_guard.py")
        shutil.copy(SOURCE, self.script)
        self.configure()
        self.big = os.path.join(self.tmp, "big.md")
        with open(self.big, "w") as f:
            f.write("# log\n" + "".join(f"- row {i:04d} " + "x" * 80 + "\n" for i in range(330)))
        self.small = os.path.join(self.tmp, "small.py")
        with open(self.small, "w") as f:
            f.write("print('hi')\n")
        self.conv = os.path.join(self.tmp, "brain", "c1")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def configure(self, **overrides):
        cfg = {"state_dir": os.path.join(self.tmp, "state"), "log": False}
        cfg.update(overrides)
        with open(os.path.join(self.tmp, "guard.json"), "w") as f:
            json.dump(cfg, f)

    def run_hook(self, payload):
        raw = payload if isinstance(payload, str) else json.dumps(payload)
        done = subprocess.run([sys.executable, self.script], input=raw, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def pre(self, name, args):
        return self.run_hook({"hookEventName": "PreToolUse", "conversationId": "c1",
                              "toolCall": {"name": name, "args": args}})

    def invoke(self):
        return self.run_hook({"hookEventName": "PreInvocation", "conversationId": "c1"})

    def message(self):
        return self.invoke()["injectSteps"][0]["systemMessage"]["systemMessage"]

    # read_file

    def test_small_read_is_untouched(self):
        self.assertEqual(self.pre("read_file", {"Path": self.small}), {"decision": "allow"})
        self.assertEqual(self.invoke(), {})

    def test_large_read_becomes_preview_with_notice(self):
        answer = self.pre("read_file", {"Path": self.big})
        self.assertEqual(answer["decision"], "allow")
        self.assertEqual(answer["overwrite"]["StartLine"], 1)
        with open(self.big) as f:
            shown = sum(len(l) for l in f.readlines()[:answer["overwrite"]["EndLine"]])
        self.assertLessEqual(shown, 2000)
        text = self.message()
        self.assertTrue(text.startswith("<persisted-output>"))
        self.assertIn("limit: 20000 characters", text)
        self.assertIn(self.big, text)
        self.assertEqual(self.invoke(), {}, "notice is delivered once")

    def test_bounded_range_within_limit_is_allowed(self):
        self.assertEqual(self.pre("read_file", {"Path": self.big, "StartLine": 100, "EndLine": 250}),
                         {"decision": "allow"})

    def test_oversized_range_keeps_its_start(self):
        answer = self.pre("view_file", {"AbsolutePath": self.big, "StartLine": 50, "EndLine": 320})
        self.assertEqual(answer["overwrite"]["StartLine"], 50)
        self.assertIn("Lines 50-320 too large", self.message())

    def test_threshold_is_inclusive(self):
        exact = os.path.join(self.tmp, "exact.txt")
        with open(exact, "w") as f:
            f.write(("y" * 99 + "\n") * 200)  # exactly 20,000 characters
        self.assertEqual(self.pre("read_file", {"Path": exact}), {"decision": "allow"})
        with open(exact, "a") as f:
            f.write("z\n")
        self.assertIn("overwrite", self.pre("read_file", {"Path": exact}))

    def test_batch_notices_are_combined(self):
        self.pre("read_file", {"Path": self.big})
        self.pre("read_file", {"Path": self.big, "StartLine": 2})
        self.assertEqual(self.message().count("too large to return"), 2)

    def test_byte_offset_into_large_file_is_denied(self):
        answer = self.pre("read_file", {"Path": self.big, "ByteOffset": 10})
        self.assertEqual(answer["decision"], "deny")
        near_end = os.path.getsize(self.big) - 500
        self.assertEqual(self.pre("read_file", {"Path": self.big, "ByteOffset": near_end}), {"decision": "allow"})

    def test_binary_missing_and_skill_files_pass(self):
        binary = os.path.join(self.tmp, "img.png")
        with open(binary, "wb") as f:
            f.write(b"\x89PNG\0\0" + b"\1" * 40000)
        self.assertEqual(self.pre("read_file", {"Path": binary}), {"decision": "allow"})
        self.assertEqual(self.pre("read_file", {"Path": "/nope/missing"}), {"decision": "allow"})
        self.assertEqual(self.pre("read_file", {"Path": self.big, "IsSkillFile": True}), {"decision": "allow"})

    def test_lines_are_counted_at_newlines_only(self):
        # read_file numbers lines at "\n" only (checked live), so \f and \r must not start a line.
        odd = os.path.join(self.tmp, "odd.txt")
        with open(odd, "w", newline="") as f:
            f.write("".join(f"{i:04d} " + "a" * 40 + "\f" + "b" * 40 + "\r" + "c" * 10 + "\n" for i in range(300)))
        answer = self.pre("read_file", {"Path": odd})
        with open(odd, newline="") as f:
            lines = f.read().split("\n")
        shown = sum(len(l) + 1 for l in lines[:answer["overwrite"]["EndLine"]])
        self.assertLessEqual(shown, 2000)
        self.assertGreater(shown, 1500, "preview should fill most of preview_chars, not half of it")
        self.assertIn("300 lines", self.message())

    def test_stale_notices_are_dropped(self):
        state = os.path.join(self.tmp, "state")
        os.makedirs(state)
        old = os.path.join(state, "gone.pending.json")
        with open(old, "w") as f:
            json.dump(["old notice"], f)
        os.utime(old, (1, 1))
        self.pre("read_file", {"Path": self.big})
        self.assertFalse(os.path.exists(old))
        self.assertIn("too large", self.message())

    # search_web and sandbox bypass

    def test_search_web_is_denied_with_redirect(self):
        answer = self.pre("search_web", {"query": "x"})
        self.assertEqual(answer["decision"], "deny")
        self.assertIn("search-scrape", answer["reason"])

    def test_sandbox_bypass_asks(self):
        self.assertEqual(self.pre("run_command", {"CommandLine": "ls"}), {"decision": "allow"})
        self.assertEqual(self.pre("run_command", {"CommandLine": "ls", "BypassSandbox": True})["decision"], "ask")
        self.configure(sandbox_bypass_decision="force_ask")
        self.assertEqual(self.pre("run_command", {"CommandLine": "ls", "BypassSandbox": True})["decision"],
                         "force_ask")

    def test_features_can_be_switched_off(self):
        self.configure(read_cap=False, block_search_web=False, ask_on_sandbox_bypass=False)
        self.assertEqual(self.pre("read_file", {"Path": self.big}), {"decision": "allow"})
        self.assertEqual(self.pre("search_web", {"query": "x"}), {"decision": "allow"})
        self.assertEqual(self.pre("run_command", {"CommandLine": "ls", "BypassSandbox": True}),
                         {"decision": "allow"})

    # MCP results

    def post(self, step, size, error=None):
        folder = os.path.join(self.conv, ".system_generated", "steps", str(step))
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "output.txt"), "w") as f:
            f.write("HEADER line\n" + "m" * (size - 12))
        payload = {"hookEventName": "PostToolUse", "conversationId": "c1", "stepIdx": step,
                   "artifactDirectoryPath": self.conv,
                   "toolCall": {"name": "call_mcp_tool",
                                "args": {"ServerName": "search-scrape", "ToolName": "scrape", "Arguments": {}}}}
        if error:
            payload["error"] = error
        return self.run_hook(payload)

    def test_spilled_mcp_result_gets_a_preview(self):
        self.assertEqual(self.post(7, 16000), {})
        text = self.message()
        self.assertIn("Result of search-scrape/scrape too large", text)
        self.assertIn("steps/7/output.txt", text)
        self.assertIn("HEADER line", text)
        self.assertLess(len(text), 3000)

    def test_inline_or_failed_mcp_result_is_silent(self):
        self.post(3, 9000)
        self.post(4, 16000, error="boom")
        self.assertEqual(self.invoke(), {})

    def test_conversation_folder_falls_back_to_transcript_path(self):
        folder = os.path.join(self.conv, ".system_generated", "steps", "9")
        os.makedirs(folder)
        with open(os.path.join(folder, "output.txt"), "w") as f:
            f.write("q" * 20000)
        self.run_hook({"hookEventName": "PostToolUse", "conversationId": "c1", "stepIdx": 9,
                       "transcriptPath": os.path.join(self.conv, ".system_generated", "logs", "transcript.jsonl"),
                       "toolCall": {"name": "read_resource", "args": {"ServerName": "s", "Uri": "u"}}})
        self.assertIn("steps/9/output.txt", self.message())

    # failure handling

    def test_bad_input_fails_open(self):
        self.assertEqual(self.run_hook("not json"), {})
        # A PreToolUse answer must carry a decision: an empty one would deny the call.
        self.assertEqual(self.run_hook('{"hookEventName": "PreToolUse", "toolCall": {"name": "read_'),
                         {"decision": "allow"})
        self.assertEqual(self.run_hook({"hookEventName": "PreToolUse", "toolCall": None}), {"decision": "allow"})
        self.assertEqual(self.run_hook({"hookEventName": "Stop"}), {})


if __name__ == "__main__":
    unittest.main()
