$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
Add-Type -AssemblyName System.Drawing
$times=Import-Csv times.csv
$workers=Import-Csv workers.csv
$side=[int](Get-Content side.txt)
$profile=Import-Csv tree_profile.csv
if ($profile.Count -ne 44) {throw "Profil nije potpun"}
$tree=@(foreach($i in 0..3){
    $records=@($profile | Where-Object thread -eq $i)
    [pscustomobject]@{thread=$i;tree_work=($records|Measure-Object tree_work -Average).Average;tree_wait=($records|Measure-Object tree_wait -Average).Average}
})
if ($times.Count -ne 3 -or $workers.Count -ne 9) {throw 'Mjerenje nije gotovo'}
$culture=[Globalization.CultureInfo]::GetCultureInfo('bs-Latn-BA')
function fmt([double]$v,[int]$n=2) { $v.ToString("N$n",$culture) }
$ink='#142D40'
$muted='#4B6476'
$teal='#06776D'
$orange='#F39B38'
function box($xx,$yy,$ww,$hh,$color){
    $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
    $g.FillRectangle($brush,[single]$xx,[single]$yy,[single]$ww,[single]$hh)
    $brush.Dispose()
}
function label($str,$xx,$yy,$size,$color=$ink,$bold=$false){
    $style=if($bold){[Drawing.FontStyle]::Bold}else{[Drawing.FontStyle]::Regular}
    $font=[Drawing.Font]::new('Segoe UI',$size,$style,[Drawing.GraphicsUnit]::Pixel)
    $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($color))
    $g.DrawString([string]$str,$font,$brush,[single]$xx,[single]$yy)
    $font.Dispose()
    $brush.Dispose()
}
function canvas($height){
    $script:bmp=[Drawing.Bitmap]::new(1600,$height)
    $script:g=[Drawing.Graphics]::FromImage($bmp)
    $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([Drawing.Color]::White)
}
function exportPlot($file){
    $bmp.Save((Join-Path $PSScriptRoot $file),[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
}
function legend {
    box 1050 54 29 29 $teal
    label 'Rad' 1090 48 26
    box 1220 54 29 29 $orange
    label $script:waitLabel 1260 48 26
}
function drawRows($rows,$top,$work,$wait,$scale,$unit){
    label 'Nit' 60 $top 22 $muted $true
    label 'Udio vremena svake niti' 175 $top 22 $muted $true
    label "Rad ($unit)" 930 $top 22 $muted $true
    label "Čekanje ($unit)" 1100 $top 22 $muted $true
    label 'Ukupno' 1290 $top 22 $muted $true
    label 'Rad (%)' 1440 $top 22 $muted $true
    foreach($r in $rows){
        $y=$top+53+68*[int]$r.thread
        $w=[double]$r.$work*$scale
        $v=[double]$r.$wait*$scale
        $p=$w/($w+$v)
        label ("Nit "+$r.thread) 60 $y 26 $ink $true
        box 175 $y (710*$p) 36 $teal
        box (175+710*$p) $y (710*(1-$p)) 36 $orange
        label (fmt $w) 930 $y 26 $ink $true
        label (fmt $v) 1100 $y 26
        label (fmt ($w+$v)) 1290 $y 26
        label (fmt (100*$p) 1) 1440 $y 26 $teal $true
    }
}
$d=@($workers | Where-Object mode -eq direct)
$b=@($workers | Where-Object mode -eq buckets)
$script:waitLabel='Čekanje na barijeri'
canvas 1110
label 'Rad i čekanje tokom obrade upita' 56 34 46 $ink $true
legend
label ("4 niti   /   "+(fmt $d[0].queries 0)+" upita po niti   /   svaka traka predstavlja 100% vremena niti") 58 107 26 $muted
label 'Bez bucketa' 56 183 34 $ink $true
drawRows $d 249 work wait 1 s
box 60 578 1470 2 '#D5E1E5'
label "S bucketima $side × $side" 56 610 34 $ink $true
drawRows $b 672 work wait 1 s
label 'Rad je proteklo vrijeme petlje. Čekanje je vrijeme od dolaska na završnu barijeru do izlaska iz nje.' 56 1018 24 $muted
label 'Izgradnja stabla i priprema bucketa mjere se odvojeno. Ukupno je zbir rada i čekanja po niti, u sekundama.' 56 1054 24 $muted
exportPlot 'niti.png'
$script:waitLabel='Bez zadatka'
canvas 690
label 'Izgradnja PSI KD-stabla' 56 34 46 $ink $true
legend
label 'Parlay   /   524.288 tačaka   /   prosjek 11 izgradnji u milisekundama' 56 108 26 $muted
drawRows $tree 200 tree_work tree_wait 1000 ms
label 'Rad uključuje i zadatke preuzete od drugih niti. Narandžasti dio uključuje traženje posla i čekanje.' 56 548 25 $muted
label 'Mjerenje obuhvata poziv PSI build nakon pokretanja tima. Četiri trake prikazuju istu vremensku dionicu.' 56 590 25 $muted
exportPlot 'stablo.png'
$seq=[double]$times[0].total_s
$plain=[double]$times[1].total_s
$bat=[double]$times[2].total_s
$prep=[double]$times[2].prep_s
$saving=$plain-$bat
canvas 810
label 'PSI KD-stablo i grupisanje upita' 56 34 46 $ink $true
label 'Vrijeme od izgradnje indeksa do završetka svih grupa, u sekundama' 56 106 27 $muted
$names=@('Serijski','4 niti bez bucketa','4 niti s bucketima')
$max=[Math]::Max($seq,[Math]::Max($plain,$bat))
for($i=0;$i -lt 3;$i++){
    $y=207+115*$i
    $time=[double]$times[$i].total_s
    label $names[$i] 56 $y 28 $ink $true
    box 390 $y (890*$time/$max) 48 $teal
    label ((fmt $time)+' s') (406+890*$time/$max) $y 28 $ink $true
}
box 60 553 1470 2 '#D5E1E5'
label ('Priprema bucketa trajala je '+(fmt $prep 3)+' s i uključena je u posljednju traku.') 56 595 27 $muted
$effect=if($saving -gt 0){'kraća'}else{'duža'}
label ('Obrada s bucketima bila je '+$effect+' za '+(fmt ([Math]::Abs($saving)))+' s ('+(fmt ([Math]::Abs(100*$saving/$plain)))+'%) u odnosu na četiri niti bez bucketa.') 56 659 28 $ink $true
label 'Ulazni podaci i provjera tačnosti izvan su mjerenja. Svaka konfiguracija jednom gradi stablo.' 56 732 23 $muted
exportPlot 'poredjenje.png'

$tune=Import-Csv tune.csv
$medians=@(foreach($k in @(0,16,32,64,128,256)){
    $vals=@($tune | Where-Object side -eq $k | ForEach-Object {1000*([double]$_.prep_s+[double]$_.query_s)} | Sort-Object)
    if($vals.Count -ne 7){throw "Nedostaju mjerenja"}
    $vals[3]
})
canvas 796
label 'Izbor veličine mreže' 56 34 46 $ink $true
label 'Medijan 7 mjerenja po mreži, uključujući pripremu   /   32.768 upita   /   4 niti' 56 108 26 $muted
$max=($medians | Measure-Object -Maximum).Maximum
$k=0
foreach($n in @(0,16,32,64,128,256)){
    $y=199+$k*82
    $name=if($n -eq 0){'Bez bucketa'}else{"$n × $n"}
    $color=if($n -eq $side){$teal}else{'#93AABB'}
    label $name 56 $y 27 $ink $true
    $w=970*$medians[$k]/$max
    box 315 $y $w 38 $color
    label ((fmt $medians[$k])+' ms') (335+$w) $y 26 $ink $true
    $k++
}
label "Mreža $side × $side imala je najkraći medijan među mrežama. Konačno poređenje koristi zasebne grupe upita." 56 711 23 $muted
exportPlot 'mreze.png'
$ctrl=Import-Csv paired.csv
canvas 760
label 'Utjecaj broja niti na vrijeme upita' 56 34 46 $ink $true
label 'Medijan 15 grupa po 32.768 upita na izgrađenom indeksu, u milisekundama' 56 106 26 $muted
$line=0
foreach ($threads in @(1,2,4,8)){
    $yy=202+$line*123
    $name=if ($threads -eq 1) {'1 nit'}else{"$threads niti"}
    label $name 55 ($yy+14) 27 $ink $true
    foreach ($k in @(0,$side)){
        $vals=@($ctrl | Where-Object { $_.variant -eq 'psi-fast' -and [int]$_.threads -eq $threads -and [int]$_.side -eq $k } | ForEach-Object {1000*[double]$_.total_s} | Sort-Object)
        if($vals.Count -ne 15){throw "Nema 15 kontrolnih mjerenja"}
        $v=$vals[7]
        if($line -eq 0 -and $k -eq 0){$limit=$v}
        $color=if($k -eq 0){'#526F88'}else{$teal}
        $caption=if($k -eq 0){'Bez bucketa'}else{'S bucketima'}
        label $caption 200 $yy 23 $color $true
        $width=945*$v/$limit
        box 402 $yy $width 32 $color
        label ((fmt $v)+' ms') (418+$width) ($yy-3) 25 $ink $true
        $yy+=42
    }
    $line++
}
label 'U vrijeme s bucketima ulazi i grupisanje. Poređenje iste boje pokazuje učinak promjene broja niti.' 56 700 24 $muted
exportPlot 'skaliranje.png'
