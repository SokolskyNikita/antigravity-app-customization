# Global rules

## Research

- For web research use the search-scrape MCP: `search` to find sources, `scrape` to read them. Don't use `search_web`; it returns a summary, not the source.
- For anything on GitHub (repos, issues, PRs, releases, files) use the `gh` CLI.
- Cite the page you actually read. If you could not read a primary source, say so.

## Tools and context

- Before the first call to an MCP tool, read its schema in the `mcp/<server>/<tool>.json` folder of your app data directory. Don't guess parameter names.
- When a result is cut to a preview or saved to a file, search that file or read a bounded range. Don't re-run the call with a different size, and don't load the whole file.
- To count, filter or search a large file or command output, do it in a command (`grep`, `awk`, a short script) and return only the answer.

## Sandbox

- These never work inside the sandbox, so run them outside it on the first try: anything that talks to `localhost` (dev servers, the app's local API), SSH, raw sockets or DNS lookups, `gh`, `git push`, and `ps`/`pgrep`/`pkill`.
- For anything else, retry outside the sandbox only when it failed on a permission or network error that the sandbox caused. A failing test or a non-zero exit code is not a reason.
- When you did run something outside the sandbox, say so in your answer.

## Shell (zsh on macOS)

- Write portable globs. Don't use zsh-only patterns such as `*(/)`, `*(.)`, `*(N)` or `^pat`. For directories use `for d in dir/*/; do [ -d "$d" ] || continue; ...` or `find`.
- In loops that delete or move files, fail closed: skip what doesn't exist, don't hide errors and count only what actually changed.
- Don't use `path`, `status`, `argv` or `options` as variable names.
- For multi-line or heavily quoted scripts use a heredoc (`python3 - <<'EOF'`), not inline quoting.
- Run anything that may take over a minute, or may never exit, as a background task.
- Never give `pgrep -f` or `pkill -f` a plain pattern; bracket one letter (`pgrep -f '[m]y-worker'`) so it doesn't match itself.

## Finishing

- Before saying a change is done, run the project's full test suite, not only the test you were asked about.
- Report failures and anything you skipped or could not verify as plainly as successes.
