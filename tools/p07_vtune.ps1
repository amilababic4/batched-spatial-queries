param(
    [Parameter(Mandatory)] [string]$Results,
    [string]$Exe = 'build/psi_parallel.exe',
    [string]$VTune = "${env:ProgramFiles(x86)}\Intel\oneAPI\vtune\latest\bin64\vtune.exe",
    [int]$Repeats = 30
)
$ErrorActionPreference = 'Stop'
$config = Get-Content "$Results/config.json" -Raw | ConvertFrom-Json
$choice = Get-Content "$Results/choice.json" -Raw | ConvertFrom-Json
if ((Get-FileHash $Exe).Hash -ne $config.exe_sha256) { throw "Druga izvrsna datoteka" }
$env:OMP_DYNAMIC='FALSE'
$env:OMP_MAX_ACTIVE_LEVELS='1'
$env:PARLAY_NUM_THREADS='1'
$folder = "build/vtune-$(Split-Path $Results -Leaf)"
New-Item -ItemType Directory -Force $folder | Out-Null
foreach ($analysis in 'hotspots','threading','uarch-exploration','memory-access') {
    $options = @()
    if ($analysis -eq 'hotspots') { $options = @('-knob','sampling-mode=sw') }
    foreach ($p in (@(4,8,2,$config.L,(2*$config.L)) | Select-Object -Unique)) {
        $env:OMP_NUM_THREADS = "$p"
        foreach ($mode in 'omp-dynamic','omp-guided') {
            $block = if ($mode -eq 'omp-guided') { $choice.fixed } else { 16 }
            $base = "$folder/$analysis-$mode-$p"
            if (Test-Path "$base.done") { continue }
            if (Test-Path $base) { throw "Provjeri nepotpuni profil $base prije nastavka" }
            Write-Output "$analysis $mode $p"
            & $VTune -collect $analysis @options -result-dir $base -- $Exe --variant bulk-local --mode $mode --threads $p --chunk $block --n 200000 --m $config.m --groups 7 --w 0.1 --dist clustered --seed 42 --tree-life reuse --no-check --profile-repeats $Repeats *> "$base.log"
            if ($LASTEXITCODE) {
                Get-Content "$base.log" -Tail 5
                if ($analysis -in 'uarch-exploration','memory-access') { break }
                throw "Neuspjelo profiliranje $base"
            }
            if ($analysis -eq 'hotspots') {
                & $VTune -report hotspots -r $base -format csv -csv-delimiter comma -limit 15 -report-output "$base.csv" 2> "$base.report.log"
                if ($LASTEXITCODE) { throw "Neuspjelo citanje profila $base" }
            }
            Set-Content "$base.done" $Repeats
        }
        if ($LASTEXITCODE) { break }
    }
}
