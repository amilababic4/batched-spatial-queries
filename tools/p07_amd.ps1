param([string]$OutputFile = 'build/amd-sessions.csv')
$ErrorActionPreference = 'Stop'
if (Test-Path $OutputFile) { throw "Odaberi novu datoteku za rezultate" }
$cases = foreach ($p in 2,4,8,16) {
    foreach ($mode in 'omp-dynamic','omp-guided') {
        [pscustomobject]@{threads=$p; mode=$mode}
    }
}
Get-Random -SetSeed 42 | Out-Null
foreach ($rep in 0..3) {
    foreach ($case in ($cases | Get-Random -Count 8)) {
        $row = & "$PSScriptRoot/p07_demo.ps1" -Analysis amd -Threads $case.threads -Mode $case.mode
        if ($LASTEXITCODE -or !$row.profile_ms) { throw "AMD uProf nije snimio profil" }
        $row | Select-Object @{Name='rep';Expression={$rep}},* | Export-Csv $OutputFile -Append
    }
}
