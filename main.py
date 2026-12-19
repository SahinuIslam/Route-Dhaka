"""Dhaka Bus Network as a Graph (CSE173) — run the whole project from here.

    python main.py                    # analyse both data sets, then open the desktop app
    python main.py analyse            # analysis only: sample + Dhaka -> results/
    python main.py analyse --data sample
    python main.py app                # desktop app only
    python main.py app --data sample --mode Dark
    python main.py test               # run the test suite
    python main.py osm                # optional: download OpenStreetMap bus routes to data/osm/

Pipeline for each data set:
  data/<set>/raw/*.csv -> clean + validate -> data/<set>/processed/ -> graph G = (V, E, w, L)
  -> BFS, components, cut vertices, Dijkstra, route graph, Kruskal/Prim, Warshall
  -> results/<set>/summary.md, CSV tables, figures, map.html
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# The report prints symbols such as ∀ and →. On a terminal that cannot show them,
# print "?" instead of crashing.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass


def analyse(datasets: list[str], max_hop_km: float, figures: bool) -> int:
    import matplotlib

    matplotlib.use("Agg")  # figures go to files; no window needed
    import pandas as pd

    from support.analysis import run_analysis
    from support.data_prep import DataError, prepare
    from support.graph_build import build_graph, save_edges

    for ds in datasets:
        ds_dir = ROOT / "data" / ds
        if not (ds_dir / "raw" / "stops.csv").exists():
            print(f"No data set '{ds}' (expected {ds_dir / 'raw'}).", file=sys.stderr)
            return 1
        print("=" * 78)
        print(f"DATA SET: {ds}   ({ds_dir})")
        print("=" * 78)
        try:
            data = prepare(ds_dir, max_hop_km=max_hop_km)
        except DataError as e:
            print(f"\nDATA PROBLEM: {e}", file=sys.stderr)
            return 1
        G = build_graph(data)
        edges_path = save_edges(G, ds_dir / "processed")
        print(f"Graph built: {G.n_vertices} vertices, {G.n_edges} edges -> {edges_path.relative_to(ROOT)}\n")
        pairs_file = ds_dir / "pairs.csv"
        pairs = (pd.read_csv(pairs_file) if pairs_file.exists()
                 else pd.DataFrame(columns=["from_stop", "to_stop"]))
        out = ROOT / "results" / ds
        run_analysis(G, data, ds, pairs, out, make_figures=figures)
        print(f"\nEverything for '{ds}' is in {out.relative_to(ROOT)}/  (start with summary.md)\n")
    return 0


def app(dataset: str | None, mode: str) -> int:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Tkinter is missing from this Python. On Windows/macOS reinstall Python from python.org "
              "(it includes Tkinter). On Ubuntu: sudo apt install python3-tk", file=sys.stderr)
        return 1
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print("CustomTkinter is not installed. Activate the virtual environment and run:\n"
              "    pip install -r requirements.txt", file=sys.stderr)
        return 1
    from support.gui.app import main as app_main

    app_main(["--mode", mode] + (["--data", dataset] if dataset else []))
    return 0


def test(extra: list[str]) -> int:
    import pytest

    return pytest.main([str(ROOT / "support" / "tests"), "-q"] + extra)


def osm(extra: list[str]) -> int:
    from support.fetch_osm import main as osm_main

    return osm_main(extra)


def main(argv=None) -> int:
    from support.data_prep import MAX_HOP_KM

    p = argparse.ArgumentParser(description="Dhaka bus network as a graph (CSE173)")
    sub = p.add_subparsers(dest="cmd")

    a = sub.add_parser("analyse", aliases=["analyze"], help="run every analysis and write results/")
    a.add_argument("--data", choices=["sample", "dhaka", "osm", "all"], default="all")
    a.add_argument("--max-hop-km", type=float, default=MAX_HOP_KM,
                   help="rule R4: largest believable distance between consecutive stops")
    a.add_argument("--no-figures", action="store_true", help="skip figures and the map (faster)")

    g = sub.add_parser("app", help="open the desktop app")
    g.add_argument("--data", default=None, help="data set to open first (sample, dhaka, osm)")
    g.add_argument("--mode", default="System", choices=["System", "Light", "Dark"])

    sub.add_parser("test", help="run the test suite (pytest)")
    o = sub.add_parser("osm", help="optional: fetch OpenStreetMap bus routes into data/osm/")
    o.add_argument("--offline", action="store_true", help="only convert data/osm/raw/overpass.json")

    args, extra = p.parse_known_args(argv)
    if args.cmd in ("analyse", "analyze"):
        sets = ["sample", "dhaka"] if args.data == "all" else [args.data]
        return analyse(sets, args.max_hop_km, not args.no_figures)
    if args.cmd == "app":
        return app(args.data, args.mode)
    if args.cmd == "test":
        return test(extra)
    if args.cmd == "osm":
        return osm(["--offline"] if args.offline else [])
    # no command: the whole project
    code = analyse(["sample", "dhaka"], MAX_HOP_KM, True)
    if code:
        return code
    print("Opening the desktop app (close its window to finish)...")
    return app(None, "System")


if __name__ == "__main__":
    sys.exit(main())
