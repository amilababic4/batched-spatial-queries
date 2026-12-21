param(
    [ValidateSet('check','hotspots','threading','uarch-exploration','memory-access','saved')]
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
if ($Analysis -eq 'saved') {
    Start-Process 'docs/odbrana/P07-zavrsni-izvjestaj.pdf'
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
