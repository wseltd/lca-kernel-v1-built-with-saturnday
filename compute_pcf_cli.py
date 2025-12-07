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

from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.BRepGProp import brepgprop_VolumeProperties
from OCC.Core.GProp import GProp_GProps

from app.factor_mapper import load_densities, load_factors
from app.bom_mapper import load_bom, get_material, get_bom_mass


def compute_pcf(
    step_path: str,
    bom_path: Optional[str] = None,
    units: str = "mm",
) -> dict:
    """Compute the product carbon footprint (PCF) for a STEP file.

    Parameters
    ----------
    step_path:
        Path to the STEP file.
    bom_path:
        Optional BOM CSV. If provided, it supplies per-part materials and
        optional measured mass_kg for QA. Geometry still drives volume.
    units:
        Length unit used in the STEP model. Allowed values are:
        'mm', 'cm', 'm', 'inch'. The raw volume returned by OCC
        (in the model's native cubic units) is converted to cubic
        metres using a length scale factor.
    """
    densities = load_densities()
    factors = load_factors()

    # Load BOM if provided
    bom_used = False
    any_bom_mass = False
    if bom_path:
        load_bom(bom_path)
        bom_used = True

    # Copy STEP to a temporary file; OCC expects a filesystem path.
    tmp_path = os.path.join(
        tempfile.gettempdir(),
        f"{os.path.basename(step_path)}_{os.getpid()}.step",
    )
    with open(step_path, "rb") as src, open(tmp_path, "wb") as dst:
        dst.write(src.read())

    # Read STEP file.
    reader = STEPControl_Reader()
    status = reader.ReadFile(tmp_path)
    if status != IFSelect_RetDone:
        os.remove(tmp_path)
        raise RuntimeError("Failed to read STEP file")

    reader.TransferRoots()
    parts = []
    timestamp = datetime.utcnow().isoformat() + "Z"

    # Length-scale mapping to metres.
    length_scale_map = {
        "mm": 1e-3,
        "cm": 1e-2,
        "m": 1.0,
        "inch": 0.0254,
    }
    if units not in length_scale_map:
        raise ValueError(
            f"Unsupported units '{units}'. "
            f"Allowed: {list(length_scale_map.keys())}"
        )
    length_scale = length_scale_map[units]

    for idx in range(1, reader.NbRootsForTransfer() + 1):
        part_id = str(idx)
        shape = reader.Shape(idx)
        props = GProp_GProps()
        brepgprop_VolumeProperties(shape, props)

        # STEP geometry -> volume in m³
        vol_native = props.Mass()
        volume_m3 = vol_native * (length_scale ** 3)

        # Material from BOM if available, otherwise default Steel
        bom_mat = get_material(part_id)
        material = bom_mat if bom_mat else "Steel"

        # Densities and emission factors
        if material not in densities:
            # Fallback to steel if unknown material
            material = "Steel"
        rho, rho_src = densities.get(material, (0.0, "unknown"))

        info = factors.get(material, {})
        factor = info.get("factor", 0.0)
        unit = info.get("unit", "kgCO2e/kg")
        ds = info.get("dataset", "")
        ver = info.get("version", "")
        src_url = info.get("source_url", "")
        dataset_src = f"{ds} v{ver}" if ds and ver else ds

        # Geometry-derived mass
        mass_geom = volume_m3 * rho

        # BOM mass, if provided
        mass_bom = get_bom_mass(part_id)
        mass_rel_diff = None
        if mass_bom is not None:
            any_bom_mass = True
            if mass_bom != 0.0:
                mass_rel_diff = (mass_geom - mass_bom) / mass_bom

        # Use geometry mass as primary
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
