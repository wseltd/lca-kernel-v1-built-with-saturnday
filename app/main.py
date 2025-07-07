# app/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid
import tempfile
import os

from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.BRepGProp import brepgprop_VolumeProperties
from OCC.Core.GProp import GProp_GProps

from app.factor_mapper import load_densities, load_factors

app = FastAPI(title="LCA-Kernel", version="0.1.0")

# Load densities and emission factors once at startup
densities = load_densities()
factors = load_factors()

class CalculationContext(BaseModel):
    iso_standard: str
    factor_dataset: str
    density_table_version: str
    software_version: str
    timestamp_utc: str

class PartProvenance(BaseModel):
    cad_file: str
    part_id: str
    volume_m3: float
    density_kg_m3: float
    density_source: str
    emission_factor: float
    emission_factor_unit: str
    emission_factor_source: str
    calculation_date: str
    manual_override: Optional[dict]

class PartResult(BaseModel):
    part_number: str
    part_name: Optional[str]
    material: str
    volume_m3: float
    mass_kg: float
    emission_factor: float
    emission_factor_unit: str
    emission_factor_source: str
    total_co2e_kg: float
    circularity_index: Optional[float]
    provenance: PartProvenance

class PCFResponse(BaseModel):
    legal_notice: str
    calculation_context: CalculationContext
    parts: List[PartResult]

@app.post("/pcf", response_model=PCFResponse)
async def compute_pcf(
    file: UploadFile = File(...),
    bom: UploadFile = None
):
    # Save STEP to temporary file
    tmp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4()}.step")
    data = await file.read()
    with open(tmp_path, 'wb') as f:
        f.write(data)

    # Read STEP file
    reader = STEPControl_Reader()
    status = reader.ReadFile(tmp_path)
    if status != IFSelect_RetDone:
        os.remove(tmp_path)
        raise HTTPException(status_code=400, detail="Failed to read STEP file")

    # Transfer shapes
    reader.TransferRoots()
    parts: List[PartResult] = []
    timestamp = datetime.utcnow().isoformat() + "Z"

    for idx in range(1, reader.NbRootsForTransfer() + 1):
        shape = reader.Shape(idx)
        props = GProp_GProps()
        brepgprop_VolumeProperties(shape, props)
        vol = props.Mass()  # volume in m³

        # Stub: determine material (e.g., from BOM or part metadata)
        material = "Steel"

        # Lookup density and compute mass
        rho, rho_src = densities.get(material, (0.0, "unknown"))
        mass = vol * rho

        # Lookup emission factor and compute CO₂e
        info = factors.get(material, {})
        factor = info.get("factor", 0.0)
        unit = info.get("unit", "kgCO2e/kg")
        ds = info.get("dataset", "")
        ver = info.get("version", "")
        src = f"{ds} v{ver}" if ds and ver else ds
        co2e = mass * factor

        # Build calculation context for this run
        context = CalculationContext(
            iso_standard="ISO 14067:2018",
            factor_dataset=src,
            density_table_version="densities.json",
            software_version="LCA-Kernel 0.1.0",
            timestamp_utc=timestamp
        )

        # Build provenance and part result
        prov = PartProvenance(
            cad_file=file.filename,
            part_id=str(idx),
            volume_m3=vol,
            density_kg_m3=rho,
            density_source=rho_src,
            emission_factor=factor,
            emission_factor_unit=unit,
            emission_factor_source=src,
            calculation_date=timestamp,
            manual_override=None
        )
        part = PartResult(
            part_number=str(idx),
            part_name=None,
            material=material,
            volume_m3=vol,
            mass_kg=mass,
            emission_factor=factor,
            emission_factor_unit=unit,
            emission_factor_source=src,
            total_co2e_kg=co2e,
            circularity_index=None,
            provenance=prov
        )
        parts.append(part)

    # Clean up temp file
    os.remove(tmp_path)

    return PCFResponse(
        legal_notice="Indicative only. Audit against ISO 14044/67 required for regulatory filings.",
        calculation_context=context,
        parts=parts
    )
