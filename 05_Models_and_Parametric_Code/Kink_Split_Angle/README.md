# Independent-angle one-slit position map and objective Abaqus verification

This package is the `theta_1,theta_2` counterpart of the earlier three-variable asymmetric pretilted one-slit map. It preserves the previous `P_i,R_i,S_i`, `X_i,Y_i,r_i,beta_i,a_i`, `U_l,U_alpha,U_theta`, `Theta`, and `c_Theta` notation, and places the existing objective Abaqus paths directly on both bifurcation atlases.

## Start here

- `THETA12_POSITION_MAP_COMPLETE_DERIVATION_中文.tex`: editable XeLaTeX derivation.
- `output/pdf/theta12_position_map_complete_derivation_20260719.pdf`: rendered 12-page review copy.
- `THETA12_POSITION_MAP_COMPLETE_DERIVATION_中文.md`: UTF-8 source for the review PDF.
- `figures/03_collective_split_angle_offcenter_slit_instability.png`: focused manuscript figure combining the geometry schematic and the `y_k=5/10 mm` FE-checked bifurcation paths.
- `FOCUSED_FIGURE_CAPTION_AND_DISCUSSION.md`: manuscript-ready caption, supporting statement, quantitative discussion, and primary references.
- `figures/00_theta12_coarse_kink_xy_map_with_objective_Abaqus.png`: independent-angle coarse position map with six objective FE anchors.
- `figures/01_theta12_vs_theta3_position_map_difference.png`: direct `theta_1,theta_2` versus three-variable comparison.
- `figures/02_yplus05_two_model_bifurcation_with_objective_Abaqus.png` and `figures/02_yplus10_two_model_bifurcation_with_objective_Abaqus.png`: full-root atlases and FE paths for the two upward positions.
- `RESULTS_SUMMARY.md`: concise interpretation.
- `PROVENANCE.md`: evidence scope and raw Abaqus traceability.
- `VALIDATION.md`: numerical, static-source, and visual-QA record.
- `OVERLEAF_COMPILE.md`: exact compile instructions that avoid the earlier Fandol/pdfLaTeX failure.

## Evidence boundary

The colored 90-cell maps and contours are analytical continuation results. Abaqus evidence consists of six explicitly marked anchors F1--F6 and four detailed loading/unloading paths. The package does **not** claim that all 90 cells were simulated in Abaqus. The interval `0.08 < epsilon <= 0.40` is analytical extrapolation only.

## Main result

The independent-angle formulation is numerically identical to the calibrated three-variable energy on the symmetric subspace, but it is not merely a reparameterization in asymmetric geometry. Its hard single-mouth constraint suppresses free vertical redistribution. It classifies all six current FE anchors correctly, while giving worse continuous opening timing and vertical/opening-path agreement at `y_k=5` and `10 mm`. The focused Figure XX therefore supports the collective coordinate `Theta` for the tested off-centre opening paths rather than an additional independent soft rotational-partition mode.
