$ErrorActionPreference='Stop'
[Console]::InputEncoding=[Text.UTF8Encoding]::new()
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$payload=[Console]::In.ReadToEnd() | ConvertFrom-Json
$shell=New-Object -ComObject WScript.Shell
$rootPrefix=[IO.Path]::GetFullPath([string]$payload.appRoot).TrimEnd('\')+'\'
$menu=Join-Path ([string]$payload.programs) 'Foul Imp'
[IO.Directory]::CreateDirectory($menu) | Out-Null
$created=@()
foreach ($folder in @([string]$payload.desktop,$menu)) {
  [IO.Directory]::CreateDirectory($folder) | Out-Null
  $chosen=$null
  foreach ($name in @('Foul Imp.lnk','Foul Imp Pet.lnk','Foul Imp App.lnk')) {
    $candidate=Join-Path $folder $name
    if (-not [IO.File]::Exists($candidate)) {$chosen=$candidate;break}
    $old=$shell.CreateShortcut($candidate)
    try {$oldTarget=[IO.Path]::GetFullPath([string]$old.TargetPath)} catch {continue}
    if ($oldTarget.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase) -or $oldTarget.Equals([string]$payload.source,[StringComparison]::OrdinalIgnoreCase)) {$chosen=$candidate;break}
  }
  if (-not $chosen) {throw 'Existing shortcut names belong to other targets; none were overwritten.'}
  $link=$shell.CreateShortcut($chosen)
  $link.TargetPath=[string]$payload.target
  $link.Arguments=''
  $link.WorkingDirectory=Split-Path -Parent ([string]$payload.target)
  $link.IconLocation=([string]$payload.target)+',0'
  $link.WindowStyle=1
  $link.Description='Foul Imp desktop pet and ASCII arcade'
  $link.Save()
  $check=$shell.CreateShortcut($chosen)
  if (-not [IO.File]::Exists($chosen) -or $check.TargetPath -ne [string]$payload.target -or $check.Arguments -ne '') {throw 'Shortcut verification failed.'}
  $created+=$chosen
}
function Add-CompanionShortcut([string]$name, [string]$arguments, [string]$description) {
  $path=Join-Path $menu $name
  if ([IO.File]::Exists($path)) {
    $old=$shell.CreateShortcut($path)
    if (-not $old.TargetPath.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase) -or $old.Arguments -ne $arguments) {return}
  }
  $link=$shell.CreateShortcut($path)
  $link.TargetPath=[string]$payload.target
  $link.Arguments=$arguments
  $link.WorkingDirectory=Split-Path -Parent ([string]$payload.target)
  $link.IconLocation=([string]$payload.target)+',0'
  $link.Description=$description
  $link.Save()
  $check=$shell.CreateShortcut($path)
  if ($check.TargetPath -ne [string]$payload.target -or $check.Arguments -ne $arguments) {throw 'Companion shortcut verification failed.'}
  return $path
}
$uninstall=Add-CompanionShortcut 'Uninstall Foul Imp.lnk' '--uninstall' 'Remove the installed copy of Foul Imp'
$calendar=Add-CompanionShortcut 'Imp Calendar.lnk' '--calendar' 'Open the Imp Calendar companion'
@{shortcuts=$created; uninstallShortcut=$uninstall; calendarShortcut=$calendar} | ConvertTo-Json -Compress
