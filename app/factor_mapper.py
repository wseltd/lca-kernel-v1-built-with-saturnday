"""
factor_mapper.py

Load emission factors and densities for LCA-Kernel.

This version supports multiple factor datasets and regions:
- Factors are loaded from app/data/factors/*.csv
- Each CSV must have columns:
    material,factor,unit,dataset,version,source_url
  Optional: region (defaults to "GLOBAL" if missing/blank)

load_factors(region=None) returns a mapping:
    material_name -> {
        "factor": float,
        "unit": str,
        "dataset": str,
        "version": str,
        "region": str,
        "source_url": str,
    }

If region is provided (e.g. "US", "UK", "EU"), we try in order:
  1) any record for that material with rec['region'] == region (case-insensitive)
  2) else, the first available record for that material.

If region is None, we simply choose the first available record per material.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

DATA_DIR = Path(__file__).resolve().parent / "data"


def load_densities() -> Dict[str, Tuple[float, str]]:
    """Load material densities from densities.json.

    Returns a mapping: material_name -> (density_kg_m3, source).
    """
    densities_path = DATA_DIR / "densities.json"
    if not densities_path.is_file():
        return {}

    with densities_path.open(encoding="utf-8") as f:
        raw = json.load(f)

    result: Dict[str, Tuple[float, str]] = {}
    for material, entry in raw.items():
        rho = float(entry.get("rho", 0.0))
        source = entry.get("source", "unknown")
        result[material] = (rho, source)
    return result


def _load_raw_factors() -> Dict[str, list[Dict[str, Any]]]:
    """Load all factor CSVs into a mapping: material -> list of records."""
    factors_dir = DATA_DIR / "factors"
    material_map: Dict[str, list[Dict[str, Any]]] = {}

    if not factors_dir.is_dir():
        return material_map

    for csv_path in factors_dir.glob("*.csv"):
        with csv_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            required = {
                "material",
                "factor",
                "unit",
                "dataset",
                "version",
            }
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError(
                    f"Factor CSV {csv_path} missing required columns: {missing}. "
                    f"Columns present: {reader.fieldnames}"
                )

            for row in reader:
                material = row["material"].strip()
                if not material:
                    continue

                try:
                    factor_val = float(row["factor"])
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid factor value '{row['factor']}' "
                        f"for material '{material}' in {csv_path}"
                    ) from exc

                region = row.get("region", "").strip() or "GLOBAL"
                rec = {
                    "factor": factor_val,
                    "unit": row.get("unit", "").strip() or "kgCO2e/kg",
                    "dataset": row.get("dataset", "").strip(),
                    "version": row.get("version", "").strip(),
                    "region": region,
                    "source_url": row.get("source_url", "").strip(),
                }

                material_map.setdefault(material, []).append(rec)

    return material_map


def load_factors(region: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """
    Return factor mapping keyed by material name.

    region: optional region code, e.g. "US", "UK", "EU".
    """
    raw = _load_raw_factors()
    result: Dict[str, Dict[str, Any]] = {}
    region_norm = region.lower() if region else None

    for material, recs in raw.items():
        chosen: Optional[Dict[str, Any]] = None

        if region_norm:
            for rec in recs:
                if rec.get("region", "").lower() == region_norm:
                    chosen = rec
                    break

        if chosen is None:
            chosen = recs[0]

        result[material] = chosen

    return result
