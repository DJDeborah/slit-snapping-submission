# One-unit carrier-bending sweep with Abaqus verification

This package identifies the code and working files behind
`one_unit_bending_stiffness_sweep.png`, reruns the inherited Abaqus/Explicit
verification without changing its settings, rebuilds the plot in the visual
language of `coarse_kink_xy_snap_map_20260717`, and supplies manuscript-ready
notation, Results text and a caption.

## Main outputs

- `figures/01_one_unit_bending_stiffness_sweep_reference_style.png` and `.pdf`:
  audited four-panel result with the Abaqus rerun.
- `figures/02_bending_angle_notation_one_and_two_slit.png` and `.pdf`:
  one-slit and two-slit angle definitions plus the RR/RL sign crosswalk.
- `NATURE_LEVEL_RESULTS.md`: English manuscript-ready Results text and caption.
- `结果解读_中文.md`: Chinese interpretation, scope and conclusions.
- `PROVENANCE_AND_FILE_MAP.md`: exact source chain and the legacy normalization audit.
- `VALIDATION.md`: completion, identity, quasi-static and rendering checks.
- `tables/abaqus_rerun_vs_previous.json`: deterministic rerun comparison.
- `tables/one_unit_bending_stiffness_sweep_summary_energy_normalized.csv`:
  corrected quantitative sweep.
- `tables/energy_normalization_audit.csv`: legacy-versus-corrected crosswalk.
- `MANIFEST_SHA256.csv`: hashes and sizes for all non-cache package files.

The untouched legacy figure is retained as
`figures/00_original_one_unit_bending_stiffness_sweep.png`.

## Reproduction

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

cd ..\source_code
python build_nature_figure.py
```

The plotting script caches the corrected sweep tables after their first
successful calculation. Delete the two `*_energy_normalized.csv` files if a
fresh analytical recomputation is required.
