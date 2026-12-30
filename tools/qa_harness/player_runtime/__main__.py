"""CLI for the layered Runtime Player. Requires TEMPLU_PLAYER_TOKEN only."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .client import PlayerClient
from .runtime import LayeredPlayerRuntime


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player-url", default="http://127.0.0.1:19881")
    parser.add_argument("--memory-dir", type=Path, default=Path("/tmp/templu-player-memory"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--intent", required=True)
    parser.add_argument("--box", default=None, help="Normalized box l,t,r,b for go_to")
    parser.add_argument("--label", default="landmark")
    args = parser.parse_args()
    token = os.environ.get("TEMPLU_PLAYER_TOKEN")
    if not token:
        raise SystemExit("TEMPLU_PLAYER_TOKEN is required")
    if os.environ.get("TEMPLU_OBSERVER_TOKEN"):
        raise SystemExit("Refusing to start: observer token must not be present in the player process")
    client = PlayerClient(args.player_url, token)
    runtime = LayeredPlayerRuntime(client, args.memory_dir, args.run_id)
    box = [float(x) for x in args.box.split(",")] if args.box else None
    result = runtime.execute_intent(args.intent, box=box, label=args.label)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
