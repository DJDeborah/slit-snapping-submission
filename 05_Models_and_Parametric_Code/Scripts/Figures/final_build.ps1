$ErrorActionPreference='Stop'
$revisionScripts='F:\codex-home%\visualizations\2026\11\19\01a1f313-50c3-70c0-b954-848319214090'
$revisionPython='C:\Users\Dell\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $revisionPython -I (Join-Path $revisionScripts 'revise_documents.py')
if($LASTEXITCODE -ne 0){throw 'Document build failed'}
& $revisionPython -I (Join-Path $revisionScripts 'si_readability.py')
if($LASTEXITCODE -ne 0){throw 'SI readability build failed'}
& $revisionPython -I (Join-Path $revisionScripts 'inline_notation.py')
if($LASTEXITCODE -ne 0){throw 'Inline notation formatting failed'}
& $revisionPython -I (Join-Path $revisionScripts 'finish_si_layout.py')
if($LASTEXITCODE -ne 0){throw 'Final SI layout failed'}
& (Join-Path $revisionScripts 'export_revision.ps1')
& $revisionPython -I (Join-Path $revisionScripts 'audit_revision.py')
if($LASTEXITCODE -ne 0){throw 'Rendered audit failed'}
