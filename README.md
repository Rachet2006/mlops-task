# MLOps Batch Signal Job

A minimal MLOps-style batch job that computes a rolling-mean trading signal from OHLCV data.

## Local Run

```bash
pip install -r requirements.txt
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

## Docker

```bash
docker build -t mlops-task .
docker run --rm mlops-task
```

## Config (config.yaml)

| Field | Value | Description |
|---|---|---|
| `seed` | 42 | NumPy random seed for reproducibility |
| `window` | 5 | Rolling mean window size |
| `version` | "v1" | Pipeline version tag |

## Example metrics.json

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4991,
  "latency_ms": 20,
  "seed": 42,
  "status": "success"
}
```

## Signal Logic

- Rolling mean computed on `close` column with `window=5`
- `signal = 1` if `close > rolling_mean`, else `signal = 0`
- First 4 rows (NaN rolling mean) excluded from signal computation
- `signal_rate = mean(signal)` over valid rows
