$names = @{}
Get-Process | ForEach-Object { $names[[string]$_.Id] = $_.ProcessName }
1..3 | ForEach-Object {
  $c = (Get-Counter '\GPU Engine(*)\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples | Where-Object { $_.CookedValue -gt 0.8 }
  $rows = $c | ForEach-Object {
    if ($_.InstanceName -match 'pid_(\d+)_.*engtype_(.*)$') { [pscustomobject]@{ p = $names[$Matches[1]] + ' ' + $Matches[1]; e = $Matches[2]; v = $_.CookedValue } }
  }
  ($rows | Group-Object p, e | ForEach-Object { $_.Name + ' ' + [math]::Round(($_.Group | Measure-Object v -Sum).Sum) }) -join ' | '
  Start-Sleep -Milliseconds 700
}
$cpu = (Get-Counter '\Processor Information(_Total)\% Processor Utility','\Processor Information(_Total)\% Processor Performance').CounterSamples | ForEach-Object { [math]::Round($_.CookedValue) }
"cpu use and clock: $($cpu -join ', ') %"
Get-Process blender,ffmpeg,python -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,@{n='MB';e={[math]::Round($_.WorkingSet64/1MB)}},@{n='cpuS';e={[math]::Round($_.CPU)}} | Format-Table -AutoSize | Out-String
"free MB: " + [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)
