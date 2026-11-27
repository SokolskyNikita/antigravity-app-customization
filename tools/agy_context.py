#!/usr/bin/env python3
"""Context breakdown for an Antigravity app conversation.

Asks the running Antigravity language server for the token breakdown it
computed for the conversation's latest model call, and prints it like the
context panel in Claude Code.

Usage:
  agy_context.py                 # most recently active conversation
  agy_context.py <conversation>  # a conversation id (or unique prefix)
  agy_context.py -n 15           # show the 15 largest messages (default 10)
  agy_context.py --json          # raw breakdown as JSON

Read-only. Needs the Antigravity app to be running.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsrpc  # noqa: E402

ROOT = lsrpc.ROOT
DEFAULT_WINDOW = 1_048_576


def server():
    return lsrpc.conn()


def call(info, method, body):
    try:
        reply = lsrpc.call(method, body, info=info)
    except OSError as e:
        sys.exit(f"{method} failed: {e}")
    if "HTTP" in reply:
        sys.exit(f"{method} failed: HTTP {reply['HTTP']} {reply['body'][:200]}")
    return reply


def pick_conversation(arg):
    dirs = [d for d in glob.glob(f"{ROOT}/brain/*") if os.path.isdir(d)]
    if arg:
        hits = [d for d in dirs if os.path.basename(d).startswith(arg)]
        if len(hits) != 1:
            sys.exit(f"'{arg}' matches {len(hits)} conversations.")
        return os.path.basename(hits[0])

    def last_write(d):
        t = f"{d}/.system_generated/logs/transcript.jsonl"
        return os.path.getmtime(t) if os.path.exists(t) else 0

    dirs = [d for d in dirs if last_write(d)]
    if not dirs:
        sys.exit("No conversations with a transcript found.")
    return os.path.basename(max(dirs, key=last_write))


def tool_labels(cid):
    """Map a tool-result step index to 'tool: target', from the local transcript."""
    labels = {}
    path = f"{ROOT}/brain/{cid}/.system_generated/logs/transcript_full.jsonl"
    if not os.path.exists(path):
        return labels
    for line in open(path):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for k, tc in enumerate(row.get("tool_calls") or []):
            a = tc.get("args") or {}
            target = a.get("Path") or a.get("CommandLine") or a.get("query") or a.get("focus") or ""
            target = " ".join(str(target).split())
            if "/" in target and not " " in target:
                target = ".../" + "/".join(target.split("/")[-2:])
            labels[row["step_index"] + k + 1] = f"{tc.get('name')}: {target}"[:70]
    return labels


def k(n):
    return f"{n / 1000:.1f}K" if n >= 1000 else str(n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("conversation", nargs="?")
    ap.add_argument("-n", type=int, default=10, help="how many of the largest messages to list")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    info = server()
    cid = pick_conversation(args.conversation)
    meta = call(info, "GetCascadeTrajectoryGeneratorMetadata", {"cascadeId": cid}).get("generatorMetadata") or []
    calls = [m["chatModel"] for m in meta if m.get("chatModel", {}).get("chatStartMetadata", {}).get("contextWindowMetadata")]
    if not calls:
        sys.exit(f"Conversation {cid} has no model calls with a context breakdown yet.")
    last = calls[-1]
    cwm = last["chatStartMetadata"]["contextWindowMetadata"]
    if args.json:
        print(json.dumps(cwm, indent=1))
        return

    groups = cwm.get("tokenBreakdown", {}).get("groups", [])
    window = int(cwm.get("maxContextTokens") or DEFAULT_WINDOW)
    rows, messages = [], []
    for g in groups:
        if g.get("type") == "TOKEN_TYPE_CHAT_MESSAGES":
            messages = g.get("children", [])
        else:
            rows.append((g["name"], int(g.get("numTokens", 0))))

    kinds = {"USER_INPUT": "User messages", "PLANNER_RESPONSE": "Agent responses",
             "GENERIC": "Tool results", "SYSTEM_MESSAGE": "System messages"}
    by_kind, parsed = {}, []
    for m in messages:
        idx, _, kind = m["name"].partition(": ")
        n = int(m.get("numTokens", 0))
        label = kinds.get(kind, kind.replace("_", " ").capitalize())
        by_kind[label] = by_kind.get(label, 0) + n
        parsed.append((n, int(idx) if idx.isdigit() else -1, kind))
    rows = sorted(by_kind.items(), key=lambda r: -r[1]) + rows

    used = sum(n for _, n in rows)
    print(f"Conversation {cid}")
    print(f"Model        {last.get('modelDisplayName', last.get('responseModel', '?'))}, {len(calls)} model calls")
    print(f"\nContext      {used / window:.0%} used   {k(used)} / {k(window)}\n")
    for name, n in rows:
        print(f"  {name:<18}{k(n):>8}{n / window:>8.1%}")
    print(f"  {'Free space':<18}{k(window - used):>8}{(window - used) / window:>8.1%}")

    u = last.get("usage", {})
    if u:
        cached, new = int(u.get("cacheReadTokens", 0)), int(u.get("inputTokens", 0))
        print(f"\nLast call    {k(cached)} read from cache, {k(new)} uncached, {k(int(u.get('outputTokens', 0)))} output")
    misses = sum(1 for c in calls[1:] if int(c.get("usage", {}).get("cacheReadTokens", 0)) == 0)
    if misses:
        print(f"Cache        {misses} call(s) after the first read nothing from cache")

    for title, wanted in (("System prompt", "TOKEN_TYPE_SYSTEM_PROMPT"), ("Tools", "TOKEN_TYPE_TOOLS")):
        for g in groups:
            if g.get("type") == wanted:
                kids = sorted(g.get("children", []), key=lambda c: -int(c.get("numTokens", 0)))[:6]
                print(f"\n{title}: " + ", ".join(f"{c['name']} {k(int(c.get('numTokens', 0)))}" for c in kids))

    if parsed and args.n:
        labels = tool_labels(cid)
        print(f"\nLargest {min(args.n, len(parsed))} messages")
        for n, idx, kind in sorted(parsed, reverse=True)[: args.n]:
            what = labels.get(idx) if kind == "GENERIC" else kinds.get(kind, kind)
            print(f"  {k(n):>7}  step {idx:<4} {what or kinds.get(kind, kind)}")


if __name__ == "__main__":
    main()
