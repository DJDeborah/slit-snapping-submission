# One-unit carrier-bending sweep with Abaqus verification

This package identifies the code and working files behind
`one_unit_bending_stiffness_sweep.png`, reruns the inherited Abaqus/Explicit
verification without changing its settings, and rebuilds the plot in the visual
language of `coarse_kink_xy_snap_map_20260717`.

A subsequent geometry audit corrected the initial-configuration drawing and
separated the physical slit length from the legacy fitted effective truss
length. Read `ANALYTICAL_GEOMETRY_AUDIT.md` before using the analytical map in a
manuscript.

## Main outputs

- `figures/01_one_unit_bending_stiffness_sweep_reference_style.png` and `.pdf`:
  geometry-audited four-panel result with the Abaqus rerun.
- `figures/02_bending_angle_notation_one_and_two_slit.png` and `.pdf`:
  actual pretilted one-slit geometry, the paper's vertical-frame reference, and
  undeformed RR/RL cut directions. No slit lip is drawn as a frame segment.
- `ANALYTICAL_GEOMETRY_AUDIT.md`: configuration, coordinate and (l_H) audit,
  including the effect on release thresholds.
- `NATURE_LEVEL_RESULTS.md`: revised English Results text and caption.
- `结果解读_中文.md`: revised Chinese interpretation, scope and conclusions.
- `PROVENANCE_AND_FILE_MAP.md`: exact source chain and audit history.
- `VALIDATION.md`: completion, identity, quasi-static and rendering checks.
- `tables/abaqus_rerun_vs_previous.json`: deterministic Abaqus rerun comparison.
- `tables/one_unit_bending_stiffness_sweep_summary_geometry_audited.csv`:
  recomputed sweep using (l_H^{\rm geom}=S=7.50\) mm.
- `tables/legacy_effective_lH_vs_geometry_audited.csv`: numerical impact of
  replacing the former effective (l_H=9.471\) mm by the specimen length.
- `MANIFEST_SHA256.csv`: hashes and sizes for all non-cache package files.

The supplied legacy figure is retained unchanged as
`figures/00_original_one_unit_bending_stiffness_sweep.png`. The first revised
but geometrically ambiguous schematics are retained only in files containing
`legacy` in their names.

## Exact geometry status

The Abaqus geometry itself is correct. Its physical-view centreline is

```text
(0,-50) -> (-4.37443,5) -> (0,50) mm
```

and its horizontal cut is 7.50 mm long. The shifted kink produces lower and
upper local pretilts of 4.547 degrees and 5.552 degrees, respectively.

The earlier analytical presentation used a calibrated effective
`lH=0.189428`, equal to 9.471 mm after multiplying by the 50-mm reference
length. The geometry-audited map follows the user-requested literal convention
`lH_geom=S=7.50 mm`, or `lH_geom/(L/2)=0.15`. This changes the analytical
release thresholds and therefore requires a new stiffness calibration before
the map can be called a quantitative FE validation.

## Abaqus reproduction

The continuum job uses the copied `.inp` directly; this keeps geometry,
material, mesh, contact, loading and mass scaling identical to the accepted
2026-07-17 run.

```powershell
cd abaqus_verification
abaqus job=SA_asym_pretilt_cw_cyclic_opening_yplus05_verify_20260719 `
  input=SA_asym_pretilt_cw_cyclic_opening_yplus05_verify_20260719.inp `
  cpus=2 interactive
abaqus python extract_asymmetric_one_slit_odb.py `
  SA_asym_pretilt_cw_cyclic_opening_yplus05_verify_20260719.odb `
  SA_asym_pretilt_cw_cyclic_opening_yplus05_verify_20260719_timeseries.csv
```

## Analytical-map reproduction

The five factors can be recomputed in parallel and then assembled:

```powershell
cd ..\source_code
python build_geometry_audited_figure.py --factor 0.25 --n 301
python build_geometry_audited_figure.py --factor 1 --n 301
python build_geometry_audited_figure.py --factor 4 --n 301
python build_geometry_audited_figure.py --factor 16 --n 301
python build_geometry_audited_figure.py --factor 64 --n 301
python build_geometry_audited_figure.py --rigid --n 301
python build_geometry_audited_figure.py --plot
```
