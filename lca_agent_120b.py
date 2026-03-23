"""
lca_agent_120b.py

Natural-language LCA agent using local 120B plus LCA-Kernel's factor tables.

Workflow:
- Send the description to 120B and ask it to extract structured items:
  [{label, material, mass_kg}]
- Use app.factor_mapper.load_factors(region=...) to map material -> emission factor.
- Compute per-item and total CO2e and uncertainty bands, and print a JSON result.

Requires:
- 120B vLLM server running at http://localhost:8000/v1
- Model id: openai/gpt-oss-120b
"""

from __future__ import annotations

import argparse
import json
from typing import Any, Dict, List, Optional

from openai import OpenAI
from app.factor_mapper import load_factors


def call_120b(description: str) -> Dict[str, Any]:
    """
    Call local 120B to turn a description into structured items.

    Expected JSON format:

    {
      "items": [
        {
          "label": "steel bracket",
          "material": "Steel",
          "mass_kg": 10.0
        },
        {
          "label": "aluminium housing",
          "material": "Aluminium",
          "mass_kg": 2.5
        }
      ]
    }
    """
    client = OpenAI(
        base_url="http://localhost:8000/v1",
        api_key="EMPTY",
    )

    system = (
        "You are an assistant that prepares input for a life-cycle assessment engine. "
        "Given a free-text description of a product and its materials, you must "
        "extract a list of items. Each item must have: 'label', 'material', 'mass_kg'. "
        "If mass is missing, make a conservative guess based on the description. "
        "Respond with ONLY a single JSON object of the form:\n"
        "{\"items\": [{\"label\": str, \"material\": str, \"mass_kg\": float}, ...]}"
    )

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": description},
    ]

    resp = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=messages,
        max_tokens=512,
        temperature=0.2,
    )
    text = resp.choices[0].message.content.strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"120B returned non-JSON content. Cannot parse.\nContent was:\n{text}"
        ) from exc

    if "items" not in data or not isinstance(data["items"], list):
        raise RuntimeError(
            f"120B JSON did not contain an 'items' list as expected.\nContent was:\n{text}"
        )

    return data


def _compute_uncertainty(
    mass_kg: float,
    factor: float,
    sigma: Optional[float],
) -> Dict[str, Any]:
    """
    Compute uncertainty bands for a given mass and emission factor.

    If sigma is provided:
        co2e_low  = mass * max(factor - sigma, 0)
        co2e_high = mass * (factor + sigma)
        uncertainty_type = "sigma"
        factor_sigma = sigma

    Else (no sigma in dataset):
        co2e_low  = co2e * 0.85
        co2e_high = co2e * 1.15
        uncertainty_type = "default_15pct"
        factor_sigma = None
    """
    co2e = mass_kg * factor

    if sigma is not None:
        low_factor = max(factor - sigma, 0.0)
        high_factor = factor + sigma
        co2e_low = mass_kg * low_factor
        co2e_high = mass_kg * high_factor
        uncertainty_type = "sigma"
        factor_sigma = sigma
    else:
        co2e_low = co2e * 0.85
        co2e_high = co2e * 1.15
        uncertainty_type = "default_15pct"
        factor_sigma = None

    return {
        "co2e": co2e,
        "co2e_low": co2e_low,
        "co2e_high": co2e_high,
        "uncertainty_type": uncertainty_type,
        "factor_sigma": factor_sigma,
        "factor_age_years": 0,
    }


def compute_impact(
    items: List[Dict[str, Any]],
    region: str | None = None,
) -> Dict[str, Any]:
    """
    Use LCA-Kernel's factor tables to compute CO2e and uncertainty
    for each item and in total.

    region: optional region code, e.g. "US", "UK", "EU".
    """
    factors = load_factors(region=region)
    out_items: List[Dict[str, Any]] = []
    total_co2e = 0.0
    total_co2e_low = 0.0
    total_co2e_high = 0.0

    for item in items:
        label = str(item.get("label", "")).strip()
        material = str(item.get("material", "")).strip()
        mass_kg = item.get("mass_kg", None)

        result_item: Dict[str, Any] = {
            "label": label,
            "material": material,
            "mass_kg": mass_kg,
            "emission_factor": None,
            "emission_factor_unit": None,
            "emission_factor_dataset": None,
            "emission_factor_version": None,
            "emission_factor_region": None,
            "total_co2e_kg": None,
            "co2e_low": None,
            "co2e_high": None,
            "uncertainty_type": None,
            "factor_sigma": None,
            "factor_age_years": None,
            "status": None,
        }

        if not material or mass_kg is None:
            result_item["status"] = "missing_material_or_mass"
            out_items.append(result_item)
            continue

        factor_rec = factors.get(material)
        if factor_rec is None:
            # Try a case-insensitive lookup
            for mname, rec in factors.items():
                if mname.lower() == material.lower():
                    factor_rec = rec
                    material = mname
                    break

        if factor_rec is None:
            result_item["status"] = "no_factor_found"
            out_items.append(result_item)
            continue

        factor_val = factor_rec.get("factor", 0.0)
        unit = factor_rec.get("unit", "kgCO2e/kg")
        dataset = factor_rec.get("dataset", "")
        version = factor_rec.get("version", "")
        factor_region = factor_rec.get("region", "")
        sigma = factor_rec.get("sigma", None)

        if sigma is not None and not isinstance(sigma, (int, float)):
            sigma = None

        u = _compute_uncertainty(float(mass_kg), float(factor_val), sigma)

        total_co2e += u["co2e"]
        total_co2e_low += u["co2e_low"]
        total_co2e_high += u["co2e_high"]

        result_item.update(
            {
                "emission_factor": factor_val,
                "emission_factor_unit": unit,
                "emission_factor_dataset": dataset,
                "emission_factor_version": version,
                "emission_factor_region": factor_region,
                "total_co2e_kg": u["co2e"],
                "co2e_low": u["co2e_low"],
                "co2e_high": u["co2e_high"],
                "uncertainty_type": u["uncertainty_type"],
                "factor_sigma": u["factor_sigma"],
                "factor_age_years": u["factor_age_years"],
                "status": "ok",
            }
        )

        out_items.append(result_item)

    return {
        "items": out_items,
        "total_co2e_kg": total_co2e,
        "total_co2e_low": total_co2e_low,
        "total_co2e_high": total_co2e_high,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Natural-language LCA agent using local 120B and LCA-Kernel factors."
    )
    parser.add_argument(
        "--description",
        required=True,
        help="Free-text description of the product and its supply chain.",
    )
    parser.add_argument(
        "--region",
        dest="region",
        help="Optional region code for factor selection (e.g. 'US', 'UK', 'EU').",
    )
    args = parser.parse_args()

    desc = args.description

    try:
        structured = call_120b(desc)
    except Exception as exc:
        result = {
            "description": desc,
            "error": str(exc),
        }
        print(json.dumps(result, indent=2))
        return

    impact = compute_impact(structured["items"], region=args.region)

    result = {
        "description": desc,
        "structured_items": structured["items"],
        "impact": impact,
        "notes": {
            "iso_standard": "ISO 14067:2018 (partial, embodied material only)",
            "disclaimer": (
                "Draft LCA based on heuristic extraction of materials and masses "
                "and generic emission factors. Results are indicative only and "
                "must be reviewed before any regulatory or contractual use."
            ),
            "region": args.region,
        },
    }

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
