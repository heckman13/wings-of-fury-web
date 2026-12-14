# Sets up the Emscripten build environment for GSplus -> WebAssembly.
# Dot-source this in a PowerShell session, then run cmake/ninja/emcmake.
$proj = 'C:\Users\heckm\Downloads\wings-of-fury-web'
$tmp = "$proj\tmp"
Set-Location "$proj\emsdk"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
. .\emsdk_env.ps1 2>$null
# Redirect temp dirs into the workspace (sandbox-writable) and force the
# fixed canonical temp dir (avoids Python's broken mkdtemp ACL).
$env:TEMP = $tmp
$env:TMP = $tmp
$env:TMPDIR = $tmp
$env:EMCC_TEMP_DIR = $tmp
# Make cmake and ninja available.
$env:PATH = "$proj\cmake\bin;$proj\ninja;$env:PATH"
