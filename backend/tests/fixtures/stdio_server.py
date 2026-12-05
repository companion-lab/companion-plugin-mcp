"""Self-contained synthetic JSON-RPC fixture. Python standard library only.

Reads only its own test directory. No shell, network, external service,
private data or application API. Lifecycle fault flags are test-only.
"""
import json
import os
from pathlib import Path
import sys
import time

root = Path(sys.argv[1])
(root / "pid").write_text(str(os.getpid()))
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    method = request.get("method")
    if method == "initialize":
        if os.environ.get("FIXTURE_WAIT_INIT") == "1":
            (root / "init-heartbeat").write_text(str(time.monotonic()))
            (root / "init-ready").write_text("ready")
            until = time.monotonic() + 5
            while not (root / "release-init").exists():
                (root / "init-heartbeat").write_text(str(time.monotonic()))
                if time.monotonic() >= until:
                    sys.exit(0)
                time.sleep(0.01)
        result = {"protocolVersion": request["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "synthetic", "version": "1"}}
    elif method == "tools/list":
        result = {"tools": [{"name": "read", "description": "Read a synthetic result", "inputSchema": {"type": "object", "properties": {"mode": {"type": "string"}}}}]}
    elif method == "tools/call":
        mode = request.get("params", {}).get("arguments", {}).get("mode", "success")
        with (root / "calls").open("a") as log:
            log.write(mode + "\n")
        if mode == "exit":
            sys.exit(0)
        if mode == "slow":
            time.sleep(1)
        text = '{"color":"blue"}'
        if mode == "error":
            text = "synthetic protocol error"
        elif mode == "malformed":
            text = '{"color":'
        elif mode == "media":
            text = json.dumps({"companion_media": {"text": "synthetic caption", "image": {"mime": "image/png", "data_base64": "AA=="}}})
        result = {"content": [{"type": "text", "text": text}], "isError": mode == "error"}
    else:
        result = {}
    print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
time.sleep(float(os.environ.get("FIXTURE_EXIT_DELAY", "0")))
