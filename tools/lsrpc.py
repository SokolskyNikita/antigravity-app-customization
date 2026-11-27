#!/usr/bin/env python3
"""Call the running Antigravity app's local API (the language server's Connect RPCs).

As a module:
  import lsrpc
  lsrpc.call("GetMendelFlags", {})            # dict; {"HTTP": code, "body": ...} on an HTTP error

From the shell:
  lsrpc.py GetMendelFlags '{}'

The port and CSRF token come from the newest live discovery file in
~/.gemini/antigravity/daemon/. Needs the Antigravity app to be running.
"""
import glob
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.expanduser("~/.gemini/antigravity")
SERVICE = "exa.language_server_pb.LanguageServerService"


def conn():
    """Connection details of a live language server, from its discovery file."""
    for path in sorted(glob.glob(f"{ROOT}/daemon/*.json"), key=os.path.getmtime, reverse=True):
        try:
            info = json.load(open(path))
            os.kill(info["pid"], 0)
            return info
        except (OSError, KeyError, ValueError):
            continue
    sys.exit("No running Antigravity server found. Open the Antigravity app first.")


def call(method, body, service=SERVICE, info=None, timeout=30):
    """Call one RPC. Returns the decoded reply, or {"HTTP": code, "body": text} on an HTTP error."""
    info = info or conn()
    req = urllib.request.Request(
        f"http://127.0.0.1:{info['httpPort']}/{service}/{method}",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": info["csrfToken"],
        },
    )
    try:
        return json.loads(urllib.request.urlopen(req, timeout=timeout).read() or b"{}")
    except urllib.error.HTTPError as e:
        return {"HTTP": e.code, "body": e.read()[:400].decode("utf8", "replace")}


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    print(json.dumps(call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) == 3 else {}), indent=1))
