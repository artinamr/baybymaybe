Get-CimInstance Win32_Process -Filter "name='chrome.exe' or name='node.exe' or name='python.exe' or name='blender.exe' or name='ffmpeg.exe'" | ForEach-Object {
  $c = $_.CommandLine; if ($null -eq $c) { $c = '' }
  if ($_.Name -eq 'chrome.exe' -and $c -notmatch 'headless') { return }
  if ($c -match '--type=') { return }
  if ($c.Length -gt 170) { $c = $c.Substring(0,170) }
  '{0} {1} parent {2} {3:HH:mm:ss} {4:N0} MB  {5}' -f $_.ProcessId, $_.Name, $_.ParentProcessId, $_.CreationDate, ($_.WorkingSetSize/1MB), $c
}
