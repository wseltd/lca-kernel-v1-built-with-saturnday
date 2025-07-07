import json
import csv
import glob
from pathlib import Path
from pydantic import BaseModel, ValidationError
from typing import Dict, Tuple

# Pydantic model for densities
class DensityEntry(BaseModel):
    rho: float
    source: str

# Required columns for factor CSVs
REQUIRED_FACTOR_FIELDS = {"material", "factor", "unit", "dataset", "version", "source_url"}

def load_densities(path: Path = Path(__file__).parent.parent / "data" / "densities.json") -> Dict[str, Tuple[float, str]]:
    raw = json.loads(path.read_text())
    validated: Dict[str, DensityEntry] = {}
    for mat, entry in raw.items():
        try:
            validated[mat] = DensityEntry(**entry)
        except ValidationError as e:
            raise ValueError(f"Invalid density entry for '{mat}': {e}")
    return {mat: (d.rho, d.source) for mat, d in validated.items()}

def load_factors(folder: Path = Path(__file__).parent.parent / "data" / "factors") -> Dict[str, Dict]:
    table: Dict[str, Dict] = {}
    for fp in folder.glob("*.csv"):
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
