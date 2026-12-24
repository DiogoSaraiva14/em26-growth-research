# Samples the game's memory and CPU every 30 s until it closes. CoresBusy = CPU seconds used per wall second.
# TopThread = busiest single thread in cores: near 1.0 with CoresBusy near 1 means the game is single-thread bound.
$out = "$PSScriptRoot\resmon.csv"
'time,private_gb,working_gb,threads,cores_busy,top_thread,second_thread,busiest_logical_pct,free_ram_gb' | Set-Content $out -Encoding ascii
function Get-ThreadTimes($p) { $h=@{}; foreach($t in $p.Threads){ try { $h[$t.Id]=$t.TotalProcessorTime.TotalSeconds } catch {} }; $h }
$prev=$null
while($p = Get-Process EsportsManager -ErrorAction SilentlyContinue){
    $now=Get-Date; $cpu=$p.TotalProcessorTime.TotalSeconds; $th=Get-ThreadTimes $p
    if($prev){
        $dt=($now-$prev.at).TotalSeconds
        $d=@($th.Keys | Where-Object { $prev.th.ContainsKey($_) } | ForEach-Object { ($th[$_]-$prev.th[$_])/$dt } | Sort-Object -Descending)
        $core=(Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor | Where-Object Name -ne '_Total' | Measure-Object PercentProcessorTime -Maximum).Maximum
        $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB
        [string]::Format([Globalization.CultureInfo]::InvariantCulture,'{0:HH:mm:ss},{1:n2},{2:n2},{3},{4:n2},{5:n2},{6:n2},{7},{8:n2}', $now,($p.PrivateMemorySize64/1GB),($p.WorkingSet64/1GB),$p.Threads.Count,(($cpu-$prev.cpu)/$dt),$d[0],$d[1],$core,$free) | Add-Content $out
    }
    $prev=@{at=$now;cpu=$cpu;th=$th}
    Start-Sleep 30
}
