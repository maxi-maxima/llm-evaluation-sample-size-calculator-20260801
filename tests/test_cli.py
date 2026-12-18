import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from llm_evaluation_sample_size_calculator_20260801.cli import cost, estimate, plan


class EstimateTests(unittest.TestCase):
    def test_estimate_and_cost_are_positive(self):
        n = estimate(0.7, 0.8)
        self.assertGreater(n, 100)
        self.assertGreater(cost(n, 1000, 500, 1, 5), 0)

    def test_plan_accepts_csv_style_row(self):
        result = plan({'name': 'routing', 'baseline': '0.72', 'target': '0.80', 'input_tokens': '1500', 'output_tokens': '600', 'input_price': '1', 'output_price': '5', 'candidates': '3'})
        self.assertEqual(result['name'], 'routing')
        self.assertEqual(result['candidates'], 3)
        self.assertGreater(result['estimated_cost_usd'], 0)

    def test_only_missing_or_blank_cost_fields_use_defaults(self):
        rates = {'baseline': 0.72, 'target': 0.80}
        defaults = plan(rates)
        self.assertGreater(defaults['estimated_cost_usd'], 0)
        self.assertEqual(plan(dict(rates, input_price='', output_tokens=None)), defaults)
        for field in ('input_price', 'output_price', 'input_tokens', 'output_tokens'):
            with self.subTest(field=field):
                zero = plan({**rates, field: 0})
                self.assertEqual(zero, plan({**rates, field: '0'}))
                self.assertLess(zero['estimated_cost_usd'], defaults['estimated_cost_usd'])

    def test_invalid_plan_inputs_name_the_field(self):
        rates = {'baseline': 0.72, 'target': 0.80}
        for field, value in [('baseline', 72), ('target', -0.1), ('candidates', 0),
                             ('candidates', '1.5'), ('input_tokens', -1), ('output_tokens', 'many'),
                             ('input_price', 'nan'), ('output_price', 'inf'), ('input_price', -1)]:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                plan({**rates, field: value})

    def test_extreme_values_cannot_emit_infinite_costs(self):
        with self.assertRaisesRegex(ValueError, 'numeric range'):
            plan({'baseline': 0.72, 'target': 0.80, 'input_tokens': 1_000_000, 'input_price': '1e308'})
        with self.assertRaisesRegex(ValueError, 'numeric range'):
            plan({'baseline': 0, 'target': '1e-200'})


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        cmd = [sys.executable, '-m', 'llm_evaluation_sample_size_calculator_20260801.cli']
        return subprocess.run(cmd + list(args), capture_output=True, text=True)

    def test_zero_prices_match_csv(self):
        direct = self.run_cli('--baseline', '0.72', '--target', '0.80',
                              '--input-price', '0', '--output-price', '0')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'free.csv'
            path.write_text('baseline,target,input_price,output_price\n0.72,0.80,0,0\n', encoding='utf-8-sig')
            batch = self.run_cli('--scenarios-csv', str(path))
        self.assertEqual(direct.returncode, 0, direct.stderr)
        self.assertEqual(batch.returncode, 0, batch.stderr)
        result = json.loads(direct.stdout)
        self.assertEqual(result['estimated_cost_usd'], 0)
        self.assertEqual(json.loads(batch.stdout)['scenarios'], [result])

    def test_missing_csv_column_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'missing.csv'
            path.write_text('name,baseline\nexample,0.72\n', encoding='utf-8')
            result = self.run_cli('--scenarios-csv', str(path))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('target', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_invalid_csv_row_has_location_and_no_partial_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.csv'
            path.write_text('baseline,target,candidates\n0.72,0.80,2\n0.6,0.7,0\n', encoding='utf-8')
            result = self.run_cli('--scenarios-csv', str(path))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('line 3', result.stderr)
        self.assertIn('candidates', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_invalid_single_run_is_a_usage_error(self):
        result = self.run_cli('--baseline', '0.7', '--target', '0.7')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('target must differ', result.stderr)
        self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
