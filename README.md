# LCA-Kernel v2 (x86_64)

Geometry-first, stateless service that turns STEP assemblies into partial cradle-to-gate carbon footprints. Volume comes from pythonocc-core, mass from geometry + density tables, and emissions from factor tables; optional BOM overlay can supply materials and QA masses without replacing geometry-derived mass.

## Scope
- Partial cradle-to-gate CFP based on geometry-derived mass and material emission factors only.
- Excludes manufacturing energy, fabrication/assembly steps, logistics/transport, use-phase impacts, and end-of-life treatment.

## Implemented capabilities
- STEP geometry ingestion via `pythonocc-core` to compute per-part volumes.
- Explicit unit scaling (mm, cm, m, inch) to metres before computing volume and mass.
- Geometry-derived mass using density table `data/densities.json`; emission factors from CSV tables in `data/factors/`.
- BOM overlay (`part_id,material,[mass_kg]`) augments geometry: provides materials and optional masses for QA but geometry-derived mass remains authoritative.
- FastAPI `POST /pcf` endpoint in `app/main.py` returning JSON with `calculation_context`, part breakdown, and legal notice.
- CLI `compute_pcf_cli.py` with optional `--bom` and `--units` flags to emit the same JSON structure.
- JSON output always includes `calculation_context` describing dataset, units, boundary, timestamp, and BOM usage.

## Output shape (abridged)
```json
{
  "legal_notice": "...",
  "calculation_context": {
    "iso_standard": "ISO 14067:2018",
    "factor_dataset": "dataset vX.Y",
    "length_unit": "mm",
    "bom_used": true,
    "system_boundary": "cradle-to-gate, embodied material only",
    "scope_description": "Geometry-derived part volumes and masses combined with material emission factors..."
  },
  "parts": [
    {
      "part_number": "1",
      "material": "Steel",
      "volume_m3": 0.001,
      "mass_kg": 7.85,
      "mass_bom_kg": 7.6,
      "mass_relative_difference": 0.0329,
      "emission_factor": 2.1,
      "total_co2e_kg": 16.485
    }
  ]
}
```

## Limitations
- STEP only; no JT, Parasolid, or other CAD kernels.
- No DPP or JSON-LD outputs; current output is plain JSON only.
- x86_64 focus; no ARM build/support.
- Uses stock conda `pythonocc-core`; no OCC8 custom build or GPU acceleration.
- No SBOM generation or CI publishing; BOM support is a manual CSV overlay.
- No dynamic dataset fetching; density and emission-factor tables are static files.
- No manufacturing energy, assembly, transport, use-phase, or end-of-life modeling beyond scope noted above.

## Non-Goals

- Full life-cycle assessment (manufacturing, transport, use-phase, end-of-life).
- DPP, JSON-LD, or ILCD output formats.
- ARM or multi-architecture builds.
- Dynamic emission-factor dataset fetching or auto-updating.
- SBOM generation or CI-based publishing.

## Trade-Offs

- **Static factor tables over live data** — simplifies deployment and reproducibility at the cost of requiring manual table updates.
- **Geometry-derived mass as authoritative** — BOM masses are carried for QA comparison only; avoids conflicting mass sources but means BOM-only workflows are not supported.
- **Stock conda pythonocc-core** — avoids a custom OCC build but limits performance (no GPU tessellation) and locks to x86_64.
- **Partial boundary only** — keeps the calculation tractable and auditable but under-reports total footprint.

## Installation (conda env `lca-v2`)
```bash
conda create -n lca-v2 python=3.11 -c conda-forge pythonocc-core occt
conda activate lca-v2
pip install -r requirements.txt
```

## Running via Docker

Build and run the container:
```bash
docker build -t lca-kernel .
docker run -p 8000:8000 lca-kernel
```

Or use the provided compose file:
```bash
docker compose up
```

## Usage

- Run the FastAPI service with uvicorn:
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port 8000
  # then POST a STEP (and optional BOM) to /pcf:
  # curl -X POST \
  #   -F "step_file=@nasa_rocket.step" \
  #   -F "bom_file=@data/example_bom.csv" \
  #   -F "units=mm" \
  #   http://localhost:8000/pcf
  ```

- Run the CLI without a BOM (geometry-only):
  ```bash
  python compute_pcf_cli.py nasa_rocket.step --units mm
  ```

- Run the CLI with a BOM overlay (materials and QA masses):
  ```bash
  python compute_pcf_cli.py nasa_rocket.step --bom data/example_bom.csv --units inch
  ```

## Contributing

Open an issue or pull request on this repository. All contributions must pass governance checks (`saturnday governance --repo . --staged`) before merge.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
