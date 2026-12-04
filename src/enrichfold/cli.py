"""``enrichfold`` command line: search, engine status, MCP registration."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from importlib.metadata import version


def _version() -> str:
    return version("enrichfold")


def _search(args: argparse.Namespace) -> int:
    from enrichfold.mcp_server import _split
    from enrichfold.search import SearchOptions, search

    opts = SearchOptions(count=args.count, engines=_split(args.engines))
    results = asyncio.run(search(args.query, opts))
    if args.json:
        rows = [{k: v for k, v in asdict(r).items() if k != "raw_by_engine"} for r in results]
        print(json.dumps(rows, indent=2))
    else:
        for r in results:
            print(f"{r.score:.4f}  {r.url}  [{', '.join(r.engines)}]")
    return 0


def _list_engines(args: argparse.Namespace) -> int:
    from enrichfold.mcp_server import engine_status

    rows = engine_status()
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for row in rows:
            mark = "ready" if row["available"] else "no key"
            print(f"{row['name']:16} {mark}")
    return 0


def _doctor(args: argparse.Namespace) -> int:
    from enrichfold.mcp_server import engine_status

    try:
        import mcp  # noqa: F401

        has_mcp = True
    except ImportError:
        has_mcp = False
    rows = engine_status()
    report = {
        "version": _version(),
        "mcp_extra": has_mcp,
        "engines_ready": [r["name"] for r in rows if r["available"]],
        "engines_without_key": [r["name"] for r in rows if not r["available"]],
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"enrichfold {report['version']}")
        missing = 'missing, run: pip install "enrichfold[mcp]"'
        print(f"MCP extra: {'installed' if has_mcp else missing}")
        print(f"Engines ready: {', '.join(report['engines_ready']) or 'none'}")
        print(f"Engines without key: {', '.join(report['engines_without_key']) or 'none'}")
    return 0


def _install(args: argparse.Namespace) -> int:
    from enrichfold.install import apply_plan, plan_install

    print(apply_plan(plan_install(args.client), print_only=args.print_only))
    return 0


def _mcp(args: argparse.Namespace) -> int:
    from enrichfold.mcp_server import main as serve

    serve()
    return 0


def build_parser() -> argparse.ArgumentParser:
    from enrichfold.install import CLIENTS

    parser = argparse.ArgumentParser(prog="enrichfold")
    parser.add_argument("--version", action="version", version=f"enrichfold {_version()}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("search", help="search the web across engines")
    p.add_argument("query")
    p.add_argument("--engines", help="comma-separated engine names")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_search)

    p = sub.add_parser("list-engines", help="search engines and key status")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_list_engines)

    p = sub.add_parser("doctor", help="version, MCP extra and engine status")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_doctor)

    p = sub.add_parser("mcp", help="run the MCP server over stdio")
    p.set_defaults(func=_mcp)

    p = sub.add_parser("install", help="register the MCP server in a client")
    p.add_argument("client", choices=CLIENTS)
    p.add_argument("--print", dest="print_only", action="store_true", help="show, do not change")
    p.set_defaults(func=_install)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
