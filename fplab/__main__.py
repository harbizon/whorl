"""Command line interface.

  python -m fplab serve   [--host 127.0.0.1] [--port 8000] [--db PATH]
  python -m fplab seed    [--n 500] [--seed 42] [--replace]
  python -m fplab report  [--source all|real|synthetic] [--out results]
  python -m fplab export-static [--n 500] [--seed 42]   (web/data/demo.js, for the serverless demo)
  python -m fplab clear   --source real|synthetic
"""
import argparse
import webbrowser

from . import report, spec, synthetic
from .storage import DEFAULT_DB, Store


def _lan_ip():
    """Best guess of this computer's address on the local network (sends nothing)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # UDP connect only selects a route; no packet is sent
        return s.getsockname()[0]
    except OSError:
        return "<this-computer-IP>"
    finally:
        s.close()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m fplab", description="FingerprintLab")
    ap.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database path")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="run the web app")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--open", action="store_true", help="open the browser")

    s = sub.add_parser("seed", help="add a SYNTHETIC dataset")
    s.add_argument("--n", type=int, default=500)
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--replace", action="store_true", help="delete existing synthetic rows first")

    s = sub.add_parser("report", help="write results tables and charts")
    s.add_argument("--source", choices=["all", "real", "synthetic"], default="all")
    s.add_argument("--out", default=str(spec.ROOT / "results"))
    s.add_argument("--seed", type=int, default=42, help="only used for the label in results.md")

    s = sub.add_parser("export-static", help="write web/data/demo.js for the serverless demo")
    s.add_argument("--n", type=int, default=500)
    s.add_argument("--seed", type=int, default=42)

    s = sub.add_parser("clear", help="delete rows of one source")
    s.add_argument("--source", choices=["real", "synthetic"], required=True)

    args = ap.parse_args(argv)

    if args.cmd == "serve":
        from .server import make_server
        try:
            httpd = make_server(args.host, args.port, args.db)
        except OSError as exc:
            print(f"Cannot listen on {args.host}:{args.port} ({exc.strerror or exc}).")
            print(f"Is FingerprintLab already running? Try another port:  python run.py --port {args.port + 1}")
            return 1
        counts = httpd.store.counts()
        if counts["all"] == 0:
            n = httpd.store.add_many(synthetic.generate(500, 42), "synthetic")
            print(f"Empty database: added {n} SYNTHETIC fingerprints (seed 42).")
        url = f"http://{'localhost' if args.host in ('127.0.0.1', '0.0.0.0') else args.host}:{args.port}/"
        print(f"FingerprintLab running at {url}  (Ctrl+C to stop)")
        if args.host == "0.0.0.0":
            print(f"Others on the same network can open http://{_lan_ip()}:{args.port}/")
        print(f"Database: {args.db}  rows: {httpd.store.counts()}")
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
        return 0

    store = Store(args.db)
    if args.cmd == "seed":
        if args.replace:
            store.clear("synthetic")
        n = store.add_many(synthetic.generate(args.n, args.seed), "synthetic")
        print(f"Added {n} SYNTHETIC fingerprints (seed {args.seed}). Rows now: {store.counts()}")
    elif args.cmd == "report":
        summary = report.write_report(store.records(args.source), args.out, args.source, args.seed)
        j = summary["joint"]
        print(f"N = {summary['n']}, unique = {j['uniqueness'] * 100:.1f}%, entropy = {j['entropy']:.2f} bits")
        for p in summary["profiles"]:
            print(f"  {p['label']:<24} uniqueness {p['adaptive']['uniqueness'] * 100:5.1f}%   "
                  f"re-identified {p['linkability_adaptive'] * 100:5.1f}%")
        print(f"Wrote results to {args.out}/")
    elif args.cmd == "export-static":
        bundle = report.static_bundle(synthetic.generate(args.n, args.seed))
        path = spec.WEB_DIR / "data" / "demo.js"
        path.parent.mkdir(exist_ok=True)
        path.write_text(report.static_script(bundle), encoding="utf-8")
        print(f"Wrote {path} ({path.stat().st_size // 1024} KB)")
    elif args.cmd == "clear":
        print(f"Deleted {store.clear(args.source)} {args.source} rows.")
    store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
