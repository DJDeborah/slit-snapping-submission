param(
    [Parameter(Mandatory = $true)]
    [string]$MdbDirectory,
    [Parameter(Mandatory = $true)]
    [string]$OutputCsv
)

$ErrorActionPreference = 'Stop'
$rows = New-Object System.Collections.Generic.List[object]
$files = Get-ChildItem -LiteralPath $MdbDirectory -Filter '*.mdb' | Sort-Object Name
foreach ($file in $files) {
    $connection = New-Object System.Data.OleDb.OleDbConnection(
        "Provider=Microsoft.Jet.OLEDB.4.0;Data Source=$($file.FullName);Persist Security Info=False;"
    )
    try {
        $connection.Open()
        $query = @'
SELECT ID, TestNo, PlayTime, LoadValue, PositionValue, DeformValue,
       ExtDevValue, PercentWatch, YBValue, YLValue, CtrlStep
FROM OriginalData
ORDER BY TestNo, ID
'@
        $adapter = New-Object System.Data.OleDb.OleDbDataAdapter($query, $connection)
        $table = New-Object System.Data.DataTable
        [void]$adapter.Fill($table)
        foreach ($row in $table.Rows) {
            $rows.Add([pscustomobject]@{
                SourceMdb = $file.Name
                ID = $row.ID
                TestNo = $row.TestNo
                PlayTime = $row.PlayTime
                LoadValue = $row.LoadValue
                PositionValue = $row.PositionValue
                DeformValue = $row.DeformValue
                ExtDevValue = $row.ExtDevValue
                PercentWatch = $row.PercentWatch
                YBValue = $row.YBValue
                YLValue = $row.YLValue
                CtrlStep = $row.CtrlStep
            })
        }
    }
    finally {
        $connection.Close()
    }
}

$parent = Split-Path -Parent $OutputCsv
if ($parent) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
}
$rows | Export-Csv -LiteralPath $OutputCsv -NoTypeInformation -Encoding UTF8
Write-Output "Exported $($rows.Count) rows to $OutputCsv"
