"""Deterministic Decimal-exact unit parsing, conversion, and pack ceiling calculation."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Dict, Optional, Tuple


class IncompatibleUnitError(ValueError):
    """Raised when converting across incompatible unit families without an explicit density rule."""


@dataclass(frozen=True)
class UnitSpec:
    family: str  # MASS | VOLUME | COUNT | LENGTH
    factor_to_base: Decimal
    base_unit: str


UNIT_SPECS: Dict[str, UnitSpec] = {
    "mg": UnitSpec("MASS", Decimal("0.001"), "g"),
    "g": UnitSpec("MASS", Decimal("1"), "g"),
    "gm": UnitSpec("MASS", Decimal("1"), "g"),
    "gms": UnitSpec("MASS", Decimal("1"), "g"),
    "gram": UnitSpec("MASS", Decimal("1"), "g"),
    "grams": UnitSpec("MASS", Decimal("1"), "g"),
    "kg": UnitSpec("MASS", Decimal("1000"), "g"),
    "kgs": UnitSpec("MASS", Decimal("1000"), "g"),
    "ml": UnitSpec("VOLUME", Decimal("1"), "ml"),
    "l": UnitSpec("VOLUME", Decimal("1000"), "ml"),
    "ltr": UnitSpec("VOLUME", Decimal("1000"), "ml"),
    "litre": UnitSpec("VOLUME", Decimal("1000"), "ml"),
    "litres": UnitSpec("VOLUME", Decimal("1000"), "ml"),
    "liter": UnitSpec("VOLUME", Decimal("1000"), "ml"),
    "tsp": UnitSpec("VOLUME", Decimal("5"), "ml"),
    "tbsp": UnitSpec("VOLUME", Decimal("15"), "ml"),
    "cup": UnitSpec("VOLUME", Decimal("240"), "ml"),
    "cups": UnitSpec("VOLUME", Decimal("240"), "ml"),
    "pc": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "pcs": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "piece": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "pieces": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "pack": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "packs": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "egg": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "eggs": UnitSpec("COUNT", Decimal("1"), "pcs"),
    "m": UnitSpec("LENGTH", Decimal("1"), "m"),
}

_QTY_PATTERN = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([a-zA-Z]+)\s*$")


def parse_quantity_string(raw: Optional[str]) -> Optional[Tuple[Decimal, UnitSpec]]:
    """Parse quantity strings like '750g', '1.2 L', '500 ml', '6 pcs' into (Decimal, UnitSpec)."""
    if not raw:
        return None
    m = _QTY_PATTERN.match(raw)
    if not m:
        return None
    num_str, unit_str = m.group(1), m.group(2).lower()
    spec = UNIT_SPECS.get(unit_str)
    if spec is None:
        return None
    try:
        val = Decimal(num_str)
    except InvalidOperation:
        return None
    if val <= 0:
        return None
    return val, spec


def to_base_quantity(amount: Decimal, unit: str) -> Tuple[Decimal, UnitSpec]:
    spec = UNIT_SPECS.get((unit or "").strip().lower())
    if spec is None:
        raise IncompatibleUnitError(f"Unsupported unit '{unit}'")
    return amount * spec.factor_to_base, spec


def convert_quantity(amount: Decimal, from_unit: str, to_unit: str) -> Decimal:
    """Strictly convert within the same unit dimension; forbid silent mass<->volume conversion."""
    base_val, from_spec = to_base_quantity(amount, from_unit)
    to_spec = UNIT_SPECS.get((to_unit or "").strip().lower())
    if to_spec is None:
        raise IncompatibleUnitError(f"Unsupported target unit '{to_unit}'")
    if from_spec.family != to_spec.family:
        raise IncompatibleUnitError(
            f"Incompatible unit families: cannot convert '{from_unit}' ({from_spec.family}) to '{to_unit}' ({to_spec.family}) without density rule"
        )
    return base_val / to_spec.factor_to_base


def format_base_quantity(base_qty: Decimal, base_unit: str) -> str:
    if base_qty <= 0:
        return f"0 {base_unit}"
    if base_unit == "g" and base_qty >= Decimal("1000"):
        kg_str = f"{(base_qty / Decimal('1000')).normalize():f}"
        if "." in kg_str:
            kg_str = kg_str.rstrip("0").rstrip(".")
        return f"{kg_str} kg"
    if base_unit == "ml" and base_qty >= Decimal("1000"):
        l_str = f"{(base_qty / Decimal('1000')).normalize():f}"
        if "." in l_str:
            l_str = l_str.rstrip("0").rstrip(".")
        return f"{l_str} L"
    text = f"{base_qty.quantize(Decimal('0.01')):f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return f"{text} {base_unit}"


@dataclass(frozen=True)
class PackPlanResult:
    compatible: bool
    pack_count: int
    total_supplied_display: str
    unused_display: Optional[str]
    reason: str


def compute_pack_plan(
    required_qty: Optional[Decimal],
    required_unit: Optional[str],
    package_qty: Optional[Decimal],
    package_unit: Optional[str],
    default_packs: int = 1,
) -> PackPlanResult:
    """
    Compute exact ceiling packs required and transparent unused quantity.
    If required measurement is culinary-approximate ('As needed' / missing), defaults cleanly to `default_packs`.
    If explicit required and package units belong to incompatible dimensions (e.g. '750 g' vs '500 ml' or '9 m'),
    returns compatible=False rather than silently converting!
    """
    if package_qty is None or not package_unit or package_qty <= 0:
        return PackPlanResult(
            compatible=True,
            pack_count=max(1, default_packs),
            total_supplied_display=f"{max(1, default_packs)} pack",
            unused_display=None,
            reason="Standard pack selected",
        )

    pack_spec = UNIT_SPECS.get(package_unit.strip().lower())
    if pack_spec is None:
        return PackPlanResult(False, 0, "", None, f"Unknown package unit '{package_unit}'")

    if required_qty is None or not required_unit:
        total_base = package_qty * pack_spec.factor_to_base * Decimal(max(1, default_packs))
        return PackPlanResult(
            compatible=True,
            pack_count=max(1, default_packs),
            total_supplied_display=format_base_quantity(total_base, pack_spec.base_unit),
            unused_display=None,
            reason="Approximate culinary quantity mapped to 1 standard pack",
        )

    req_spec = UNIT_SPECS.get(required_unit.strip().lower())
    if req_spec is None:
        total_base = package_qty * pack_spec.factor_to_base * Decimal(max(1, default_packs))
        return PackPlanResult(
            compatible=True,
            pack_count=max(1, default_packs),
            total_supplied_display=format_base_quantity(total_base, pack_spec.base_unit),
            unused_display=None,
            reason=f"Culinary unit '{required_unit}' mapped cleanly to {max(1, default_packs)} pack",
        )

    if req_spec.family != pack_spec.family:
        return PackPlanResult(
            compatible=False,
            pack_count=0,
            total_supplied_display="",
            unused_display=None,
            reason=f"Unit dimension mismatch ({req_spec.family} vs {pack_spec.family})",
        )

    req_base = required_qty * req_spec.factor_to_base
    one_pack_base = package_qty * pack_spec.factor_to_base
    ratio = req_base / one_pack_base
    packs = max(1, int(math.ceil(float(ratio))))
    supplied_base = one_pack_base * Decimal(packs)
    unused_base = max(Decimal("0"), supplied_base - req_base)

    return PackPlanResult(
        compatible=True,
        pack_count=packs,
        total_supplied_display=format_base_quantity(supplied_base, pack_spec.base_unit),
        unused_display=format_base_quantity(unused_base, pack_spec.base_unit) if unused_base > 0 else "0",
        reason=f"Needed {format_base_quantity(req_base, req_spec.base_unit)}; {packs} x {package_qty:g} {package_unit} covers need",
    )
