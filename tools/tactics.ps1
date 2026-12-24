# Keep one set of custom strategies/tactics per career. The game shares them across saves, so swap the files while it is closed.
#   tactics.ps1 save ibuypower     - store the current set
#   tactics.ps1 load ibuypower     - put a stored set back (the current one is kept as "_before-load")
#   tactics.ps1 list
#   tactics.ps1 export ibuypower   - zip a set to share it      tactics.ps1 import file.zip name
param([ValidateSet('save','load','list','export','import','selftest')][string]$Action='list', [string]$Name, [string]$As,
      [string]$SaveDir="$env:USERPROFILE\AppData\LocalLow\NeuronaGames\EsportsManager\Save",
      [string]$Store="$env:USERPROFILE\em26-research\tactic-sets")
$ErrorActionPreference='Stop'
$files='StrategiesData_AllStrategies.mpack','TacticsData_AllCustomTactics.mpack','TacticsData_NextCustomNumber.mpack','TacticsData_UsageStats.mpack'
function Test-SetName($n){ if($n -notmatch '^[\w\- ]{1,40}$'){ throw "set name: letters, numbers, spaces, - and _ only" } }
function Copy-Set($from,$to){ New-Item -ItemType Directory -Force $to | Out-Null; foreach($f in $files){ if(Test-Path "$from\$f"){ Copy-Item "$from\$f" "$to\$f" -Force } } }
function Assert-Closed { if((Get-Process EsportsManager -ErrorAction SilentlyContinue) -and $SaveDir -like '*NeuronaGames*'){ throw 'close the game first' } }
switch($Action){
  'list'   { if(Test-Path $Store){ Get-ChildItem $Store -Directory | ForEach-Object { "{0}  ({1:yyyy-MM-dd HH:mm})" -f $_.Name,$_.LastWriteTime } } }
  'save'   { Test-SetName $Name; Assert-Closed; Copy-Set $SaveDir "$Store\$Name"; "saved '$Name'" }
  'load'   { Test-SetName $Name; Assert-Closed; if(-not (Test-Path "$Store\$Name\$($files[0])")){ throw "no set '$Name'" }
             Copy-Set $SaveDir "$Store\_before-load"; Copy-Set "$Store\$Name" $SaveDir; "loaded '$Name'" }
  'export' { Test-SetName $Name; if(-not (Test-Path "$Store\$Name")){ throw "no set '$Name'" }; $z=Join-Path (Get-Location) "$Name.tactics.zip"; Compress-Archive "$Store\$Name\*" $z -Force; "exported $z" }
  'import' { Test-SetName $As; Add-Type -AssemblyName System.IO.Compression.FileSystem
             $zip=[IO.Compression.ZipFile]::OpenRead((Resolve-Path $Name))   # only the four known names are read, so a shared zip cannot write anywhere else
             try { New-Item -ItemType Directory -Force "$Store\$As" | Out-Null
                   foreach($e in $zip.Entries){ if($files -contains $e.FullName -and $e.Length -lt 20MB){ [IO.Compression.ZipFileExtensions]::ExtractToFile($e,"$Store\$As\$($e.FullName)",$true) } } }
             finally { $zip.Dispose() }; "imported '$As'" }
  'selftest' {
    $t=Join-Path $env:TEMP ("tac"+[guid]::NewGuid().ToString('N')); New-Item -ItemType Directory "$t\save" | Out-Null
    $files | ForEach-Object { Set-Content "$t\save\$_" 'A' }
    & $PSCommandPath save one -SaveDir "$t\save" -Store "$t\store" | Out-Null
    $files | ForEach-Object { Set-Content "$t\save\$_" 'B' }
    & $PSCommandPath load one -SaveDir "$t\save" -Store "$t\store" | Out-Null
    $ok = (Get-Content "$t\save\$($files[0])") -eq 'A' -and (Get-Content "$t\store\_before-load\$($files[0])") -eq 'B'
    Push-Location $t; & $PSCommandPath export one -Store "$t\store" | Out-Null; & $PSCommandPath import "$t\one.tactics.zip" -As two -Store "$t\store" | Out-Null; Pop-Location
    $ok = $ok -and (Get-Content "$t\store\two\$($files[1])") -eq 'A'
    Remove-Item $t -Recurse -Force
    if($ok){'selftest ok'}else{throw 'selftest FAILED'} }
}
