#!/usr/bin/env python3
"""Command-line interface for computing PCF from a STEP file.

Usage:
  python compute_pcf_cli.py <step_file> [--bom <bom_file>]

The script mirrors the FastAPI endpoint logic in app/main.py but runs
standalone and prints the resulting JSON to stdout.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime

from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.BRepGProp import brepgprop_VolumeProperties
from OCC.Core.GProp import GProp_GProps

from app.factor_mapper import load_densities, load_factors


def compute_pcf(step_path: str, bom_path: str | None = None):
    densities = load_densities()
    factors = load_factors()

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
    timestamp = datetime.utcnow().isoformat() + "Z"

    material = "Steel"

    for idx in range(1, reader.NbRootsForTransfer() + 1):
        shape = reader.Shape(idx)
        props = GProp_GProps()
        brepgprop_VolumeProperties(shape, props)

        # OCC gives volume in the model's native units.
        # For STEP models exported in mm, Mass() is mm³; convert mm³ -> m³.
        vol_mm3 = props.Mass()
        vol = vol_mm3 / 1e9  # mm³ → m³

        rho, rho_src = densities.get(material, (0.0, "unknown"))
        mass = vol * rho

        info = factors.get(material, {})
        factor = info.get("factor", 0.0)
        unit = info.get("unit", "kgCO2e/kg")
        ds = info.get("dataset", "")
        ver = info.get("version", "")
        dataset_src = f"{ds} v{ver}" if ds and ver else ds
        co2e = mass * factor

        part = {
            "part_number": str(idx),
            "part_name": None,
            "material": material,
            "volume_m3": vol,
            "mass_kg": mass,
            "emission_factor": factor,
            "emission_factor_unit": unit,
            "emission_factor_source": dataset_src,
            "total_co2e_kg": co2e,
            "circularity_index": None,
            "provenance": {
                "cad_file": os.path.basename(step_path),
                "part_id": str(idx),
                "volume_m3": vol,
                "density_kg_m3": rho,
                "density_source": rho_src,
                "emission_factor": factor,
                "emission_factor_unit": unit,
                "emission_factor_source": dataset_src,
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
    }

    result = {
        "legal_notice": (
            "Indicative only. Audit against ISO 14044/67 required for "
            "regulatory filings."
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
        "--bom", dest="bom_path", help="Optional BOM file (currently unused)"
    )
    args = parser.parse_args()

    try:
        output = compute_pcf(args.step_path, args.bom_path)
        json.dump(output, sys.stdout, indent=2)
        sys.stdout.write("\n")
    except Exception as exc:
        sys.stderr.write(f"Error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
