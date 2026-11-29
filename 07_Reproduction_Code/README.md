# Reproduction entry points

Run from any directory with Python 3, NumPy and openpyxl:

    python reproduce_key_results.py
    python postprocess_five_specimens.py

The first verifies archived force means, event calculations, width-map coverage, parameter-study counts and C0 transformations. C0 checks concern a separate archived cohort. The second re-exports the five machine tests to ../_tmp/reproduced_five_specimens and compares every row with the plotted records. Neither runs a new experiment or FEM simulation.

Final_Figure_Scripts, Previous_Composition, Focused_SI_Scripts and Video_Registration_and_Overlay preserve figure/registration code. Figure_Composition_Inputs contains saved SI artists. These legacy composition scripts retain external file dependencies and are not claimed to rerun portably from this package alone. See the per-figure guides and original source paths in the manifest.
