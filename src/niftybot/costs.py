"""Transaction costs for buying and selling NSE index options at Zerodha.

Rates from https://zerodha.com/charges and Zerodha support (checked 11 Dec 2026):
  brokerage   flat ₹20 per executed order
  STT         0.15% of premium on the sell side (raised from 0.1% on 1 Apr 2026)
  NSE txn     0.03553% of premium
  SEBI        ₹10 per crore
  stamp duty  0.003% of premium on the buy side
  GST         18% on (brokerage + SEBI + transaction charges)

Options held to expiry and exercised pay STT on intrinsic value instead. The bot
always squares off before expiry, so that case is not modelled.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OptionCostModel:
    brokerage_per_order: float = 20.0
    stt_sell_pct: float = 0.0015
    exchange_txn_pct: float = 0.0003553
    sebi_per_crore: float = 10.0
    stamp_buy_pct: float = 0.00003
    gst_pct: float = 0.18

    def order_cost(self, premium: float, qty: int, side: str) -> float:
        """All charges for one executed order of `qty` units (lots x lot size), in ₹."""
        if qty <= 0:
            return 0.0
        side = side.upper()
        if side not in ("BUY", "SELL"):
            raise ValueError(f"side must be BUY or SELL, got {side!r}")
        turnover = abs(premium) * qty
        brokerage = self.brokerage_per_order
        txn = self.exchange_txn_pct * turnover
        sebi = self.sebi_per_crore * turnover / 1e7
        stt = self.stt_sell_pct * turnover if side == "SELL" else 0.0
        stamp = self.stamp_buy_pct * turnover if side == "BUY" else 0.0
        gst = self.gst_pct * (brokerage + txn + sebi)
        return brokerage + txn + sebi + stt + stamp + gst

    def round_trip(self, entry: float, exit: float, qty: int) -> float:
        return self.order_cost(entry, qty, "BUY") + self.order_cost(exit, qty, "SELL")
