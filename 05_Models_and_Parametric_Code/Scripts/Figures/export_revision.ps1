param([string[]]$Stems=@('Main_revised','Main_figures_and_captions','SI_revised'))
$ErrorActionPreference='Stop'
$revisionRoot='F:\CodexOutputs\Main_Figures_Ju_Revision_20261128'
$wordRevision=$null
$ownedRevision=$null
try {
 $wordRevision=New-Object -ComObject Word.Application
 $wordRevision.Visible=$false
 $wordRevision.DisplayAlerts=0
 $wordRevision.AutomationSecurity=3
 foreach ($stem in $Stems) {
  $ownedRevision=$wordRevision.Documents.Open((Join-Path $revisionRoot ($stem+'.docx')),$false,$true,$false)
  $ownedRevision.PrintRevisions=$false
  $ownedRevision.Repaginate()
  $ownedRevision.ExportAsFixedFormat((Join-Path $revisionRoot ('_tmp\'+$stem+'.pdf')),17)
  Write-Output ($stem+' pages: '+$ownedRevision.ComputeStatistics(2))
  $ownedRevision.Close(0)
  [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($ownedRevision)
  $ownedRevision=$null
 }
} finally {
 if($null -ne $ownedRevision){$ownedRevision.Close(0);[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($ownedRevision)}
 if($null -ne $wordRevision){if($wordRevision.Documents.Count -eq 0){$wordRevision.Quit()};[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordRevision)}
}
