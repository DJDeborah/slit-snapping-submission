NATIVE ABAQUS ODB COVERAGE

{
  "registered_unique_ODB_paths": 69,
  "existing": 69,
  "total_existing_GiB": 3.0786896646022797,
  "copied": 69,
  "all_copy_hashes_match": true,
  "cohorts": {
    "N3_Eight_Experimental_Geometries": 8,
    "Five_Slit_Controls": 20,
    "RR_RL_Low_Damping_Contact": 2,
    "C4_Dynamic_Baseline": 1,
    "Complete_Unit_Symmetry_16": 16,
    "N4_Eighteen_Experimental_Geometries": 18,
    "N2_Corrected_Boundary_Force": 4
  },
  "native_companion_files": 276,
  "scope": "Selected registered sources and case cohorts only; not all simulations from all historical projects. Four N2 force-match jobs recovered from H:\\Codex backup of the registered C-drive worktree. Corrected RR TrBc is used; superseded partial-clamp RR TrBc is not substituted.",
  "stationary_continuum_note": "Stationary continuum energy calculations use saved array states and custom solver code; an Abaqus ODB is not their native state container.",
  "hash_note": "Each original ODB and its copied counterpart was read independently and SHA-256 verified.",
  "coverage_note": "All 69 listed native ODBs are included, alongside available exact-job native input and completion files. Copy integrity does not certify convergence or a run as quasi-static."
}

The included ODBs preserve original finite-element calculation states. Use an Abaqus version compatible with the original database. Portable extracted histories/fields are in adjacent submission folders. Run classes, exclusions, mesh/rate limitations and partial histories remain governed by the source audits. In particular C4 is a dynamic baseline; copying it does not establish quasi-static validation. Original files remain at their source paths.
