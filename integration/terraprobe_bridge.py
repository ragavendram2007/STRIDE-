"""
TerraProbe Sentinel Tile v1.0 — HTTP Integration Bridge.

Forwards simulator telemetry payloads (from a JSON file, stdin, or direct Python
call) to STRIDE's FastAPI ingestion endpoint: POST /api/sensor-data.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

import httpx

DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"


def send_to_stride(
    payload: Dict[str, Any],
    backend_url: str = DEFAULT_BACKEND_URL,
    timeout_s: float = 8.0,
) -> Dict[str, Any]:
    """Send a single TerraProbe simulator payload to STRIDE via HTTP POST."""
    url = f"{backend_url.rstrip('/')}/api/sensor-data"
    with httpx.Client(timeout=timeout_s) as client:
        response = client.post(url, json=payload)
        response.raise_for_status()
        return response.json()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Forward TerraProbe Sentinel Tile v1.0 JSON telemetry to STRIDE."
    )
    parser.add_argument(
        "--backend",
        default=DEFAULT_BACKEND_URL,
        help="STRIDE FastAPI base URL (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--file",
        type=Path,
        help="Path to a JSON file containing a TerraProbe payload (or list of payloads). Reads stdin if omitted.",
    )
    args = parser.parse_args()

    raw_text = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
    data = json.loads(raw_text)
    payloads = data if isinstance(data, list) else [data]

    for idx, item in enumerate(payloads, start=1):
        try:
            result = send_to_stride(item, backend_url=args.backend)
            print(
                f"[{idx}/{len(payloads)}] OK road={result['road_id']} "
                f"hazard={result['analysis_summary']['hazard']['level']} "
                f"({result['analysis_summary']['hazard']['score']})"
            )
        except httpx.HTTPError as exc:
            print(f"[{idx}/{len(payloads)}] ERROR communicating with STRIDE: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
