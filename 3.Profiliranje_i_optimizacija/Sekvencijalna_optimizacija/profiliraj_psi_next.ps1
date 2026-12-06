param(
    [Parameter(Mandatory = $true)][string]$Izlaz,
    [string]$Konfiguracija = 'buffer:default:64:2',
    [ValidateRange(1, 10000)][int]$Ponavljanja = 600
)

# Zaseban profilni build s PDB simbolima i markerima za funkcije.
$ErrorActionPreference = 'Continue'
$r = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$vtune = 'C:\Program Files (x86)\Intel\oneAPI\vtune\2026.7\bin64\vtune.exe'
$clang = 'C:\msys64\ucrt64\bin\clang++.exe'
$env:Path = (Split-Path -Parent $clang) + ';' + $env:Path
$cmd = Join-Path $env:WINDIR 'System32\cmd.exe'

if (!(Test-Path -LiteralPath $vtune -PathType Leaf) -or !(Test-Path -LiteralPath $clang -PathType Leaf)) {
    throw 'Nedostaje Intel VTune ili Clang iz MSYS2 UCRT64.'
}
$konfiguracije = $Konfiguracija.Split(',') | Select-Object -Unique
foreach ($postavke in $konfiguracije) {
    if ($postavke -notmatch '^(baseline|buffer|unroll|avx2|fused):(default|rotate|spatial|leaf16|leaf64):[1-9][0-9]*:(2|1\.5)$') {
        throw "Neispravna konfiguracija: $postavke"
    }
}
if (Test-Path -LiteralPath $Izlaz) { throw "Izlaz već postoji: $Izlaz" }
New-Item -ItemType Directory -Path $Izlaz -ErrorAction Stop | Out-Null
$izlaz = (Resolve-Path -LiteralPath $Izlaz -ErrorAction Stop).Path
$status = Join-Path $izlaz 'status.txt'

$includes = @('src', 'reference\psi\include', 'reference\psi\include\parlaylib\include', 'reference\psi\include\libmorton\include') |
    ForEach-Object { '-I' + (Join-Path $r $_) }
$flags = @('-std=c++20', '-O3', '-DNDEBUG', '-g', '-gcodeview', '-fno-omit-frame-pointer',
    '-DPARLAY_SEQUENTIAL', '-DP07_PROFILE_MARKERS', '-pthread', '-fuse-ld=lld') + $includes

Push-Location $izlaz
try {
    "$(Get-Date -Format o) build start" | Set-Content -LiteralPath $status -Encoding utf8
    & $clang @flags '-Wl,--pdb=psi_seq_next_profile.pdb' (Join-Path $r 'src\psi_seq_next.cpp') -o 'psi_seq_next_profile.exe' *> 'build.log'
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath 'psi_seq_next_profile.pdb')) { throw 'Neuspješan profilni build. Pogledaj build.log.' }
    "$(Get-Date -Format o) build exit=0" | Add-Content -LiteralPath $status -Encoding utf8
    Get-FileHash -Algorithm SHA256 -LiteralPath @('psi_seq_next_profile.exe','psi_seq_next_profile.pdb') |
        Format-List | Out-File -LiteralPath 'hash.txt' -Encoding utf8
    $runner = Join-Path $izlaz 'pokreni_profil.cmd'
    @'
@echo off
"%~dp0psi_seq_next_profile.exe" --variant %1 --tree %2 --capacity %3 --growth %4 --n 200000 --m 2000 --w 0.02 --dist uniform --seed 42 --groups 7 --tree-life reuse --no-check --profile-repeats %5
exit /b %ERRORLEVEL%
'@ | Set-Content -LiteralPath $runner -Encoding ascii

    foreach ($postavke in $konfiguracije) {
        $varijanta, $stablo, $kapacitet, $rast = $postavke.Split(':')
        $oznaka = $postavke.Replace(':', '_')
        $rezultat = Join-Path $izlaz $oznaka
        $log = Join-Path $izlaz "$oznaka.collect.log"
        & $vtune -collect uarch-exploration -follow-child -result-dir $rezultat -- $cmd /d /c $runner $varijanta $stablo $kapacitet $rast $Ponavljanja *> $log
        $rc = $LASTEXITCODE
        "$(Get-Date -Format o) collect $postavke exit=$rc" | Add-Content -LiteralPath $status -Encoding utf8
        if ($rc -ne 0 -or !(Select-String -LiteralPath $log -SimpleMatch 'QPS' -Quiet)) { throw "Profil nije dovršen. Pogledaj $log" }
        foreach ($vrsta in @('summary', 'hotspots')) {
            $report = @('-report', $vrsta, '-r', $rezultat, '-format', 'csv', '-csv-delimiter', 'comma',
                '-report-output', (Join-Path $izlaz "$oznaka.$vrsta.csv"))
            if ($vrsta -eq 'hotspots') { $report += @('-group-by', 'function,source-line') }
            & $vtune @report *> (Join-Path $izlaz "$oznaka.$vrsta.log")
            $rc = $LASTEXITCODE
            "$(Get-Date -Format o) report $postavke $vrsta exit=$rc" | Add-Content -LiteralPath $status -Encoding utf8
            if ($rc -ne 0) { throw "VTune nije mogao izvesti $vrsta za $postavke." }
        }
    }
    "$(Get-Date -Format o) gotovo" | Add-Content -LiteralPath $status -Encoding utf8
} catch {
    "$(Get-Date -Format o) greška: $($_.Exception.Message)" | Add-Content -LiteralPath $status -Encoding utf8
    throw
} finally {
    Pop-Location
}
