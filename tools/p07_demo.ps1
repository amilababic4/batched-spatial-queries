param(
    [ValidateSet('check','hotspots','threading','uarch-exploration','memory-access','amd','cpi','assess','status','saved')]
    [string]$Analysis = 'check',
    [ValidateSet(2,4,8,16)][int]$Threads = 4,
    [ValidateSet('omp-dynamic','omp-guided')][string]$Mode = 'omp-dynamic',
    [string]$Exe = 'build/psi_parallel.exe'
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$bin = Get-Item 'build/llvm-mingw-*/bin' -ErrorAction SilentlyContinue | Select-Object -First 1
if ($bin) { $env:Path = "$($bin.FullName);$env:Path" }
$env:OMP_DYNAMIC='FALSE'
$env:OMP_MAX_ACTIVE_LEVELS='1'
$env:OMP_NUM_THREADS="$Threads"
$env:PARLAY_NUM_THREADS='1'
$block = if ($Mode -eq 'omp-guided') { 1 } else { 16 }
$app = @('--variant','bulk-local','--mode',$Mode,'--threads',$Threads,'--chunk',$block,
         '--n',200000,'--m',2000,'--groups',7,'--w','0.1','--seed',42,'--dist','clustered','--tree-life','reuse')
if ($Analysis -eq 'check') {
    & $Exe @app
    exit $LASTEXITCODE
}
$app += @('--no-check','--profile-repeats',30)
$path = "build/demo/$Analysis-$Mode-$Threads-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
New-Item -ItemType Directory -Force build/demo | Out-Null
$amd = "$env:ProgramFiles\AMD\AMDuProf\bin\AMDuProfCLI.exe"
if ($Analysis -eq 'saved') {
    Import-Csv docs/scaling-2026-12-13-windows/amd.csv | Format-Table
    Import-Csv docs/scaling-2026-12-13-windows/vtune.csv | Where-Object profile -like 'threading-*' |
        Format-Table profile,util_pct,barrier_s,parallel_s
    exit 0
}
if ($Analysis -in 'status','amd','cpi','assess') {
    $dest = Join-Path $PWD $path
    $config = if ($Analysis -eq 'amd') { 'tbp' } else { $Analysis }
    $arguments = if ($Analysis -eq 'status') { 'info --system' } else {
        'collect --config {0} -o "{1}" "{2}" {3}' -f $config,$dest,(Resolve-Path $Exe).Path,($app -join ' ')
    }
    $proc = Start-Process -FilePath $amd -ArgumentList $arguments -PassThru -WindowStyle Hidden -RedirectStandardOutput "$dest.log" -RedirectStandardError "$dest.err"
    if (!$proc.WaitForExit(30000)) {
        $proc.Kill()
        Write-Warning 'AMD CLI nije odgovorio za 30 s. Prikazujem ranije snimljene rezultate.'
        & "$PSScriptRoot/p07_demo.ps1" -Analysis saved
        exit 124
    }
    $proc.WaitForExit()
    if ($proc.ExitCode) {
        Get-Content "$dest.log","$dest.err" -Tail 5
        exit $proc.ExitCode
    }
    if ($Analysis -eq 'status') {
        Get-Content "$dest.log" | Select-String 'Core PMC|L3 PMC|DF PMC|UMC PMC|IBS +:|Hypervisor Enabled|Hypervisor Vendor'
        exit 0
    }
    $ms = (Get-Content "$dest/session.uprof" -Raw | ConvertFrom-Json).collection.schedule.elapsed
    $log = Get-Content "$dest.log" -Raw
    if (!$ms -or $log -notmatch "omp-.+ / $Threads\b" -or $log -notmatch '18989020732333480' -or $log -notmatch '27367400') {
        throw "Provjeri izlaz $dest.log"
    }
    [pscustomobject]@{mode=$Mode; threads=$Threads; chunk=$block; passes=30; profile_ms=$ms; session=$path}
    exit 0
}
$vtune = "${env:ProgramFiles(x86)}\Intel\oneAPI\vtune\latest\bin64\vtune.exe"
$options = @()
if ($Analysis -eq 'hotspots') { $options = @('-knob','sampling-mode=sw') }
& $vtune -collect $Analysis @options -result-dir $path -- $Exe @app *> "$path.log"
$status = $LASTEXITCODE
Get-Content "$path.log" | Select-String 'Error:|Elapsed Time:|Effective CPU Utilization:|Spin Time:|p07_obidji|_kmpc_barrier|Spin and Overhead Time:'
Write-Host "Log: $path.log"
if (!$status) { Write-Host "VTune: $path" }
exit $status
