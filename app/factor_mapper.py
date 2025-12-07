import json
import csv
from importlib import resources
from pathlib import Path
from typing import Dict, Tuple
from pydantic import BaseModel, ValidationError

# Pydantic model for densities
class DensityEntry(BaseModel):
    rho: float
    source: str

# Required columns for factor CSVs
REQUIRED_FACTOR_FIELDS = {"material", "factor", "unit", "dataset", "version", "source_url"}

def _resolve_data_dir():
    package_root = resources.files("app")
    data_dir = package_root / "data"
    if data_dir.is_dir():
        return data_dir
    fallback_dir = package_root.joinpath("..").joinpath("data")
    if fallback_dir.is_dir():
        return fallback_dir
    return data_dir

def load_densities(path: Path | None = None) -> Dict[str, Tuple[float, str]]:
    if path:
        data_path = path
    else:
        data_path = _resolve_data_dir() / "densities.json"
    raw = json.loads(data_path.read_text())
    validated: Dict[str, DensityEntry] = {}
    for mat, entry in raw.items():
        try:
            validated[mat] = DensityEntry(**entry)
        except ValidationError as e:
            raise ValueError(f"Invalid density entry for '{mat}': {e}")
    return {mat: (d.rho, d.source) for mat, d in validated.items()}

def load_factors(folder: Path | None = None) -> Dict[str, Dict]:
    if folder:
        factor_dir = folder
    else:
        factor_dir = _resolve_data_dir() / "factors"
    table: Dict[str, Dict] = {}
    if not factor_dir.is_dir():
        return table
    for fp in factor_dir.iterdir():
        if not fp.is_file() or not fp.name.endswith(".csv"):
            continue
        with fp.open() as f:
            reader = csv.DictReader(f)
            missing = REQUIRED_FACTOR_FIELDS - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"Missing columns {missing} in {fp.name}")
            for row in reader:
                mat = row["material"]
                table[mat] = {
                    "factor": float(row["factor"]),
                    "unit": row["unit"],
                    "dataset": row["dataset"],
                    "version": row["version"],
                    "source_url": row["source_url"],
                }
    return table
