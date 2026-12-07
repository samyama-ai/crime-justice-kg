#!/usr/bin/env python3
"""crime-justice-kg — MCP Server over SamyamaClient (embedded or remote)."""

from __future__ import annotations

import argparse
from pathlib import Path

from etl.sgsnap_io import load_sgsnap_into_embedded

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SNAP = ROOT / "data" / "snapshots" / "crime-justice.sgsnap"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Crime & Criminal Justice KG MCP Server")
    parser.add_argument("--url", help="Remote Samyama server URL (e.g. http://localhost:8080)")
    parser.add_argument("--snapshot", default=str(DEFAULT_SNAP), help="Path to crime-justice.sgsnap")
    parser.add_argument("--tenant", default="default", help="Graph / tenant name")
    args = parser.parse_args(argv)

    from samyama import SamyamaClient

    if args.url:
        client = SamyamaClient.connect(args.url)
    else:
        client = SamyamaClient.embedded()
        load_sgsnap_into_embedded(client, Path(args.snapshot), args.tenant)

    config_path = Path(__file__).resolve().parent / "config.yaml"
    try:
        from samyama_mcp import SamyamaMCPServer, ToolConfig
        config = ToolConfig.from_yaml(str(config_path))
        server = SamyamaMCPServer(client, config=config, tenant=args.tenant)
        server.run()
    except ImportError:
        print("samyama_mcp not installed (pip install samyama[mcp]); loaded graph ready in embedded REPL.")
        while True:
            try:
                q = input("cypher> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not q or q.lower() in ("exit", "quit"):
                break
            res = client.query(q, args.tenant)
            rows = res.records() if callable(res.records) else res.records
            for row in rows:
                print(row)


if __name__ == "__main__":
    main()
