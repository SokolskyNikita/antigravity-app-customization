#!/usr/bin/env python3
"""Start and run an Antigravity app conversation through the app's local API.

Starts a conversation, then sends each message: StartCascade, then SendUserCascadeMessage with the
cascadeConfig the interface sent for an earlier conversation (its first USER_INPUT step's
userConfig). Waits for each turn to finish, then prints the per-call token use and the last reply.

Usage:
  agy_drive.py "message" ["second message" ...]
  agy_drive.py --workspace DIR "message"            # conversation in a project folder
  agy_drive.py --wait 60 "first" "second"           # idle seconds between messages
  agy_drive.py --config-from <conversation> "msg"   # copy the config of that conversation
  agy_drive.py --approve 'read_url(example.com)' "msg"   # answer a matching permission prompt
  agy_drive.py --max-output-bytes 40960 "msg"       # raise the tool output limit for this conversation

A turn that stops on a permission prompt is reported at once, with what it asks for, instead of
waiting for the timeout. --approve PATTERN (repeatable, shell-style wildcards, matched against
"action(target)") allows a matching request once, for that call only; nothing is saved. Any
other request is left waiting in the app window.

By default the config comes from the newest conversation that has one. Capture a fresh one by
sending any message from the app window after changing flags, policy or settings: an old config
keeps the tool list of the launch it came from. Needs the Antigravity app to be running.
"""
import argparse
import fnmatch
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsrpc  # noqa: E402

BRAIN = os.path.join(lsrpc.ROOT, "brain")


def user_config(cascade_id):
    """The cascadeConfig the interface sent with the conversation's first message, or None."""
    t = lsrpc.call("GetCascadeTrajectory", {"cascadeId": cascade_id}).get("trajectory", {})
    for step in t.get("steps", []):
        cfg = step.get("userInput", {}).get("userConfig")
        if cfg:
            return cfg
    return None


def newest_config():
    for path in sorted(glob.glob(f"{BRAIN}/*/"), key=os.path.getmtime, reverse=True)[:30]:
        cfg = user_config(os.path.basename(path.rstrip("/")))
        if cfg:
            return cfg
    sys.exit("No conversation with a stored config found. Send one message from the app window first.")


def resolve(prefix):
    hits = [os.path.basename(p.rstrip("/")) for p in glob.glob(f"{BRAIN}/{prefix}*/")]
    if len(hits) != 1:
        sys.exit(f"{prefix!r} matches {len(hits)} conversations")
    return hits[0]


def pending_permission(traj):
    """(trajectory id, step index, "action(target)") of a step waiting on a permission prompt, or None."""
    t = traj.get("trajectory", {})
    for i, step in enumerate(t.get("steps", [])):
        res = step.get("requestedInteraction", {}).get("permission", {}).get("resource")
        if res and step.get("status") == "CORTEX_STEP_STATUS_WAITING":
            return t.get("trajectoryId"), i, f"{res.get('action')}({res.get('target')})"
    return None


def answer_permission(cid, trajectory_id, step_index, allow):
    """Answer a permission prompt once; no grant is saved."""
    return lsrpc.call("HandleCascadeUserInteraction", {"cascadeId": cid, "interaction": {
        "trajectoryId": trajectory_id, "stepIndex": step_index,
        "permission": {"allow": allow, "scope": "PERMISSION_SCOPE_ONCE"}}})


def send(cid, text, cfg, timeout=900, approve=()):
    before = lsrpc.call("GetCascadeTrajectory", {"cascadeId": cid}).get("numTotalSteps", 0)
    r = lsrpc.call("SendUserCascadeMessage",
                   {"cascadeId": cid, "items": [{"text": text}], "cascadeConfig": cfg}, timeout=timeout)
    if "HTTP" in r:
        sys.exit(f"SendUserCascadeMessage failed: {r}")
    start = time.time()
    while time.time() - start < timeout:
        s = lsrpc.call("GetCascadeTrajectory", {"cascadeId": cid})
        if s.get("status") == "CASCADE_RUN_STATUS_IDLE" and s.get("numTotalSteps", 0) > before + 1:
            return s
        ask = pending_permission(s)
        if ask:
            trajectory_id, index, what = ask
            if not any(fnmatch.fnmatch(what, pat) for pat in approve):
                sys.exit(f"Waiting for approval in the app window: {what} (step {index}). "
                         f"Rerun with --approve '{what}' to allow it once.")
            r = answer_permission(cid, trajectory_id, index, True)
            print(f"approved once: {what}" + (f" -> {r}" if r else ""), flush=True)
        time.sleep(2)
    sys.exit(f"Turn did not finish in {timeout} s (it may be waiting for approval in the app window)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("messages", nargs="+")
    ap.add_argument("--workspace", help="project folder for the conversation")
    ap.add_argument("--wait", type=int, default=0, help="idle seconds between messages")
    ap.add_argument("--config-from", help="conversation id or prefix to copy the config from")
    ap.add_argument("--max-output-bytes", type=int, metavar="N",
                    help="tool output limit for this conversation (the harness default is 10240)")
    ap.add_argument("--approve", action="append", default=[], metavar="PATTERN",
                    help="allow once a permission request matching this action(target) pattern")
    a = ap.parse_args()

    cfg = user_config(resolve(a.config_from)) if a.config_from else newest_config()
    if a.max_output_bytes:  # the harness default is 10240; only a scripted conversation can set it
        tools = cfg["plannerConfig"].setdefault("toolConfig", {})
        tools["toolOutput"] = {"maxOutputBytes": a.max_output_bytes}  # command output
        tools.setdefault("mcp", {})["maxOutputBytes"] = a.max_output_bytes  # MCP results have their own limit
    body = {"source": "CORTEX_TRAJECTORY_SOURCE_CASCADE_CLIENT"}
    if a.workspace:
        body["workspaceUris"] = ["file://" + os.path.abspath(a.workspace)]
    cid = lsrpc.call("StartCascade", body).get("cascadeId") or sys.exit("StartCascade failed")
    print("conversation", cid, flush=True)

    s = None
    for i, text in enumerate(a.messages):
        if i and a.wait:
            time.sleep(a.wait)
        s = send(cid, text, cfg, approve=a.approve)

    log = f"{BRAIN}/{cid}/.system_generated/logs/transcript_full.jsonl"
    last = ""
    for line in open(log):
        d = json.loads(line)
        if d.get("type") == "PLANNER_RESPONSE":
            print(f"call {d['created_at']}  input {d.get('input_tokens')}  cache {d.get('cache_read_tokens')}  "
                  f"output {d.get('output_tokens')}")
            last = d.get("content") or last
    print("\n" + last)


if __name__ == "__main__":
    main()
