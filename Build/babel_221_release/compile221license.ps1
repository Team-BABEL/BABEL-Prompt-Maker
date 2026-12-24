$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$compiler='C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$pack=Join-Path $PSScriptRoot 'build_221license\final\packaging'
$helper=Join-Path $PSScriptRoot 'build_221license\final\helper_dist\BabelUpdateHelper221.exe'
foreach($mode in @('setup','update')) {
 $source=if($mode -eq 'update'){'Update_110.cs'}else{'Setup_110.cs'}
 $payload=if($mode -eq 'update'){Join-Path $pack 'payload.zip'}else{Join-Path $PSScriptRoot 'build_221license\final\payload_full.zip'}
 $out=Join-Path $PSScriptRoot "build_221license\final\${mode}_2.2.1_final.exe"
 if(Test-Path -LiteralPath $out){throw "Refusing to overwrite $out"}
 $compileArgs=@('/nologo','/target:winexe','/optimize+','/utf8output','/r:System.Drawing.dll','/r:System.Windows.Forms.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:Microsoft.CSharp.dll',"/win32icon:$pack\setup.ico","/out:$out")
 if($mode -eq 'update'){$compileArgs+='/define:UPDATE'}
 foreach($name in @('ci.png','notes.pdf','recycle.exe')){$compileArgs+="/resource:$pack\$name,$name"}
 $compileArgs+="/resource:$payload,payload.zip"
 if($mode -eq 'update'){$compileArgs+="/resource:$helper,helper.exe"}
 $compileArgs+=(Join-Path $pack $source)
 & $compiler $compileArgs
 if($LASTEXITCODE -ne 0){throw "compiler failed: $mode"}
}

