#!/usr/bin/env python3
"""Command-line interface for computing PCF from a STEP file.

Usage:
  python compute_pcf_cli.py <step_file> [--bom <bom_file>] [--units mm|cm|m|inch]

Geometry is always the quantitative backbone:
- STEP + OCC gives volume_m3.
- Densities and emission factors map material -> mass_geom -> CO2e.
If a BOM CSV is provided, it is a semantic overlay:
- It supplies per-part materials (and optionally measured mass_kg).
- Geometry-derived mass remains the primary mass unless overridden explicitly.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime
from typing import Optional

try:
    from OCC.Core.STEPControl import STEPControl_Reader
    from OCC.Core.IFSelect import IFSelect_RetDone
    from OCC.Core.BRepGProp import brepgprop_VolumeProperties
    from OCC.Core.GProp import GProp_GProps

    _occ_available = True
except ImportError:
    _occ_available = False

from app.factor_mapper import load_densities, load_factors
from app.bom_mapper import load_bom, get_material, get_bom_mass


def compute_pcf(
    step_path: str,
    bom_path: Optional[str] = None,
    units: str = "mm",
) -> dict:
    """Compute the product carbon footprint (PCF) for a STEP file."""
    timestamp = datetime.utcnow().isoformat() + "Z"

    # If OCC is missing, short-circuit with a clear message
    if not _occ_available:
        calculation_context = {
            "iso_standard": "ISO 14067:2018",
            "software_version": "LCA-Kernel CLI",
            "timestamp_utc": timestamp,
            "length_unit": units,
            "bom_used": bool(bom_path),
            "bom_file": os.path.basename(bom_path) if bom_path else None,
            "bom_mass_used_for_qa": False,
            "system_boundary": (
                "Geometry processing unavailable; pythonOCC is not installed."
            ),
            "data_quality_notes": (
                "Install pythonOCC to enable STEP parsing and geometry-derived "
                "PCF calculation. Returning empty parts list."
            ),
            "geometry_processing": "unavailable",
            "factor_dataset": "",
            "density_table_version": "densities.json",
        }
        return {
            "legal_notice": (
                "Geometry processing unavailable because pythonOCC is not "
                "installed; no carbon footprint calculation was performed."
            ),
            "calculation_context": calculation_context,
            "parts": [],
        }

    # Load densities and factors
    densities = load_densities()  # {material: {"rho": float, "source": str}}
    factors = load_factors()      # {material: {"factor": float, ...}}

    bom_used = False
    any_bom_mass = False
    if bom_path:
        load_bom(bom_path)
        bom_used = True

    # Copy STEP into a temp file for OCC
    tmp_path = os.path.join(
        tempfile.gettempdir(),
        f"{os.path.basename(step_path)}_{os.getpid()}.step",
    )
    with open(step_path, "rb") as src, open(tmp_path, "wb") as dst:
        dst.write(src.read())

    reader = STEPControl_Reader()
    status = reader.ReadFile(tmp_path)
    if status != IFSelect_RetDone:
        os.remove(tmp_path)
        raise RuntimeError("Failed to read STEP file")

    reader.TransferRoots()
    parts = []

    # Unit handling
    length_scale_map = {
        "mm": 1e-3,
        "cm": 1e-2,
        "m": 1.0,
        "inch": 0.0254,
    }
    if units not in length_scale_map:
        os.remove(tmp_path)
        raise ValueError(
            f"Unsupported units '{units}'. "
            f"Allowed: {list(length_scale_map.keys())}"
        )
    length_scale = length_scale_map[units]

    dataset_src = ""
    for idx in range(1, reader.NbRootsForTransfer() + 1):
        part_id = str(idx)
        shape = reader.Shape(idx)
        props = GProp_GProps()
        brepgprop_VolumeProperties(shape, props)

        # OCC Mass() here is volume in native units^3
        vol_native = props.Mass()
        volume_m3 = vol_native * (length_scale ** 3)

        # BOM material overlay
        bom_mat = get_material(part_id)
        material = bom_mat if bom_mat else "Steel"

        # Resolve density
        dens_rec = densities.get(material)
        if dens_rec is None:
            # Try case-insensitive match
            for mname, rec in densities.items():
                if mname.lower() == material.lower():
                    dens_rec = rec
                    material = mname
                    break

        if dens_rec is None:
            # Fallback if still unknown
            rho = 0.0
            rho_src = "UNKNOWN"
        else:
            rho = float(dens_rec.get("rho", 0.0))
            rho_src = dens_rec.get("source", "")

        # Resolve emission factor
        info = factors.get(material)
        if info is None:
            # Try case-insensitive match
            for mname, rec in factors.items():
                if mname.lower() == material.lower():
                    info = rec
                    material = mname
                    break

        if info is None:
            factor = 0.0
            unit = "kgCO2e/kg"
            ds = ""
            ver = ""
            src_url = ""
        else:
            factor = float(info.get("factor", 0.0))
            unit = info.get("unit", "kgCO2e/kg")
            ds = info.get("dataset", "")
            ver = info.get("version", "")
            src_url = info.get("source_url", "")
        dataset_src = f"{ds} v{ver}" if ds and ver else ds

        # Geometry-derived mass
        mass_geom = volume_m3 * rho

        # BOM mass for QA
        mass_bom = get_bom_mass(part_id)
        mass_rel_diff = None
        any_bom_mass_here = False
        if mass_bom is not None:
            any_bom_mass = True
            any_bom_mass_here = True
            try:
                mass_bom_val = float(mass_bom)
                if mass_bom_val != 0.0:
                    mass_rel_diff = (mass_geom - mass_bom_val) / mass_bom_val
                mass_bom = mass_bom_val
            except Exception:
                # If BOM mass cannot be parsed, ignore it for QA
                mass_bom = None
                mass_rel_diff = None
                any_bom_mass_here = False

        # CO2e from geometry mass and factor
        co2e = mass_geom * factor

        part = {
            "part_number": part_id,
            "part_name": None,
            "material": material,
            "volume_m3": volume_m3,
            "mass_kg": mass_geom,
            "mass_bom_kg": mass_bom,
            "mass_relative_difference": mass_rel_diff,
            "emission_factor": factor,
            "emission_factor_unit": unit,
            "emission_factor_source": dataset_src,
            "total_co2e_kg": co2e,
            "circularity_index": None,
            "data_source": {
                "factor_dataset": ds,
                "factor_version": ver,
                "factor_unit": unit,
                "factor_source_url": src_url,
                "bom_mass_present": any_bom_mass_here,
            },
            "provenance": {
                "cad_file": os.path.basename(step_path),
                "part_id": part_id,
                "volume_m3": volume_m3,
                "density_kg_m3": rho,
                "density_source": rho_src,
                "emission_factor": factor,
                "emission_factor_unit": unit,
                "emission_factor_source": dataset_src,
                "bom_material": bom_mat,
                "bom_mass_kg": mass_bom,
                "calculation_date": timestamp,
                "manual_override": None,
            },
        }
        parts.append(part)

    calculation_context = {
        "iso_standard": "ISO 14067:2018",
        "factor_dataset": dataset_src,
        "density_table_version": "densities.json",
        "software_version": "LCA-Kernel CLI",
        "timestamp_utc": timestamp,
        "length_unit": units,
        "bom_used": bom_used,
        "bom_file": os.path.basename(bom_path) if bom_path else None,
        "bom_mass_used_for_qa": any_bom_mass,
        "system_boundary": "cradle-to-gate, embodied material only",
        "scope_description": (
            "Geometry-derived part volumes and masses combined with material "
            "emission factors. Manufacturing energy, assembly, transport, "
            "use-phase and end-of-life are currently excluded."
        ),
        "data_quality_notes": (
            "Densities and emission factors are generic; BOM materials and "
            "masses are optional. Geometry is assumed to represent solid "
            "material; results are indicative and should be validated before "
            "regulatory or contractual use."
        ),
    }

    result = {
        "legal_notice": (
            "Indicative only. Audit against ISO 14044/67 required for "
            "regulatory filings. This is a partial cradle-to-gate CFP "
            "based on geometry-derived mass and material emission factors; "
            "manufacturing energy, use-phase, and end-of-life are excluded."
        ),
        "calculation_context": calculation_context,
        "parts": parts,
    }

    os.remove(tmp_path)
    return result


def main():
    parser = argparse.ArgumentParser(description="Compute PCF from a STEP file.")
    parser.add_argument("step_path", help="Path to the STEP file")
    parser.add_argument(
        "--bom",
        dest="bom_path",
        help="Optional BOM CSV (columns: part_id, material, [mass_kg])",
    )
    parser.add_argument(
        "--units",
        choices=["mm", "cm", "m", "inch"],
        default="mm",
        help="Length unit of the STEP model (default: mm).",
    )
    args = parser.parse_args()

    try:
        output = compute_pcf(args.step_path, args.bom_path, args.units)
        json.dump(output, sys.stdout, indent=2)
        sys.stdout.write("\n")
    except Exception as exc:
        sys.stderr.write(f"Error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------------
# Example usage:
#   python compute_pcf_cli.py model.step                     # default (mm)
#   python compute_pcf_cli.py model.step --units cm
#   python compute_pcf_cli.py model.step --units m
#   python compute_pcf_cli.py model.step --units inch
#   python compute_pcf_cli.py model.step --bom bom.csv --units mm
# ---------------------------------------------------------------------------
