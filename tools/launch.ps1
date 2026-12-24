# Start the game with a smaller collector headroom (less memory, more frequent cleanups). Only applies when started through this script.
$env:GC_FREE_SPACE_DIVISOR = '6'
$g = 'D:\Games\Esports Manager 2026'
Start-Process "$g\EsportsManager.exe" -WorkingDirectory $g
