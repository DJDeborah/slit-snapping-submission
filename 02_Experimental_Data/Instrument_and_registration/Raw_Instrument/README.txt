RAW INSTRUMENT COVERAGE

N3 and N4: three original MDB databases are included. An independent read of OriginalData reproduced all 17123 rows of the archived export exactly. The case manifest selects 8 N3 and 18 N4 records; the rejected 4slit_15/TestNo1132 is preserved and labelled excluded, while 15-2/1133 is the accepted replacement. Per-case CSVs preserve native numeric values, with no smoothing, zeroing, temporal alignment or unit conversion.

N2: no native machine workbook/database was recovered for the four historical boundary-exchange specimens. Their force provenance explicitly records photographed-screen digitization. The XLSX is a matching/processing workbook, not raw machine acquisition. Raw video and head tracking belong to separate folders. Do not describe the N2 force curves as synchronized native force data. The historical matching_audit.json contains factor 10.1614365; current_corrected_matching_audit.json supersedes it after correction of the RR TrBc clamp, using one common force factor 10.23881975885745 with displacement factor 0.65. Both versions are retained for provenance; no new calibration is performed here.

Database units: PlayTime, LoadValue and PositionValue are native field names. Seconds/newtons/millimeters follow the historical processing convention; the original N3 audit reports empty ReportParam unit records.

The MDB read requires 32-bit Windows PowerShell and Microsoft.Jet.OLEDB.4.0; the portable CSVs avoid that dependency. Source paths, byte counts and SHA-256 values are in Copy_Provenance.json.
