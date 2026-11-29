# Finite element models and solver records

Use ../08_Indexes/FEM_JOB_STATUS.csv for 101 native ODBs, original recorded solver status, frame coverage and output fields. Those status records came from the earlier native ODB inspection; this organization task preserves hashes and does not rerun Abaqus.

Narrow_12s and Narrow_24s are the matched narrow-neck rate controls. Core_controls contains the separate core-clamped rate, damping and mesh controls. Width_runs and Width_registration support Main 3. Registered_archive/Native_ODB keeps the historically registered numerical cohorts. C0_assemblies is a separate comparison collection and is not the Main 6 cohort. Common_plate and Spacing_studies preserve additional numerical controls.

INP/CAE files are model inputs. ODB files are solver outputs. CSV/NPZ/JSON files are extracted or processed results. Aborted, failed and windowed jobs remain identified; file existence does not certify a completed physical result.
