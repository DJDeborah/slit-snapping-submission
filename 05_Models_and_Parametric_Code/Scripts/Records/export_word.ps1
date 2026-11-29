$ErrorActionPreference='Stop'
$root='F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22'
$names=@('Sequential_Snapping_Main_Figure4_core.docx','Sequential_Snapping_SI_crossrefs_matched.docx','Figures3_4_redrawn_with_captions.docx','Reviewer_response_verified.docx','Figure3_4_reading_guide_ZH.docx')
$progress=Join-Path $root '_tmp\word_export_progress.log'
function Log($s) { Add-Content -LiteralPath $progress -Value ((Get-Date -Format o)+' '+$s) -Encoding UTF8 }
Log 'Connecting to existing Word instance'
$word=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
Log ('Connected; existing documents: '+$word.Documents.Count)
$oldAlerts=$word.DisplayAlerts
$word.DisplayAlerts=0
try {
 foreach($name in $names) {
  Log ('Opening '+$name)
  $doc=$word.Documents.Open((Join-Path $root $name),$false,$true,$false)
  Log ('Exporting '+$name)
  try { $doc.ExportAsFixedFormat((Join-Path $root ('_tmp\'+[IO.Path]::GetFileNameWithoutExtension($name)+'.pdf')),17); Log ('Exported '+$name) }
  finally { $doc.Close(0) }
 }
} finally { $word.DisplayAlerts=$oldAlerts;[Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)|Out-Null }
