# Stops my own encoder (encode.py started from here with --work in story-film\player) and the ffmpegs it started. Nothing else.
$mine = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -match 'tools/film/encode\.py' -and $_.CommandLine -match 'story-film/player' }
foreach ($p in $mine) {
  $kids = Get-CimInstance Win32_Process | Where-Object { $_.ParentProcessId -eq $p.ProcessId -and $_.Name -eq 'ffmpeg.exe' }
  Stop-Process -Id $p.ProcessId -Force
  foreach ($k in $kids) { Stop-Process -Id $k.ProcessId -Force -ErrorAction SilentlyContinue }
  Write-Output "stopped $($p.ProcessId) and $(@($kids).Count) ffmpeg"
}
