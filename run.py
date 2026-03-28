import argparse
import json
import logging
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml


def parse_args(args=None):
    parser = argparse.ArgumentParser(description="MLOps batch signal job")
    parser.add_argument("--input",    required=True, help="Path to input CSV")
    parser.add_argument("--config",   required=True, help="Path to YAML config")
    parser.add_argument("--output",   required=True, help="Path for metrics JSON output")
    parser.add_argument("--log-file", required=True, help="Path for log file output")
    return parser.parse_args(args)


def setup_logging(log_file: str) -> None:
    fmt = "%(asctime)s [%(levelname)s] %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout),
        ],
    )


REQUIRED_CONFIG_KEYS = {"seed", "window", "version"}


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path, "r") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError(f"Config file is empty or not a valid YAML mapping")
    missing = REQUIRED_CONFIG_KEYS - set(cfg.keys())
    if missing:
        raise ValueError(f"Missing required config fields: {sorted(missing)}")
    return cfg


def load_data(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Input file not found: {path}")
    try:
        df = pd.read_csv(path)
    except Exception as e:
        raise ValueError(f"Failed to parse CSV: {e}") from e
    if df.empty:
        raise ValueError("Input file is empty")
    if "close" not in df.columns:
        raise ValueError("Missing required column: close")
    return df


def compute_signal(df: pd.DataFrame, window: int) -> pd.DataFrame:
    df = df.copy()
    df["rolling_mean"] = df["close"].rolling(window=window, min_periods=window).mean()
    valid = df["rolling_mean"].notna()
    df.loc[valid, "signal"] = (df.loc[valid, "close"] > df.loc[valid, "rolling_mean"]).astype(int)
    return df


def write_metrics(path: str, payload: dict) -> None:
    with open(path, "w") as f:
        json.dump(payload, f, indent=2)


def main():
    args = parse_args()
    setup_logging(args.log_file)
    logger = logging.getLogger(__name__)

    version = "v1"
    start = time.time()

    logger.info("Job started")

    try:
        cfg = load_config(args.config)
        version = cfg["version"]
        seed = int(cfg["seed"])
        window = int(cfg["window"])
        logger.info(f"Config loaded - seed={seed}, window={window}, version={version}")

        np.random.seed(seed)

        df = load_data(args.input)
        logger.info(f"Data loaded - {len(df)} rows")

        logger.info("Computing rolling mean...")
        df = compute_signal(df, window)
        logger.info("Signal generated")

        rows_processed = len(df)
        signal_rate = float(df["signal"].dropna().mean())
        latency_ms = int((time.time() - start) * 1000)

        payload = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success",
        }
        write_metrics(args.output, payload)
        logger.info(
            f"Metrics - rows_processed={rows_processed}, "
            f"signal_rate={signal_rate:.4f}, latency_ms={latency_ms}"
        )
        logger.info("Job completed successfully")

    except Exception as e:
        logger.error(f"Job failed: {e}", exc_info=True)
        write_metrics(args.output, {
            "version": version,
            "status": "error",
            "error_message": str(e),
        })
        sys.exit(1)


if __name__ == "__main__":
    main()
