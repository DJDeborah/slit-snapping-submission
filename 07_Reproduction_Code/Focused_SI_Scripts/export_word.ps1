$taskOut='F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129'
$word=$null
$doc=$null
try {
 $word=New-Object -ComObject Word.Application
 $word.Visible=$false
 $word.DisplayAlerts=0
 $word.ScreenUpdating=$false
 $word.AutomationSecurity=3
 $word.Options.UpdateLinksAtOpen=$false
 foreach($name in @('01_SI_Focused_with_Derivation','02_SI_Figures_and_Captions','03_Full_Derivation')) {
  $doc=$word.Documents.Open((Join-Path $taskOut ($name+'.docx')),$false,$true,$false)
  $doc.Repaginate()
  $doc.ExportAsFixedFormat((Join-Path $taskOut ('_tmp\'+$name+'.pdf')),17)
  Write-Output ($name+': '+$doc.ComputeStatistics(2)+' pages')
  $doc.Close(0)
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)
  $doc=$null
 }
} finally {
 if($null -ne $doc){$doc.Close(0);[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)}
 if($null -ne $word){$word.Quit();[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)}
}
