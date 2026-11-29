# Three-slit initial-gap study

Direct source for final Figure S18 (previously S32). all_gap_solutions.csv contains 41 nominal-step distinct (neck width, gap) pairs and three half-step controls. source_reaction_curves.csv supplies complete paths. run_gap.py and refine_gap.py generate the studies; plot_gap.py and build_si32_si33_1112.py provide source plotting. geometry/ contains four actual input meshes; these are geometry exports, not additional nonlinear FEM solves. Historical absolute dependencies remain in the scripts.
