$ErrorActionPreference='Stop'
$source=Join-Path $PSScriptRoot '..\dist\PixSort'
$build=(Resolve-Path (Join-Path $PSScriptRoot '..\build')).Path
$test=Join-Path $build ('本地卸载测试-'+[Guid]::NewGuid().ToString('N'))
$dir=Join-Path $test '选图'
$new=New-Item -ItemType Directory -Path $test -ErrorAction Stop
if ($new.Parent.FullName -ne $build) {throw '测试目录不符'}
Copy-Item -LiteralPath $source -Destination $dir -Recurse
$keep=@('开发\source.txt','选片数据\catalog.json','选片数据\ratings.json','选片数据\recommend.json','选片数据\checks.json','_internal\extra.txt','原片.png')
$hashes=@{}
foreach($rel in $keep){
    $file=Join-Path $dir $rel
    $parent=Split-Path -Parent $file
    if(-not (Test-Path -LiteralPath $parent)){New-Item -ItemType Directory -Path $parent | Out-Null}
    if($rel -eq '原片.png'){Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\landscape.png') -Destination $file}
    else{Set-Content -LiteralPath $file -Value 'test' -Encoding utf8}
    $hashes[$file]=(Get-FileHash -LiteralPath $file).Hash
}
$log=Join-Path $test 'setup.log'
$p=Start-Process -FilePath (Join-Path $PSScriptRoot 'local-entry.exe') -ArgumentList @('/LANG=zh','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',('/DIR="'+$dir+'"'),('/LOG="'+$log+'"')) -WorkingDirectory $test -WindowStyle Hidden -Wait -PassThru
if($p.ExitCode -ne 0){Get-Content $log -Tail 18;throw "入口安装失败 $($p.ExitCode)"}
$link=Join-Path $dir '卸载 择影 PixSort.lnk'
if(-not (Test-Path -LiteralPath $link)){Get-Content $log -Tail 18;throw '未找到快捷方式'}
$shortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
$uninstall=$shortcut.TargetPath
if($uninstall -ne (Join-Path $dir 'unins000.exe') -or $shortcut.Arguments){throw "入口目标不正确 $uninstall"}
$exe=Join-Path $dir 'PixSort.exe'
$handle=[IO.File]::Open($exe,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
try{
    $locked=Start-Process -FilePath $uninstall -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -WorkingDirectory $test -WindowStyle Hidden -Wait -PassThru
    if($locked.ExitCode -eq 0 -or -not (Test-Path -LiteralPath $link)){throw '锁定文件检查失败'}
    '程序占用时已阻止卸载'
}finally{$handle.Dispose()}
$p=Start-Process -FilePath $uninstall -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -WorkingDirectory $test -WindowStyle Hidden -Wait -PassThru
if($p.ExitCode -ne 0){throw "卸载失败 $($p.ExitCode)"}
foreach($file in $hashes.Keys){
    if((Get-FileHash -LiteralPath $file).Hash -ne $hashes[$file]){throw "保留文件发生变化 $file"}
}
$left=Get-ChildItem -LiteralPath $dir -Recurse -File -Force
if($left.Count -ne $keep.Count){$left.FullName;throw '有残留文件'}
'本地版卸载通过，保留全部 7 个测试文件。'
