#!/usr/bin/env python3
"""
Compute and print the axis-aligned bounding box of a STEP file.

Usage:
  python bbox_step.py <step_file>

Assumes OCC is using mm internally (default).
Prints both mm and metres.
"""

import os
import sys
from typing import Tuple

from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib_Add
from OCC.Core.TopoDS import TopoDS_Shape


def load_shape(step_path: str) -> TopoDS_Shape:
    reader = STEPControl_Reader()
    status = reader.ReadFile(step_path)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP file: {step_path}")
    reader.TransferRoots()
    # For now, just take the first root shape
    shape = reader.Shape(1)
    return shape


def compute_bbox(shape: TopoDS_Shape) -> Tuple[float, float, float, float, float, float]:
    bbox = Bnd_Box()
    # Add shape to bounding box using triangulation
    # brepbndlib_Add(shape, bbox, use_mesh=True)
    brepbndlib_Add(shape, bbox, True)
    xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()
    return xmin, ymin, zmin, xmax, ymax, zmax


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python bbox_step.py <step_file>")
        sys.exit(1)

    step_path = sys.argv[1]
    if not os.path.isfile(step_path):
        print(f"File not found: {step_path}")
        sys.exit(1)

    shape = load_shape(step_path)
    xmin, ymin, zmin, xmax, ymax, zmax = compute_bbox(shape)

    dx = xmax - xmin
    dy = ymax - ymin
    dz = zmax - zmin

    print(f"STEP file: {step_path}")
    print("Bounding box assuming OCC units are millimetres:")
    print(f"  X: {xmin:.3f} .. {xmax:.3f}  (ΔX = {dx:.3f} mm)")
    print(f"  Y: {ymin:.3f} .. {ymax:.3f}  (ΔY = {dy:.3f} mm)")
    print(f"  Z: {zmin:.3f} .. {zmax:.3f}  (ΔZ = {dz:.3f} mm)")

    # Convert mm → metres
    scale = 1.0 / 1000.0
    dx_m = dx * scale
    dy_m = dy * scale
    dz_m = dz * scale

    print("\nBounding box converted to metres (assuming 1 mm = 0.001 m):")
    print(f"  ΔX = {dx_m:.4f} m")
    print(f"  ΔY = {dy_m:.4f} m")
    print(f"  ΔZ = {dz_m:.4f} m")

    # Crude bounding-box volume in m³ (upper bound)
    vol_box_m3 = dx_m * dy_m * dz_m
    print(f"\nAxis-aligned bbox volume (upper bound) ≈ {vol_box_m3:.6f} m³")


if __name__ == "__main__":
    main()
