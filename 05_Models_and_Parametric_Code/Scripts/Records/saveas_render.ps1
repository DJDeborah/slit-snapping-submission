$ErrorActionPreference='Stop'
$root='F:\CodexOutputs\Sequential_Snapping_full_revision_2026-11-19\Revision_2026-11-22'
$word=[Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application')
$progress=Join-Path $root '_tmp\saveas_progress.log'
function Log($s) { Add-Content -LiteralPath $progress -Value ((Get-Date -Format o)+' '+$s) -Encoding UTF8 }
Log 'Connected existing Word'
$names=@('Figure3_4_reading_guide_ZH.docx','Reviewer_response_verified.docx','Figures3_4_redrawn_with_captions.docx','Sequential_Snapping_SI_crossrefs_matched.docx','Sequential_Snapping_Main_Figure4_core.docx')
foreach($name in $names) {
 $path=Join-Path $root $name
 $doc=$null
 foreach($d in $word.Documents) {if($d.FullName -eq $path){$doc=$d;break}}
 if($null -eq $doc) {Log ('Opening '+$name);$doc=$word.Documents.Open($path,$false,$true,$false)}
 try {
  Log ('SaveAs2 '+$name)
  $doc.SaveAs2((Join-Path $root ('_tmp\'+[IO.Path]::GetFileNameWithoutExtension($name)+'.pdf')),17)
  Log ('Exported '+$name)
 } finally {$doc.Close(0)}
}
[Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)|Out-Null
