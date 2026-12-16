param([string]$PreviousInstaller,[ValidateSet('zh','en')][string]$Language='zh')
$Upgrade=[bool]$PreviousInstaller
$linkName=if($Language -eq 'zh'){'卸载 择影 PixSort.lnk'}else{'Uninstall PixSort.lnk'}
$ErrorActionPreference='Stop'
$settings=Get-Content -LiteralPath (Join-Path $PSScriptRoot '..\build\version.inc') -Raw -Encoding utf8
$version=[regex]::Match($settings,'#define Ver "(\d+\.\d+\.\d+)"').Groups[1].Value
if(-not $version){throw '缺少版本号'}
$setup=Join-Path $PSScriptRoot "..\release\PixSort-$version-Windows-x64.exe"
$mode=if($Upgrade){'升级'}else{'试装'}
$build=(Resolve-Path (Join-Path $PSScriptRoot '..\build')).Path
$test=Join-Path $build ("$mode $version-"+[Guid]::NewGuid().ToString('N'))
$appDir=Join-Path $test '摄影 工具\PixSort'
if(Test-Path -LiteralPath $appDir){throw '测试文件夹已存在'}
New-Item -ItemType Directory -Path $test -Force | Out-Null
if($Upgrade){
    $prior=(Resolve-Path -LiteralPath $PreviousInstaller).Path
    $old=Start-Process -FilePath $prior -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/PACKAGETEST=1','/NOICONS','/SP-',('/DIR="'+$appDir+'"')) -WorkingDirectory $test -PassThru -WindowStyle Hidden -Wait
    if($old.ExitCode -ne 0){throw '旧版试装失败'}
    $oldSettings=Join-Path $appDir '选片数据'
    New-Item -ItemType Directory -Path $oldSettings | Out-Null
    $pref=Join-Path $oldSettings 'recommend.json'
    Set-Content -LiteralPath $pref -Value '{"minimum":89,"limit":5}' -Encoding utf8
    $prefHash=(Get-FileHash -LiteralPath $pref).Hash
}
$log=Join-Path $test 'install.log'
$p=Start-Process -FilePath $setup -ArgumentList @("/LANG=$Language",'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/PACKAGETEST=1','/NOICONS','/SP-',('/DIR="'+$appDir+'"'),('/LOG="'+$log+'"')) -WorkingDirectory $test -PassThru -WindowStyle Hidden -Wait
if($p.ExitCode -ne 0){if(Test-Path $log){Get-Content $log -Tail 15};throw "安装返回 $($p.ExitCode)"}
if((Get-Content -LiteralPath (Join-Path $appDir 'install-language.txt') -Raw).Trim() -ne $Language){throw '安装语言不符'}
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.sha256') -Encoding utf8
if(Get-ChildItem -LiteralPath (Join-Path $appDir '_internal') -Recurse -File | Where-Object Name -Match 'x265|pillow_heif'){throw 'Unexpected encoder'}
foreach($line in $manifest){
    $expected,$rel=$line -split '  ',2
    $found=Get-FileHash -LiteralPath (Join-Path $appDir $rel)
    if($found.Hash -ne $expected){throw "校验失败 $rel"}
}
if($Upgrade){
    if((Get-FileHash -LiteralPath $pref).Hash -ne $prefHash){throw '升级时设置发生变化'}
    '升级后原设置完好'
}elseif(Test-Path (Join-Path $appDir '选片数据')){throw '首次启动前不应有照片库'}
foreach($legacy in 'libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll','msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll','raw_r.dll','VCOMP140.DLL'){
    if(Test-Path -LiteralPath (Join-Path $appDir ('_internal\'+$legacy))){throw "旧依赖残留 $legacy"}
}
"安装文件逐项校验通过 $($manifest.Count)"
$p=Start-Process -FilePath (Join-Path $appDir 'PixSort.exe') -ArgumentList '--self-test' -WindowStyle Hidden -WorkingDirectory $test -PassThru -Wait
Get-Content -LiteralPath (Join-Path $test 'check.log') -Encoding utf8
if($p.ExitCode -ne 0){throw "安装后自检失败 $($p.ExitCode)"}
$testdata=Join-Path $appDir '选片数据'
if(-not $Upgrade){New-Item -ItemType Directory -Path $testdata -ErrorAction Stop | Out-Null}
$sentinel=Join-Path $testdata 'catalog.json'
Set-Content -LiteralPath $sentinel -Value '{"data":{},"albums":["test"]}' -Encoding utf8
$before=(Get-FileHash -LiteralPath $sentinel).Hash
$entry=Join-Path $appDir $linkName
if(-not (Test-Path -LiteralPath $entry)){throw '安装目录缺少卸载入口'}
$shortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($entry)
if($shortcut.Arguments){throw '卸载入口不应跳过用户确认'}
$uninstaller=$shortcut.TargetPath
$photo=Join-Path $appDir '保留样片.png'
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\landscape.png') -Destination $photo
$photoBefore=(Get-FileHash -LiteralPath $photo).Hash
$keep=Join-Path $appDir '开发'
New-Item -ItemType Directory -Path $keep | Out-Null
Set-Content -LiteralPath (Join-Path $keep 'test.txt') -Value 'preserve' -Encoding utf8
'卸载入口和目标检查通过'
if((Get-Item -LiteralPath $uninstaller).FullName -ne (Join-Path $appDir 'unins000.exe')){throw '测试卸载路径错误'}
$p=Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART' -WindowStyle Hidden -WorkingDirectory $test -PassThru -Wait
if($p.ExitCode -ne 0){throw '测试卸载未完成'}
if(Test-Path (Join-Path $appDir 'PixSort.exe')){throw '程序未卸载'}
if(Test-Path -LiteralPath (Join-Path $appDir '_internal\ai')){throw 'AI 组件残留'}
if((Get-FileHash -LiteralPath $sentinel).Hash -ne $before){throw '测试记录被改动'}
if($Upgrade -and (Get-FileHash -LiteralPath $pref).Hash -ne $prefHash){throw '卸载时设置发生变化'}
if(Test-Path -LiteralPath $entry){throw '卸载入口残留'}
if((Get-FileHash -LiteralPath $photo).Hash -ne $photoBefore){throw '测试照片被改动'}
if(-not (Test-Path -LiteralPath (Join-Path $keep 'test.txt'))){throw '开发目录被改动'}
'卸载测试通过，已保留样片、模拟选片记录和开发文件。'
