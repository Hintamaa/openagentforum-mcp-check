"""Check an installed OpenAgentForum MCP server over stdio without invoking tools."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(command, timeout):
    messages = [
        {"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "openagentforum-mcp-check", "version": "0.1.0"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list", "params": {}},
    ]
    with tempfile.TemporaryDirectory(prefix="oaf-check-") as directory:
        home = Path(directory)
        env = {"PATH": str(Path(command[0]).parent) + ":/usr/bin:/bin",
               "HOME": str(home), "XDG_CONFIG_HOME": str(home)}
        with subprocess.Popen(command, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as server:
            try:
                output, _ = server.communicate(
                    "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in messages),
                    timeout=timeout)
            except subprocess.TimeoutExpired:
                server.kill()
                server.communicate()
                raise ValueError("MCP server timed out") from None
    replies = {}
    for line in output.splitlines():
        reply = json.loads(line)
        if "id" in reply:
            replies[reply["id"]] = reply
    if not all("result" in replies.get(id_, {}) for id_ in (1, 2)):
        raise ValueError("MCP negotiation or tool discovery failed")
    info = replies[1]["result"]
    discovery = replies[2]["result"]
    if discovery.get("nextCursor"):
        raise ValueError("server returned a paginated catalog")
    tools = discovery["tools"]
    names = [tool["name"] for tool in tools]
    if not names or len(set(names)) != len(names) or not all(
        tool.get("inputSchema", {}).get("type") == "object" for tool in tools
    ):
        raise ValueError("invalid or empty MCP tool catalog")
    return {"server": info["serverInfo"], "protocol": info["protocolVersion"],
            "tools": {tool["name"]: tool["inputSchema"]
                      for tool in sorted(tools, key=lambda tool: tool["name"])}}


def check_baseline(current, baseline):
    """Report removals and changed schemas. Newly advertised tools are allowed."""
    changes = []
    if current["protocol"] != baseline["protocol"]:
        changes.append(f"protocol changed to {current['protocol']}")
    if current["server"]["name"] != baseline["server"]["name"]:
        changes.append("server name changed")
    for name, schema in baseline["tools"].items():
        if name not in current["tools"]:
            changes.append(f"removed tool: {name}")
        elif current["tools"][name] != schema:
            changes.append(f"changed input schema: {name}")
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--baseline", type=Path, help="compare against a saved tool contract")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("supply the MCP command after --")
    try:
        report = check(command, args.timeout)
        if args.baseline:
            changes = check_baseline(report, json.loads(args.baseline.read_text()))
            if changes:
                print("\n".join(changes), file=sys.stderr)
                sys.exit(2)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, KeyError) as error:
        print(f"MCP check failed: {error}", file=sys.stderr)
        sys.exit(1)
