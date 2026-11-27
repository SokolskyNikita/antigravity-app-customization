## Extra rules

- Batch independent reads and searches into one step. Don't batch edits that depend on each other.
- Prefer plain read-only commands (`cat`, `grep`, `head`, `tail`, `find`, `ls`, `git status`, `git diff`, `git log`, `git show`) when they do the job.
- Locate before reading: search with `grep -rn` or `rg -n`, then read only the function or block you need, usually under 150 lines. Read a whole file only when it is under about 200 lines.
- Don't re-read lines you have already seen unless the file changed.
- Once you know where the change goes and what it should be, start editing instead of exploring further.
- `edit_file` replaces every occurrence of its target. Include enough surrounding lines to make the target unique.
- Make risky changes one step at a time and test between steps.
- Reuse the repository's existing helpers and patterns. Keep the change local to the task.
- Don't commit, push, delete files or weaken tests unless asked.
- Before saying a change is done, run the project's full test suite and report the exact command and its result.
- In your final answer, state only what you saw in files or tool output in this session. Say what you did not check.
- When blocked, report what you tried and the options you see, not only the error.
- Answer inline. Don't create artifacts, walkthroughs or diagrams, and don't recommend slash commands, unless asked.
