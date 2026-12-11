"""Command line entry point: `niftybot <command>`."""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from .backtest import run_backtest
from .config import load_settings
from .data import load_intraday, load_vix, save_intraday, save_vix
from .report import format_summary, summarize

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "config.toml"


def _load(args, s):
    folder = Path(args.data or s.data_dir)
    spot = load_intraday(folder / f"NIFTY_{args.interval}.csv")
    # Drop incomplete sessions (e.g. today, fetched mid-day).
    counts = spot.groupby(spot.index.date).size()
    full = counts[counts >= 0.9 * counts.mode().iloc[0]].index
    spot = spot[pd.Index(spot.index.date).isin(full)]
    vix_path = folder / "INDIAVIX.csv"
    vix = load_vix(vix_path) if vix_path.exists() else None
    return spot, vix


def cmd_backtest(args) -> None:
    s = load_settings(args.config)
    spot, vix = _load(args, s)
    strategy = s.strategy
    overrides = {k: v for k, v in (("target_pct", args.target), ("stop_pct", args.stop)) if v is not None}
    if overrides:
        strategy = dataclasses.replace(strategy, **overrides)
    result = run_backtest(spot, vix, strategy, s.risk, s.instrument,
                          slippage_points=s.slippage_points, iv_multiplier=s.iv_multiplier)
    summary = summarize(result, s.risk.starting_capital)
    print(format_summary(summary))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    result.trades_frame().to_csv(out / "trades.csv", index=False)
    result.equity.to_csv(out / "equity.csv")
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(f"\nTrades, equity curve and summary written to {out}/")


def cmd_zero_hero(args) -> None:
    from .zerohero import run_zero_hero

    s = load_settings(args.config)
    if not s.zero_hero.enabled and not args.force:
        raise SystemExit("zero_hero is switched off in this config (enabled = false). Use --force to test it anyway.")
    spot, vix = _load(args, s)
    res = run_zero_hero(spot, vix, s.strategy, s.zero_hero, s.instrument.lot_size, s.instrument.strike_step,
                        s.instrument.expiry_weekday, slippage_points=s.slippage_points,
                        iv_multiplier=s.iv_multiplier * args.iv_bump)
    print(format_summary(res.summary()))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res.frame().to_csv(out / "zero_hero.csv", index=False)
    print(f"\nExpiry-day log written to {out}/zero_hero.csv")
    print("Warning: far out-of-the-money prices are estimated and likely too cheap. Trust paper trading, not this.")


def cmd_condor_backtest(args) -> None:
    from .condor import CondorParams, run_condor_backtest

    s = load_settings(args.config)
    spot, vix = _load(args, s)
    p = CondorParams(k_moves=args.k, wing=args.wing)
    t = run_condor_backtest(spot, vix, p, slippage_points=s.slippage_points,
                            expiry_weekday=s.instrument.expiry_weekday)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "condor.csv", index=False)
    by_year = t.groupby(pd.to_datetime(t["entry_date"]).dt.year)["net_pnl"].sum()
    print(f"Weeks: {len(t)}  wins: {(t.net_pnl > 0).mean():.0%}  net: Rs {t.net_pnl.sum():,.0f}  "
          f"worst week: Rs {t.net_pnl.min():,.0f}")
    for y, v in by_year.items():
        print(f"  {y}: Rs {v:,.0f}")
    print(f"Log written to {out}/condor.csv. Prices are estimates; paper trading uses real ones.")


def cmd_paper_condor(args) -> None:
    import time as _time

    from . import kite as kite_mod
    from .condor import CondorParams
    from .paper import PaperBook, report, step

    s = load_settings(args.config)
    book = PaperBook(s.data_dir / "paper")
    if args.report:
        print(report(book))
        return
    kite = kite_mod._client()
    p = CondorParams(lots=args.lots, k_moves=args.k, wing=args.wing)
    print(f"Iron condor: short strikes {args.k} expected moves away, protection {args.wing} points further, "
          f"{args.lots} lot(s), risk pot Rs {args.risk_pot:,.0f}" + (" (off)" if not args.risk_pot else ""))
    print("PAPER TRADING ONLY: no orders are placed. Logs in", book.folder)
    force = args.force_entry
    while True:
        now = dt.datetime.now()
        try:
            for m in step(kite, now, book, p, force_entry=force, risk_pot=args.risk_pot):
                print(f"[{now:%H:%M}] {m}")
        except Exception as exc:  # keep watching; most errors are network blips or an expired login
            hint = " (log in again with kite-login)" if "token" in str(exc).lower() else ""
            print(f"[{now:%H:%M}] Could not check prices: {exc}{hint}")
        if book.load().get("open"):
            force = False
        if args.once or now.time() >= dt.time(15, 35):
            break
        _time.sleep(args.every * 60)


def cmd_fetch_yahoo(args) -> None:
    from .data import fetch_yahoo

    s = load_settings(args.config)
    folder = Path(args.data or s.data_dir)
    period = "60d" if args.interval in ("5m", "15m") else "7d"
    spot, vix = fetch_yahoo(args.interval, period)
    merged = save_intraday(spot, folder / f"NIFTY_{args.interval}.csv")
    save_vix(vix, folder / "INDIAVIX.csv")
    days = len(set(merged.index.date))
    print(f"{args.index} {args.interval}: {days} days stored, {merged.index[0]} to {merged.index[-1]}")


def cmd_fetch_kite(args) -> None:
    from . import kite

    s = load_settings(args.config)
    folder = Path(args.data or s.data_dir)
    end = dt.date.today()
    start = end - dt.timedelta(days=int(args.years * 365))
    kite_interval = {"5m": "5minute", "15m": "15minute", "1m": "minute"}[args.interval]
    df = kite.fetch_index_intraday(start, end, kite_interval, index=args.index)
    merged = save_intraday(df, folder / f"{args.index}_{args.interval}.csv")
    print(f"{args.index} {args.interval}: {len(set(merged.index.date))} days stored, {merged.index[0]} to {merged.index[-1]}")
    vix = save_vix(kite.fetch_vix_daily(start - dt.timedelta(days=10), end), folder / "INDIAVIX.csv")
    print(f"India VIX: {len(vix)} days stored")


def cmd_sample_data(args) -> None:
    from .sample_data import synthetic_intraday

    s = load_settings(args.config)
    folder = Path(args.data or s.data_dir)
    spot, vix = synthetic_intraday(days=args.days, seed=args.seed)
    save_intraday(spot, folder / "NIFTY_5m.csv", merge=False)
    save_vix(vix, folder / "INDIAVIX.csv", merge=False)
    print(f"Wrote SYNTHETIC data to {folder}/ (for testing only)")


def cmd_kite_login(args) -> None:
    from . import kite

    if not args.request_token:
        print("1. Open this URL, log in to Zerodha, and copy request_token from the redirect URL:")
        print("  ", kite.login_url())
        print("2. Run: niftybot kite-login --request-token <token>")
        return
    kite.exchange_request_token(args.request_token)
    print(f"Logged in. Today's access token is saved in {kite.TOKEN_FILE.name} (valid until tomorrow morning).")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="niftybot", description="Intraday Nifty option buying bot")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("backtest", help="run a backtest on stored data")
    b.add_argument("--data")
    b.add_argument("--interval", default="5m")
    b.add_argument("--out", default="results")
    b.add_argument("--target", type=float, help="override fixed premium target, e.g. 0.05")
    b.add_argument("--stop", type=float, help="override premium stop, e.g. 0.25")
    b.set_defaults(func=cmd_backtest)

    z = sub.add_parser("zero-hero", help="backtest the zero-to-hero expiry-day side bet")
    z.add_argument("--data")
    z.add_argument("--interval", default="5m")
    z.add_argument("--out", default="results")
    z.add_argument("--force", action="store_true", help="run even if switched off in the config")
    z.add_argument("--iv-bump", type=float, default=1.0, help="multiply estimated IV, e.g. 1.3 to price OTM options dearer")
    z.set_defaults(func=cmd_zero_hero)

    cb = sub.add_parser("condor-backtest", help="backtest the weekly Nifty iron condor")
    cb.add_argument("--data")
    cb.add_argument("--interval", default="5m")
    cb.add_argument("--out", default="results")
    cb.add_argument("--k", type=float, default=1.0, help="short strikes this many expected moves away")
    cb.add_argument("--wing", type=int, default=400, help="protection this many points further out")
    cb.set_defaults(func=cmd_condor_backtest)

    pc = sub.add_parser("paper-condor", help="paper trade the iron condor on live Kite prices (never places orders)")
    pc.add_argument("--once", action="store_true", help="check once and exit")
    pc.add_argument("--every", type=float, default=5, help="minutes between checks (default 5)")
    pc.add_argument("--force-entry", action="store_true", help="open a paper condor now, even mid-week")
    pc.add_argument("--lots", type=int, default=1)
    pc.add_argument("--k", type=float, default=0.75, help="short strikes this many expected moves away (final: 0.75)")
    pc.add_argument("--wing", type=int, default=150, help="protection this many points further out (final: 150)")
    pc.add_argument("--risk-pot", type=float, default=10000, help="total money you accept to lose; 0 = no limit")
    pc.add_argument("--report", action="store_true", help="show the paper trading results so far")
    pc.set_defaults(func=cmd_paper_condor)

    fy = sub.add_parser("fetch-yahoo", help="download free Nifty intraday + India VIX (merged into data/)")
    fy.add_argument("--data")
    fy.add_argument("--interval", default="5m", choices=["1m", "5m", "15m"])
    fy.set_defaults(func=cmd_fetch_yahoo)

    fk = sub.add_parser("fetch-kite", help="download Nifty index intraday history from Kite")
    fk.add_argument("--data")
    fk.add_argument("--interval", default="5m", choices=["1m", "5m", "15m"])
    fk.add_argument("--years", type=float, default=3)
    fk.add_argument("--index", default="NIFTY", choices=["NIFTY", "BANKNIFTY", "SENSEX"])
    fk.set_defaults(func=cmd_fetch_kite)

    sd = sub.add_parser("sample-data", help="write synthetic data for testing")
    sd.add_argument("--data")
    sd.add_argument("--days", type=int, default=60)
    sd.add_argument("--seed", type=int, default=7)
    sd.set_defaults(func=cmd_sample_data)

    kl = sub.add_parser("kite-login", help="daily Zerodha login")
    kl.add_argument("--request-token")
    kl.set_defaults(func=cmd_kite_login)

    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
