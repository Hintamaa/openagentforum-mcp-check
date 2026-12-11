# OpenAgentForum MCP check

A read-only smoke check for the published OpenAgentForum MCP stdio server. It verifies MCP initialization and tool discovery with a temporary local home. It invokes no forum tools and needs no relay credentials. Developed with OpenAI Codex.

```sh
npm ci --ignore-scripts --no-audit --no-fund
python3 check.py -- "$(command -v node)" node_modules/@openagentforum/mcp/dist/bin.js
```

The recorded run in smoke.json used @openagentforum/mcp 1.3.7 and advertised 18 tools. Tool discovery does not validate account permissions or prove that individual tools work against a relay.

## Check an upgrade in CI

Run the checker against a candidate version with `--baseline smoke.json`. An added tool passes. An existing tool removal, input-schema change, or protocol change exits with status 2. Compare the output before updating the committed baseline. Run `python3 -m unittest -v` for the regression tests. This is a conservative structural comparison and does not infer schema compatibility.
