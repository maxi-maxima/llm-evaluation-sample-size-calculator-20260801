# LLM Evaluation Sample Size Calculator

Prompt and model changes often ship after tiny evals that cannot detect real regressions. This CLI estimates how many samples you need per candidate and what the run will cost.

## Why now

AI agent teams are moving from demos to production gates. Cost control, eval quality, and model routing decisions are now discussed together, especially as CLI agents and automated reviewers run continuously.

## Install and run

```bash
python -m llm_evaluation_sample_size_calculator_20260801.cli --baseline 0.72 --target 0.80 --input-tokens 1500 --output-tokens 600 --input-price 1 --output-price 5
python -m llm_evaluation_sample_size_calculator_20260801.cli --scenarios-csv examples/scenarios.csv
python -m unittest discover -s tests
```

## Example

The first command above uses 1,500 input tokens and 600 output tokens per sample. At $1 and $5 per million tokens respectively, 447 samples for each of two candidates cost an estimated $4.023.

```json
{
  "samples_per_candidate": 447,
  "candidates": 2,
  "estimated_cost_usd": 4.023,
  "minimum_detectable_delta": 0.08
}
```

## Inputs and errors

- Use distinct pass rates from 0 to 1 for `baseline` and `target`. Enter 72% as `0.72`.
- Defaults are 2 candidates, 1,200 input tokens, 500 output tokens, and prices of $1 and $5 per million tokens. An omitted option or an empty optional CSV cell uses its default.
- Token counts are non-negative integers. Prices must be finite and non-negative. An explicit zero is preserved, so `--input-price 0 --output-price 0` estimates a free run. The candidate count must be a positive integer.
- Invalid values exit with code 2 and an explanation on stderr. For a bad CSV value the error includes the line number, and no partial JSON is printed.

## Roadmap

- Non-binary score support
- CI budget gate mode
