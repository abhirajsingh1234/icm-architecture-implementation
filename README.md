# icm-lab
Tests whether ONE agent can handle 28 very different tools using ICM-style on-demand context.

- `workspace/` = the ICM layer: AGENTS.md + catalog.md (always loaded, tiny), `domains/*/CONTEXT.md` (loaded on open_domain), `workflows/*` (numbered steps), `runs/` (per-run state, derived from files), `sandbox/` (sample data, reset every eval task).
- `icm/` = code: `tools.py` (28 tools, 7 domains), `agent.py` (single loop; `icm` vs `baseline` mode), `evals.py` (16 tasks with programmatic checks).

## Run
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...        # or any LangChain model: MODEL="bedrock_converse:<model-id>"
    python smoke.py                     # offline, no key
    python run.py tools
    python run.py ask "How many days between 2026-03-01 and 2026-12-25?"
    python run.py eval --mode both      # writes results.json

## What to read in the results
- pass rate: ICM vs baseline (does on-demand loading hurt accuracy?)
- avg_input_tokens: the saving ICM claims
- tool_errors: "unavailable, open_domain first" = the agent skipped the catalog
- tools_bound / open: did it open only what it needed (nochat -> none)?
- Next: add domains, make tool names collide, grow CONTEXT.md files, then re-run.
