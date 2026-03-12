# Yc1
杨创的第一个库

## A股涨停分析脚本

新增 `stock_analysis.py`，支持以下功能：

1. 识别“10天内第一次涨停”的股票记录；
2. 统计每日涨停板数量与其中“10天内首次涨停”数量；
3. 对单只股票做情绪分析，仅输出较强与较弱样本（Top/Bottom）。

### 输入数据格式（CSV）

至少包含以下列：

- `trade_date`（格式：`YYYY-MM-DD`）
- `code`
- `close`
- `pre_close`

可选列：

- `name`
- `is_limit_up`（若不提供会按涨幅阈值推断，默认 9.8%）
- `pct_change`（若不提供会由 `close/pre_close` 计算）

### 使用方式

```bash
python stock_analysis.py \
  --input /path/to/daily_data.csv \
  --output-dir /path/to/output \
  --stock-code 000001
```
