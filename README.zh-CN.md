# LLM Evaluation Sample Size Calculator

提示词和模型变更常常只跑很小的 eval 就上线，根本无法发现真实回归。这个 CLI 会估算每个候选方案需要多少样本，以及整轮评测大约花多少钱。

## 为什么现在值得做

AI Agent 团队正在从演示走向生产门禁。成本控制、评测质量和模型路由决策正在被放到一起讨论，尤其是 CLI Agent 和自动 Review 长期运行后。

## 安装与运行

```bash
python -m llm_evaluation_sample_size_calculator_20260801.cli --baseline 0.72 --target 0.80 --input-tokens 1500 --output-tokens 600 --input-price 1 --output-price 5
python -m llm_evaluation_sample_size_calculator_20260801.cli --scenarios-csv examples/scenarios.csv
python -m unittest discover -s tests
```

## 示例

上面的第一条命令按每条样本输入 1,500 个 token、输出 600 个 token 计算，输入和输出每百万 token 分别为 1 美元和 5 美元。两个候选方案各需要 447 条样本，合计预估 4.023 美元。

```json
{
  "samples_per_candidate": 447,
  "candidates": 2,
  "estimated_cost_usd": 4.023,
  "minimum_detectable_delta": 0.08
}
```

## 输入和报错

- `baseline` 和 `target` 是 0 到 1 之间的两个不同通过率。72% 应填 `0.72`。
- 默认比较 2 个候选方案，每条样本输入 1,200 个 token、输出 500 个 token，输入和输出每百万 token 分别为 1 美元和 5 美元。省略选项或留空 CSV 中的可选单元格时使用默认值。
- token 数量须为非负整数，单价须为有限的非负数。明确填入的零会保留，免费评测可传 `--input-price 0 --output-price 0`。候选方案数须为正整数。
- 输入值无效时，程序以退出码 2 结束，并向标准错误输出原因。CSV 中的数值有误时会标明行号，不输出部分结果。

## 路线图

- 支持非二元评分
- CI 成本门禁模式
