param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$root = Split-Path -Parent $PSScriptRoot
$localExe = "$root\dist\PixSort\unins000.exe"
$keyName = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{B884E87F-6F00-4AC9-A951-D23767480FA1}_is1'

function Test-SafePath([string]$Path) {
    if ($Path -notmatch '^[A-Za-z]:\\' -or $Path -match '(^|\\)(选片数据|\.\.?)(\\|$)') { return $false }
    $part = $Path.Substring(0,3)
    foreach ($name in $Path.Substring(3).Split('\')) {
        $part = Join-Path $part $name
        if (!(Test-Path -LiteralPath $part)) { return $false }
        if ((Get-Item -LiteralPath $part -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }
    }
    return $true
}

function Test-PixSort([string]$Path) {
    return ((Test-SafePath $Path) -and
            (Test-SafePath ([IO.Path]::ChangeExtension($Path,'dat'))) -and
            (Test-SafePath (Join-Path (Split-Path -Parent $Path) 'PixSort.exe')))
}

function Get-InstalledExe {
    foreach ($hive in 'CurrentUser','LocalMachine') {
        foreach ($view in 'Registry64','Registry32') {
            $base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($hive,$view)
            $key = $null
            try {
                $key = $base.OpenSubKey($keyName)
                if (!$key) { continue }
                $cmd = [string]$key.GetValue('UninstallString')
                if ($cmd -match '^\s*"?([A-Za-z]:\\[^"]*\\unins\d{3}\.exe)"?(?:\s|$)') {
                    $exe = $Matches[1]
                    if (($exe -ne $localExe) -and (Test-PixSort $exe)) { $exe }
                }
            } finally {
                if ($key) { $key.Dispose() }
                $base.Dispose()
            }
        }
    }
}

function Get-SourceLinks {
    $desktop = [Environment]::GetFolderPath('DesktopDirectory')
    $shell = New-Object -ComObject WScript.Shell
    $workspace = Split-Path -Parent (Split-Path -Parent $root)
    foreach ($dir in @($desktop, $workspace) | Sort-Object -Unique) {
        if (!(Test-SafePath $dir)) { continue }
        foreach ($item in Get-ChildItem -LiteralPath $dir -File -Filter '*.lnk') {
            $path = $item.FullName
            if (!(Test-SafePath $path)) { continue }
            try { $link = $shell.CreateShortcut($path) } catch { continue }
            if ($link.WorkingDirectory -eq $root -and $link.Arguments.Trim('"') -eq 'app.py') { $path }
        }
    }
}

# Only known generated files. Never delete a directory recursively.
function Clear-GeneratedFiles([string]$Dir, [string]$Pattern) {
    if (!(Test-SafePath $Dir)) { return }
    foreach ($item in Get-ChildItem -LiteralPath $Dir -Force -File) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
        if ($item.Name -match $Pattern) { Remove-Item -LiteralPath $item.FullName }
    }
    if (!(Get-ChildItem -LiteralPath $Dir -Force)) { [IO.Directory]::Delete($Dir) }
}

$installed = @(Get-InstalledExe | Sort-Object -Unique)
$links = @(Get-SourceLinks)
$localLabel = if (Test-PixSort $localExe) { $localExe } else { '未找到可用的本地卸载程序' }
$installedLabel = if ($installed.Count) { $installed -join '，' } else { '未找到可用的已安装版' }
Write-Host '择影 PixSort 卸载与清理'
Write-Host '保留照片、选片数据和源码。请先关闭要卸载的程序。'
Write-Host "1  卸载本地打包版  $localLabel"
Write-Host "2  卸载 Windows 已安装版  $installedLabel"
Write-Host '3  清理源码快捷方式和 __pycache__、build 中的生成文件'
foreach ($link in $links) { Write-Host "   $link" }
Write-Host '0  退出'
if ($DryRun) { Write-Host '仅预览，未执行卸载或清理。'; exit 0 }

$choice = Read-Host '请选择 1、2、3 或 0'
switch -Exact ($choice) {
    '1' { $exe = $localExe }
    '2' {
        if (!$installed.Count) { Write-Host $installedLabel; exit 1 }
        $exe = $installed[0]
        if ($installed.Count -gt 1) {
            for ($i=0; $i -lt $installed.Count; $i++) { Write-Host "$($i+1)  $($installed[$i])" }
            $n = Read-Host '请选择安装位置编号'
            if ($n -notmatch '^[1-9]\d*$' -or [int]$n -gt $installed.Count) { exit 1 }
            $exe = $installed[([int]$n - 1)]
        }
    }
    '3' {
        if ((Read-Host '确认清理上述快捷方式和生成文件？[Y/N]') -ne 'Y') { exit 0 }
        foreach ($path in Get-SourceLinks) {
            if ($links -contains $path) { Remove-Item -LiteralPath $path }
        }
        foreach ($folder in '.','tests','tools','installer') {
            Clear-GeneratedFiles ([IO.Path]::GetFullPath("$root\$folder\__pycache__")) '\.pyc$'
        }
        Clear-GeneratedFiles "$root\build\PixSort\localpycs" '\.pyc$'
        Clear-GeneratedFiles "$root\build\PixSort" '^((Analysis|COLLECT|EXE|PKG|PYZ)-\d+\.toc|PixSort\.pkg|PYZ-\d+\.pyz|base_library\.zip|warn-PixSort\.txt|xref-PixSort\.html|PixSort\.exe)$'
        Clear-GeneratedFiles "$root\build" '^(version\.inc|check\.log)$'
        Write-Host '清理完成。其他文件已保留。'
        exit 0
    }
    default { exit 0 }
}
if (!(Test-PixSort $exe)) { Write-Host '未找到有效卸载程序。'; exit 1 }
if ((Read-Host "确认启动 $exe ？[Y/N]") -ne 'Y') { exit 0 }
$process = Start-Process -FilePath $exe -WorkingDirectory $root -Wait -PassThru
exit $process.ExitCode
