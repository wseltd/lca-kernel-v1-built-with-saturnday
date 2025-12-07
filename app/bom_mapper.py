"""Utility module for loading a Bill of Materials (BOM) CSV and querying
material and mass per part.

The module provides lazy loading: call ``load_bom(csv_path)`` once to load
data into memory. Subsequent calls to ``get_material(part_id)`` and
``get_bom_mass(part_id)`` will return values from the loaded BOM. If no BOM
has been loaded, these functions return ``None``.
"""

import csv
from typing import Dict, Optional


# Internal storage for BOM data:
# mapping part_id -> {"material": str, "mass_kg": Optional[float]}
_BOM_DATA: Optional[Dict[str, Dict[str, Optional[float]]]] = None


def load_bom(csv_path: str) -> None:
    """Load BOM data from a CSV file.

    The CSV must contain at least the columns ``part_id`` and ``material``.
    An optional ``mass_kg`` column can provide a measured mass for the part.
    The function populates a module-level dictionary used by the query helpers.
    """
    global _BOM_DATA

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)

        # Validate required columns
        required = {"part_id", "material"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"BOM CSV missing required columns: {missing}")

        data: Dict[str, Dict[str, Optional[float]]] = {}
        for row in reader:
            part_id = str(row["part_id"]).strip()
            material = row["material"].strip()
            mass_raw = row.get("mass_kg")

            if mass_raw is None or mass_raw == "":
                mass_val: Optional[float] = None
            else:
                try:
                    mass_val = float(mass_raw)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid mass_kg value '{mass_raw}' for part_id '{part_id}'"
                    ) from exc

            data[part_id] = {"material": material, "mass_kg": mass_val}

        _BOM_DATA = data


def get_material(part_id: str) -> Optional[str]:
    """Return the material name for *part_id* from the loaded BOM, or None."""
    if _BOM_DATA is None:
        return None
    entry = _BOM_DATA.get(part_id)
    return entry["material"] if entry else None


def get_bom_mass(part_id: str) -> Optional[float]:
    """Return the BOM mass (kg) for *part_id*, or None if not present."""
    if _BOM_DATA is None:
        return None
    entry = _BOM_DATA.get(part_id)
    return entry["mass_kg"] if entry else None
