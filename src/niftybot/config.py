"""Read config/config.toml into typed parameter objects."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .backtest import Instrument
from .risk import RiskParams
from .strategy import StrategyParams
from .zerohero import ZeroHeroParams


@dataclass(frozen=True)
class Settings:
    instrument: Instrument
    strategy: StrategyParams
    risk: RiskParams
    slippage_points: float
    iv_multiplier: float
    data_dir: Path
    zero_hero: ZeroHeroParams = ZeroHeroParams()


def load_settings(path: str | Path) -> Settings:
    path = Path(path)
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    inst = dict(raw.get("instrument", {}))
    inst.pop("underlying", None)
    if inst.get("expiry_weekday") == "auto":
        inst["expiry_weekday"] = None
    data_dir = Path(raw.get("data", {}).get("dir", "data"))
    if not data_dir.is_absolute():
        data_dir = (path.parent.parent / data_dir).resolve()
    ex = raw.get("execution", {})
    return Settings(
        instrument=Instrument(**inst),
        strategy=StrategyParams(**raw.get("strategy", {})),
        risk=RiskParams(**raw.get("risk", {})),
        slippage_points=float(ex.get("slippage_points", 0.5)),
        iv_multiplier=float(ex.get("iv_multiplier", 1.0)),
        data_dir=data_dir,
        zero_hero=ZeroHeroParams(**raw.get("zero_hero", {})),
    )
