import argparse
import csv
import json
import math


def estimate(baseline, target, confidence=0.95, power=0.8):
    if not 0 <= baseline <= 1 or not 0 <= target <= 1:
        raise ValueError('baseline and target must be between 0 and 1')
    z_alpha = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}.get(round(confidence, 2), 1.96)
    z_power = {0.8: 0.84, 0.9: 1.28, 0.95: 1.645}.get(round(power, 2), 0.84)
    p = (baseline + target) / 2
    diff = abs(target - baseline)
    if diff == 0:
        raise ValueError('target must differ from baseline')
    n = 2 * ((z_alpha + z_power) ** 2) * p * (1 - p) / (diff ** 2)
    return max(1, math.ceil(n))


def cost(samples, input_tokens, output_tokens, input_per_million, output_per_million, candidates=2):
    return samples * candidates * (
        (input_tokens / 1_000_000) * input_per_million + (output_tokens / 1_000_000) * output_per_million
    )


def _number(row, field, convert, default=None):
    raw = row.get(field)
    if raw is None or raw == '':
        if default is None:
            raise ValueError(f'{field} is required')
        return default
    try:
        value = convert(str(raw))
    except ValueError:
        kind = 'an integer' if convert is int else 'a number'
        raise ValueError(f'{field} must be {kind}') from None
    if value < 0 or (convert is float and not math.isfinite(value)):
        raise ValueError(f'{field} must be finite and non-negative')
    return value


def plan(row):
    baseline = _number(row, 'baseline', float)
    target = _number(row, 'target', float)
    candidates = _number(row, 'candidates', int, 2)
    if candidates == 0:
        raise ValueError('candidates must be at least 1')
    try:
        samples = estimate(baseline, target)
        dollars = cost(
            samples,
            _number(row, 'input_tokens', int, 1200),
            _number(row, 'output_tokens', int, 500),
            _number(row, 'input_price', float, 1.0),
            _number(row, 'output_price', float, 5.0),
            candidates,
        )
    except ArithmeticError as exc:
        raise ValueError('sample size or cost is outside the supported numeric range') from exc
    if not math.isfinite(dollars):
        raise ValueError('estimated cost is outside the supported numeric range')
    out = {
        'samples_per_candidate': samples,
        'candidates': candidates,
        'estimated_cost_usd': round(dollars, 4),
        'minimum_detectable_delta': round(abs(target - baseline), 4),
    }
    if row.get('name'):
        out = {'name': row['name'], **out}
    return out


def load_scenarios(path):
    with open(path, newline='', encoding='utf-8-sig') as handle:
        reader = csv.DictReader(handle)
        if not {'baseline', 'target'}.issubset(reader.fieldnames or []):
            raise ValueError(f'{path}: expected baseline and target columns')
        scenarios = []
        for row in reader:
            try:
                scenarios.append(plan(row))
            except ValueError as exc:
                raise ValueError(f'{path}, line {reader.line_num}: {exc}') from exc
        return scenarios


def main(argv=None):
    ap = argparse.ArgumentParser(description='Plan LLM eval sample size and cost.')
    ap.add_argument('--baseline', type=float, help='current pass rate, e.g. 0.72')
    ap.add_argument('--target', type=float, help='target pass rate, e.g. 0.80')
    ap.add_argument('--input-tokens', type=int)
    ap.add_argument('--output-tokens', type=int)
    ap.add_argument('--input-price', type=float)
    ap.add_argument('--output-price', type=float)
    ap.add_argument('--candidates', type=int)
    ap.add_argument('--scenarios-csv', help='CSV with baseline,target and optional token/price/candidates/name columns')
    ns = ap.parse_args(argv)
    try:
        if ns.scenarios_csv:
            result = {'scenarios': load_scenarios(ns.scenarios_csv)}
        else:
            if ns.baseline is None or ns.target is None:
                ap.error('--baseline and --target are required unless --scenarios-csv is used')
            result = plan(vars(ns))
    except (ValueError, OSError, csv.Error) as exc:
        ap.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
