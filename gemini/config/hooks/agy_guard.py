#!/usr/bin/env python3
"""agy-guard: hooks that fix how Antigravity returns large or risky tool calls.

One script serves every hook event in hooks.json:

  PreToolUse   read_file    Reads over `threshold_chars` are narrowed to a
                            `preview_chars` head by rewriting StartLine/EndLine,
                            and a notice is queued (same rule as cm-proxy).
               search_web   Denied, with a pointer to the preferred tools.
               run_command  A call with BypassSandbox asks the user first.
  PostToolUse  call_mcp_tool, read_resource
                            When the harness spilled the result to disk it
                            shows the model only a path; queue a notice with a
                            preview of that file.
  PreInvocation             Deliver queued notices as one system message.

A hook cannot change a tool's result, so notices travel as a system message on
the model's next call. Every path fails open: on any error the tool call runs
exactly as the model asked.

Settings come from guard.json next to this script; see DEFAULTS.
"""
import json
import os
import sys
import time

DEFAULTS = {
    "read_cap": True,
    "mcp_notice": True,
    "block_search_web": True,
    "ask_on_sandbox_bypass": True,
    # "ask" honours the user's Always Allow choices; "force_ask" prompts every time.
    "sandbox_bypass_decision": "ask",
    "threshold_chars": 20000,
    "preview_chars": 2000,
    "mcp_spill_bytes": 10240,
    "search_web_message": "search_web returns an unverified summary, not sources. Use the search-scrape MCP "
                          "(search, then scrape) for web research, and the gh CLI for anything on GitHub.",
    "state_dir": "/tmp/agy-guard",
    "log": True,
}
HINT = ("Search the file or read a bounded range (StartLine/EndLine); for JSON, extract selected fields. "
        "Reading the whole file will be cut again.")
READ_TOOLS = {"read_file", "view_file"}
MCP_TOOLS = {"call_mcp_tool", "read_resource"}
EVENT = None
RAW = ""
STALE_SECONDS = 24 * 3600  # pending notices older than this belong to finished conversations


def settings():
    cfg = dict(DEFAULTS)
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.json")) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def reply(cfg, payload, obj):
    if cfg["log"]:
        try:
            os.makedirs(cfg["state_dir"], exist_ok=True)
            path = os.path.join(cfg["state_dir"], "guard.log")
            if os.path.exists(path) and os.path.getsize(path) > 1_000_000:
                os.remove(path)
            call = payload.get("toolCall") or {}
            with open(path, "a") as f:
                f.write(json.dumps({
                    "event": EVENT, "tool": call.get("name"), "args": sorted(call.get("args") or {}),
                    "step": payload.get("stepIdx"), "conversation": (payload.get("conversationId") or "")[:8],
                    "result": {k: (v if k != "injectSteps" else len(v)) for k, v in obj.items() if k != "reason"},
                }) + "\n")
        except OSError:
            pass
    print(json.dumps(obj))
    sys.exit(0)


def size(n):
    return f"{n / 1024:.1f}KB" if n >= 1024 else f"{n} bytes"


def split_lines(text):
    """Lines with their endings, split at "\n" only, the way read_file numbers them.

    str.splitlines() also breaks at \r, form feeds and other separators, which would make
    the hook's line numbers disagree with the tool's (checked live: read_file counts only \n).
    """
    parts = text.split("\n")
    lines = [p + "\n" for p in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def head(text, limit):
    """Up to `limit` characters, cut back to the last line break when one exists."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    newline = cut.rfind("\n")
    return cut[:newline] if newline > 0 else cut


# ---- notice queue -----------------------------------------------------------

def queue_path(cfg, conversation):
    return os.path.join(cfg["state_dir"], f"{conversation or 'unknown'}.pending.json")


def drop_stale(cfg):
    now = time.time()
    for name in os.listdir(cfg["state_dir"]):
        path = os.path.join(cfg["state_dir"], name)
        try:
            if name.endswith(".pending.json") and now - os.path.getmtime(path) > STALE_SECONDS:
                os.remove(path)
        except OSError:
            pass


def queue_add(cfg, conversation, notice):
    os.makedirs(cfg["state_dir"], exist_ok=True)
    drop_stale(cfg)
    path = queue_path(cfg, conversation)
    try:
        notices = json.load(open(path))
    except (OSError, ValueError):
        notices = []
    notices.append(notice)
    tmp = f"{path}.{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(notices, f)
    os.replace(tmp, path)


def queue_take(cfg, conversation):
    path = queue_path(cfg, conversation)
    try:
        notices = json.load(open(path))
        os.remove(path)
        return notices
    except (OSError, ValueError):
        return []


# ---- handlers ---------------------------------------------------------------

def pre_invocation(cfg, payload):
    notices = queue_take(cfg, payload.get("conversationId"))
    if not notices:
        return {}
    body = "\n\n".join(notices)
    return {"injectSteps": [{"systemMessage": {
        "systemMessage": f"<persisted-output>\n{body}\n\n{HINT}\n</persisted-output>"}}]}


def read_cap(cfg, payload, args):
    path_key = next((k for k in ("Path", "AbsolutePath") if args.get(k)), None)
    if not path_key or args.get("IsSkillFile"):
        return {"decision": "allow"}
    path = args[path_key]
    with open(path, "rb") as f:
        data = f.read()
    if b"\0" in data[:4096]:
        return {"decision": "allow"}  # image, pdf, audio: not text

    limit = cfg["threshold_chars"]
    if args.get("ByteOffset"):
        # The read starts mid-file and has no length argument we could shorten.
        rest = len(data) - int(args["ByteOffset"])
        if rest <= limit or args.get("EndLine"):
            return {"decision": "allow"}
        return {"decision": "deny",
                "reason": f"Reading from ByteOffset would return {rest} characters (limit: {limit}). "
                          f"Use StartLine/EndLine for a bounded range instead, or search the file."}

    lines = split_lines(data.decode("utf-8", "replace"))
    start = max(int(args.get("StartLine") or 1), 1)
    end = min(int(args.get("EndLine") or len(lines)), len(lines))
    wanted = lines[start - 1:end]
    total = sum(len(l) for l in wanted)
    if total <= limit:
        return {"decision": "allow"}

    kept, shown = 0, 0
    for line in wanted:
        if shown + len(line) > cfg["preview_chars"] and kept:
            break
        shown += len(line)
        kept += 1
    new_end = start + kept - 1
    what = "File" if start == 1 and end == len(lines) else f"Lines {start}-{end}"
    queue_add(cfg, payload.get("conversationId"),
              f"{what} too large to return ({total} characters; limit: {limit} characters; "
              f"{size(len(data))} file, {len(lines)} lines). read_file returned only a preview, lines "
              f"{start}-{new_end}. Full text is at: {path}")
    return {"decision": "allow", "overwrite": {"StartLine": start, "EndLine": new_end}}


def conversation_dir(payload):
    folder = payload.get("artifactDirectoryPath")
    if not folder and payload.get("transcriptPath"):
        folder = os.path.dirname(os.path.dirname(os.path.dirname(payload["transcriptPath"])))
    return os.path.expanduser(folder) if folder else None


def mcp_notice(cfg, payload, call):
    if payload.get("error") or payload.get("stepIdx") is None:
        return
    folder = conversation_dir(payload)
    if not folder:
        return
    path = os.path.join(folder, ".system_generated", "steps", str(payload["stepIdx"]), "output.txt")
    if not os.path.exists(path) or os.path.getsize(path) <= cfg["mcp_spill_bytes"]:
        return  # returned inline; the model already has it
    with open(path, "rb") as f:
        data = f.read()
    if b"\0" in data[:4096]:
        return
    text = data.decode("utf-8", "replace")
    args = call.get("args") or {}
    label = "/".join(str(args[k]) for k in ("ServerName", "ToolName") if args.get(k)) or call.get("name")
    queue_add(cfg, payload.get("conversationId"),
              f"Result of {label} too large to return ({len(text)} characters; limit: about "
              f"{cfg['mcp_spill_bytes']} bytes; {size(len(data))}). Full received text saved to: {path}\n"
              f"Preview (up to {cfg['preview_chars']} characters from beginning):\n"
              f"{head(text, cfg['preview_chars'])}\n...")


def main():
    global EVENT, RAW
    RAW = sys.stdin.read()
    payload = json.loads(RAW)
    EVENT = payload.get("hookEventName")
    cfg = settings()
    call = payload.get("toolCall") or {}
    name, args = call.get("name"), call.get("args") or {}

    if EVENT == "PreInvocation":
        reply(cfg, payload, pre_invocation(cfg, payload))

    if EVENT == "PostToolUse":
        if cfg["mcp_notice"] and name in MCP_TOOLS:
            mcp_notice(cfg, payload, call)
        reply(cfg, payload, {})

    if EVENT == "PreToolUse":
        if name in READ_TOOLS and cfg["read_cap"]:
            reply(cfg, payload, read_cap(cfg, payload, args))
        if name == "search_web" and cfg["block_search_web"]:
            reply(cfg, payload, {"decision": "deny", "reason": cfg["search_web_message"]})
        if name == "run_command" and cfg["ask_on_sandbox_bypass"] and args.get("BypassSandbox") in (True, "true"):
            reply(cfg, payload, {"decision": cfg["sandbox_bypass_decision"],
                                 "reason": "This command asks to run outside the terminal sandbox."})
        reply(cfg, payload, {"decision": "allow"})

    reply(cfg, payload, {})


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        # Fail open. A PreToolUse hook must answer with a decision (an empty answer is a denial),
        # so when the input could not be parsed, look for the event name in the raw text.
        pre_tool = EVENT == "PreToolUse" or (EVENT is None and "PreToolUse" in RAW)
        print(json.dumps({"decision": "allow"} if pre_tool else {}))
