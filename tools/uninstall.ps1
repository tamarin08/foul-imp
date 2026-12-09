$ErrorActionPreference='Stop'
[Console]::InputEncoding=[Text.UTF8Encoding]::new()
$payload=[Console]::In.ReadToEnd() | ConvertFrom-Json

function Test-OrdinaryPath([string]$path) {
  if (-not (Test-Path -LiteralPath $path)) {return $false}
  return -not ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)
}

function Remove-EmptyFolder([string]$path) {
  if ((Test-OrdinaryPath $path) -and [IO.Directory]::Exists($path) -and
      -not (Get-ChildItem -LiteralPath $path -Force | Select-Object -First 1)) {
    [IO.Directory]::Delete($path)
  }
}

function Test-AppTarget([string]$target, [string]$root) {
  if (-not $target) {return $false}
  $parent=Split-Path -Parent $target
  if (-not $parent) {return $false}
  return (Split-Path -Parent $parent) -eq $root -and
    (Split-Path -Leaf $parent) -match '^\d+\.\d+\.\d+-[a-f0-9]{8}$' -and
    (Split-Path -Leaf $target) -eq 'Foul Imp.exe'
}

try {
  if ($payload.launcher) {
    $process=Get-Process -Id $payload.launcher -ErrorAction SilentlyContinue
    if ($process -and -not $process.WaitForExit(30000)) {throw 'Foul Imp is still running. Quit it from the tray and try again.'}
  }
  $root=[IO.Path]::GetFullPath([string]$payload.appRoot)
  $marker=Join-Path $root 'foul-imp-install.json'
  if (-not (Test-OrdinaryPath $root) -or -not (Test-OrdinaryPath $marker)) {throw 'The verified installation was not found.'}
  $shell=New-Object -ComObject WScript.Shell
  $menu=Join-Path ([string]$payload.programs) 'Foul Imp'
  $targets=@($payload.targets | Where-Object {$_})
  foreach ($target in $targets) {
    $folder=Split-Path -Parent $target
    if (-not (Test-AppTarget $target $root)) {throw 'An install path did not pass verification.'}
    if (-not (Test-OrdinaryPath $folder) -or -not (Test-OrdinaryPath $target)) {throw 'An install path changed during removal.'}
  }
  $current=(Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json).executable
  $targets=@($targets | Sort-Object { [int]($_ -eq $current) })
  foreach ($target in $targets) {
    for ($attempt=0; $attempt -lt 30; $attempt++) {
      try {Remove-Item -LiteralPath $target; break}
      catch {
        if ($attempt -eq 29) {throw 'An installed copy is still in use. Close Foul Imp and Imp Calendar, then try again.'}
        Start-Sleep -Milliseconds 350
      }
    }
    $folder=Split-Path -Parent $target
    $license=Join-Path $folder 'SOUND-LICENSE.txt'
    if (Test-OrdinaryPath $license) {Remove-Item -LiteralPath $license}
    Remove-EmptyFolder $folder
  }
  foreach ($folder in @([string]$payload.desktop,$menu)) {
    if (-not (Test-OrdinaryPath $folder)) {continue}
    foreach ($name in @('Foul Imp.lnk','Foul Imp Pet.lnk','Foul Imp App.lnk','Uninstall Foul Imp.lnk','Imp Calendar.lnk')) {
      $path=Join-Path $folder $name
      if (Test-OrdinaryPath $path) {
        $link=$shell.CreateShortcut($path)
        if ($link.Arguments -in @('','--uninstall','--calendar') -and (Test-AppTarget $link.TargetPath $root) -and
            -not (Test-Path -LiteralPath $link.TargetPath)) {Remove-Item -LiteralPath $path}
      }
    }
  }
  Remove-EmptyFolder $menu
  Remove-Item -LiteralPath $marker
  Remove-EmptyFolder $root
  $message='Foul Imp was uninstalled. Your saved profile is still available if you reinstall.'
  $failed=$false
} catch {
  $message=$_.Exception.Message
  $failed=$true
}
if ($payload.quiet) {
  $message
} else {
  Add-Type -AssemblyName System.Windows.Forms
  [void][System.Windows.Forms.MessageBox]::Show($message,'Foul Imp',0, $(if ($failed) {16} else {64}))
}
if ($failed) {exit 1}
