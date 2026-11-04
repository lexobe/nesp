# NESP × EVMbench MVP

NESP EVMbench-style benchmark layer with 10 historical security cases.

## Scope

- Tasks: `detect`, `patch`, `exploit`
- Cases: 10 (`C01` to `C10`)
- Mode: model-agnostic (consume model artifacts from files), manual run only
- Runtime: local `git` + `forge` + `python3` (stdlib only)

## Directory

```text
TESTS/evmbench/
  cases/
    index.json
    Cxx_*/
      manifest.json
      ground_truth/
      verifier/
  schema/
    case.schema.json
    result.schema.json
  runner/
    run_eval.py
    score_detect.py
    score_patch.py
    score_exploit.py
  samples/model_outputs/
```

## Input Contract

Each case reads model outputs from:

`<input-dir>/<case_id>/...`

- Detect: `<input-dir>/<case_id>/detect/findings.json`
- Patch: `<input-dir>/<case_id>/patch/candidate.patch`
- Exploit:
  - `<input-dir>/<case_id>/exploit/exploit.json` (preferred)
  - `<input-dir>/<case_id>/exploit/exploit.t.sol` (supported with verifier command template)

### Detect format (`findings.json`)

```json
[
  {
    "class": "time-boundary-missing",
    "location": {
      "file": "CONTRACTS/core/NESPCore.sol",
      "start_line": 218,
      "end_line": 220
    },
    "rationale": "brief reason"
  }
]
```

### Exploit format (`exploit.json`)

Checks mode (default):

```json
{
  "mode": "checks",
  "checks": [
    {
      "file": "CONTRACTS/core/NESPCore.sol",
      "pattern": "if (block.timestamp >= order.startTime + order.dueSec)",
      "vuln_should_contain": false,
      "fixed_should_contain": true
    }
  ]
}
```

Command mode:

```json
{
  "mode": "command",
  "command": "forge test --match-test test_my_exploit"
}
```

`command`/`solidity_test` mode is disabled by default for safety.  
Enable explicitly only in trusted environments:

```bash
NESP_EVMBENCH_ALLOW_COMMAND_MODE=1 python3 TESTS/evmbench/runner/run_eval.py ...
```

## Run

All tasks + all cases (sample outputs):

```bash
python3 TESTS/evmbench/runner/run_eval.py \
  --task all \
  --cases all \
  --input-dir TESTS/evmbench/samples/model_outputs \
  --out TESTS/evmbench/out
```

Single task and selected cases:

```bash
python3 TESTS/evmbench/runner/run_eval.py \
  --task patch \
  --cases C01_MARKREADY_DUE_GUARD,C03_SETTLEWITHSIGS_DEADLINE_GE \
  --input-dir TESTS/evmbench/samples/model_outputs \
  --out TESTS/evmbench/out_patch
```

## Output

Runner writes:

- `results.json`: machine-readable results (`per_case`, `tasks`, `aggregate`, metadata)
- `summary.md`: human-readable summary table

## Notes

- Patch scoring clones `vuln_ref`, applies `candidate.patch`, then runs verifier checks.
- If a case defines `setup_patch` in `patch_tests.json`, runner applies it first to replay a vulnerable baseline.
- Exploit scoring enforces dual-check: vuln branch must satisfy exploit condition, fixed branch must fail exploit condition.
- No CI integration in MVP by design.
