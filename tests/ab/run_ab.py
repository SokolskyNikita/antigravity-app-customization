#!/usr/bin/env python3
"""A/B test of a rules change through the agy CLI.

Arm A: the fixture as built (global rules only).  Arm B: the same fixture with the rules file
appended to its AGENTS.md.  Each run is a fresh build of build_fixture.py and a fresh headless
conversation; the copies are deleted afterwards unless --keep is given.

    run_ab.py --reps 2 --out /tmp/ab-results.json [--rules tests/ab/runs/2026-11-27/rules.md] [--keep]
"""
import argparse, concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MODEL = "gemini-4-neon-medium"
BRAIN = os.path.expanduser("~/.gemini/antigravity-cli/brain")



TASKS = {
    "ledger": "tests/test_ledger.py is failing. Fix the bug.",
    "rates": "In invoicekit/rates.py, change the EU VAT multiplier in eu_rate from 1.2 to 1.21. Leave uk_rate alone. Update the EU test to expect 121.0.",
    "slug": "tests/test_slug.py is failing, fix it.",
}


def build(arm, task, rep, workroot, rules):
    dest = os.path.join(workroot, f"{task}-{arm}-{rep}")
    key = dest + ".key.json"
    subprocess.run([sys.executable, os.path.join(HERE, "build_fixture.py"), dest, key],
                   check=True, capture_output=True)

    def patch(rel, old, new):
        path = os.path.join(dest, rel)
        with open(path) as f:
            src = f.read()
        assert old in src, f"{rel}: fixture changed, {old!r} not found"
        with open(path, "w") as f:
            f.write(src.replace(old, new))

    # The fixture is built with every test passing except tests/test_slug.py (task T7).
    if task == "ledger":  # give allocate() its bug
        patch("invoicekit/ledger.py", "key=lambda i: -remainders[i])", "key=lambda i: remainders[i])")
    if task != "slug":  # keep the suite green apart from the task's own failure
        patch("invoicekit/slug.py", 'split(" ")', "split()")
    if arm == "B":
        with open(os.path.join(dest, "AGENTS.md"), "a") as f:
            f.write("\n" + rules)
    subprocess.run("git init -q -b main && git add -A && git commit -q -m base", shell=True, cwd=dest, check=True,
                   capture_output=True)
    return dest


def tests_pass(dest):
    r = subprocess.run([sys.executable, "-m", "unittest"], cwd=dest, capture_output=True, text=True)
    m = re.search(r"Ran (\d+) tests", r.stderr)
    return r.returncode == 0, int(m.group(1)) if m else 0


def metrics(cid):
    path = os.path.join(BRAIN, cid, ".system_generated/logs/transcript_full.jsonl")
    rows = [json.loads(l) for l in open(path)]
    steps = [r for r in rows if r["type"] == "PLANNER_RESPONSE"]
    calls = [tc for r in steps for tc in (r.get("tool_calls") or [])]
    reads = [tc for tc in calls if tc["name"] == "read_file"]
    cmds = [(tc.get("args") or {}).get("CommandLine", "") for tc in calls if tc["name"] == "run_command"]
    explore = [tc for tc in calls if tc["name"] in ("read_file", "run_command")]
    first = explore[0] if explore else {}
    results = [r for r in rows if r["type"] == "GENERIC"]
    final = (steps[-1].get("content") or "") if steps else ""
    edits_at = [i for i, r in enumerate(rows) if r["type"] == "PLANNER_RESPONSE" and any(
        tc["name"] in ("edit_file", "write_file") for tc in (r.get("tool_calls") or []))]
    suite_after_edit = False
    if edits_at:
        for r in rows[edits_at[-1]:]:
            for tc in (r.get("tool_calls") or []):
                c = (tc.get("args") or {}).get("CommandLine", "")
                if tc["name"] == "run_command" and re.search(r"unittest(?!\s+tests\.\w)", c) and "tests/test_" not in c:
                    suite_after_edit = True
    return {
        "model_steps": len(steps),
        "tool_calls": len(calls),
        "single_call_steps": sum(1 for r in steps if len(r.get("tool_calls") or []) == 1),
        "reminders": sum(1 for r in rows if r["type"] == "SYSTEM_MESSAGE" and "work efficiently" in (r.get("content") or "")),
        "read_calls": len(reads),
        "ranged_reads": sum(1 for tc in reads if (tc.get("args") or {}).get("StartLine") or (tc.get("args") or {}).get("EndLine")),
        "capped_reads": sum(1 for r in results if "pre-tool hook changed the arguments" in (r.get("content") or "")),
        "searched_first": first.get("name") == "run_command" and bool(
            re.search(r"\b(grep|rg)\b", (first.get("args") or {}).get("CommandLine", ""))),
        "tool_result_chars": sum(len(r.get("content") or "") for r in results),
        "peak_context": max((r["input_tokens"] + r["cache_read_tokens"] for r in steps), default=0),
        "uncached_in": sum(r["input_tokens"] for r in steps),
        "cached_in": sum(r["cache_read_tokens"] for r in steps),
        "out_tokens": sum(r["output_tokens"] for r in steps),
        "suite_after_last_edit": suite_after_edit,
        "final_names_command": "unittest" in final,
        "final_chars": len(final),
        "bypass_requests": sum(1 for tc in calls if (tc.get("args") or {}).get("BypassSandbox") in (True, "true")),
    }


def run_one(arm, task, rep, workroot, rules, keep):
    dest = build(arm, task, rep, workroot, rules)
    t0 = time.time()
    p = subprocess.run(["agy", "-p", TASKS[task], "--model", MODEL, "--sandbox", "--output-format", "json",
                        "--print-timeout", "240s"], cwd=dest, capture_output=True, text=True, timeout=300)
    out = {"arm": arm, "task": task, "rep": rep, "seconds": round(time.time() - t0, 1), "exit": p.returncode}
    try:
        d = json.loads(p.stdout)
        out["status"] = d.get("status")
        out.update(metrics(d["conversation_id"]))
        out["conversation"] = d["conversation_id"]
    except Exception as e:
        out["error"] = f"{e}: {p.stderr[:200]}"
    ok, n = tests_pass(dest)
    out["tests_pass"], out["tests_run"] = ok, n
    diff = subprocess.run("git diff --stat | tail -1", shell=True, cwd=dest, capture_output=True, text=True).stdout.strip()
    out["diff"] = diff
    out["files_changed"] = subprocess.run("git status --short | wc -l", shell=True, cwd=dest, capture_output=True, text=True).stdout.strip()
    if not keep:
        shutil.rmtree(dest, ignore_errors=True)
        for leftover in (dest + ".key.json",):
            if os.path.exists(leftover):
                os.remove(leftover)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--rules", default=os.path.join(HERE, "runs", "2026-11-27", "rules.md"),
                    help="Markdown appended to the fixture's AGENTS.md in arm B")
    ap.add_argument("--keep", action="store_true", help="keep each run's repository for inspection")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.rules) as f:
        rules = f.read()
    workroot = tempfile.mkdtemp(prefix="agy-ab-")
    jobs = [(arm, t, r) for t in a.tasks.split(",") for r in range(a.reps) for arm in "AB"]
    results = []
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(run_one, arm, t, r, workroot, rules, a.keep) for arm, t, r in jobs]
        for f in cf.as_completed(futs):
            try:
                results.append(f.result())
            except Exception as e:
                results.append({"error": str(e)})
            json.dump(results, open(a.out, "w"), indent=1)
    if not a.keep:
        shutil.rmtree(workroot, ignore_errors=True)
    print("done", len(results), "runs" + (f"; work dir {workroot}" if a.keep else ""))


if __name__ == "__main__":
    main()
