import os
import tempfile
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .factor_mapper import load_densities, load_factors
from .bom_mapper import load_bom, get_material, get_bom_mass

_security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_security),
) -> str:
    """Validate the Bearer token and return the authenticated subject.

    Replace the body of this function with real token verification
    (e.g. JWT decode, DB lookup) before production use.
    """
    token = credentials.credentials
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token")
    return token  # stub: see docstring above


app = FastAPI(
    title="LCA-Kernel v2 (x86_64)",
    version="0.2.0",
    description=(
        "Geometry-first partial CFP microservice. STEP + density/emission-factor "
        "tables, with optional BOM overlay for materials and QA."
    ),
)


def compute_pcf_from_paths(
    step_path: str,
    bom_path: Optional[str] = None,
    units: str = "mm",
) -> dict:
    """Core PCF computation used by both the API and CLI.

    Geometry is the quantitative backbone: STEP -> volume_m3.
    BOM, if provided, is a semantic and QA overlay (materials, optional masses).
    """
    try:
        from OCC.Core.STEPControl import STEPControl_Reader
        from OCC.Core.IFSelect import IFSelect_RetDone
        from OCC.Core.BRepGProp import brepgprop
        from OCC.Core.GProp import GProp_GProps
    except ImportError as exc:
        raise ImportError(
            "pythonocc-core is required for STEP geometry processing. "
            "Install it with: pip install lca-kernel[cad]"
        ) from exc

    densities = load_densities()
    factors = load_factors()

    bom_used = False
    any_bom_mass = False
    if bom_path:
        load_bom(bom_path)
        bom_used = True

    reader = STEPControl_Reader()
    status = reader.ReadFile(step_path)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP file: {step_path}")

    reader.TransferRoots()
    parts = []
    timestamp = datetime.now(tz=timezone.utc).isoformat() + "Z"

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

    dataset_src = ""
    for idx in range(1, reader.NbRootsForTransfer() + 1):
        part_id = str(idx)
        shape = reader.Shape(idx)
        props = GProp_GProps()
        brepgprop.VolumeProperties(shape, props)

        # Geometry -> volume in m³.
        vol_native = props.Mass()
        volume_m3 = vol_native * (length_scale ** 3)

        # BOM material if present; otherwise default Steel.
        bom_mat = get_material(part_id)
        material = bom_mat if bom_mat else "Steel"

        # Densities and emission factors.
        if material not in densities:
            material = "Steel"
        rho, rho_src = densities.get(material, (0.0, "unknown"))

        info = factors.get(material, {})
        factor = info.get("factor", 0.0)
        unit = info.get("unit", "kgCO2e/kg")
        ds = info.get("dataset", "")
        ver = info.get("version", "")
        src_url = info.get("source_url", "")
        dataset_src = f"{ds} v{ver}" if ds and ver else ds

        # Geometry-derived mass is primary.
        mass_geom = volume_m3 * rho

        # BOM mass (QA only).
        mass_bom = get_bom_mass(part_id)
        mass_rel_diff = None
        if mass_bom is not None:
            any_bom_mass = True
            if mass_bom != 0.0:
                mass_rel_diff = (mass_geom - mass_bom) / mass_bom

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
        "software_version": "LCA-Kernel CLI/API",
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

    return result


@app.post("/pcf")
async def pcf_endpoint(
    step_file: UploadFile = File(...),
    bom_file: Optional[UploadFile] = File(None),
    units: str = Form("mm"),
    _user: str = Depends(get_current_user),
) -> JSONResponse:
    """PCF endpoint.

    Accepts:
    - STEP file (STEP geometry),
    - optional BOM CSV (part_id, material, [mass_kg]),
    - length units (mm/cm/m/inch).
    """
    tmp_dir = tempfile.mkdtemp(prefix="lca-kernel-api-")

    # Save STEP file
    step_path = os.path.join(tmp_dir, step_file.filename or "input.step")
    step_bytes = await step_file.read()
    with open(step_path, "wb") as f:
        f.write(step_bytes)

    bom_path = None
    if bom_file is not None:
        bom_path = os.path.join(tmp_dir, bom_file.filename or "bom.csv")
        bom_bytes = await bom_file.read()
        with open(bom_path, "wb") as f:
            f.write(bom_bytes)

    try:
        result = compute_pcf_from_paths(step_path, bom_path, units)
        return JSONResponse(content=result)
    finally:
        # Best-effort cleanup
        try:
            if os.path.isfile(step_path):
                os.remove(step_path)
            if bom_path and os.path.isfile(bom_path):
                os.remove(bom_path)
            if os.path.isdir(tmp_dir):
                os.rmdir(tmp_dir)
        except Exception:
            # Ignore cleanup errors
            pass
