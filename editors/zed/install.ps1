# SPDX-License-Identifier: Apache-2.0
# Install a prebuilt local language package without altering Zed's user settings.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$wasm = Join-Path $root 'rattle\build\zed-unravel\unravel.wasm'
$target = Join-Path $env:LOCALAPPDATA 'Zed\extensions\installed\unravel'
if (Test-Path -LiteralPath $target) { throw "Extension already exists at $target" }
if (!(Test-Path -LiteralPath $wasm -PathType Leaf)) { throw "Build $wasm first." }
if (!(Test-Path -LiteralPath "$root\rattle\build\unravel" -PathType Leaf)) {
    throw 'Build the full Unravel compiler first.'
}
$package = Join-Path $root ('rattle\build\zed-unravel\package-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path "$package\grammars" | Out-Null
Copy-Item -LiteralPath $wasm -Destination "$package\grammars"
Copy-Item -LiteralPath "$PSScriptRoot\languages" -Destination $package -Recurse
$taskPath = "$package\languages\unravel\tasks.json"
$tasks = Get-Content -LiteralPath $taskPath -Raw | ConvertFrom-Json
$tasks[0].cwd = $PSScriptRoot
$json = ConvertTo-Json -InputObject @($tasks) -Depth 6
[IO.File]::WriteAllText($taskPath, $json, [Text.UTF8Encoding]::new($false))
# Write the manifest last so a running editor never loads a partial package.
Copy-Item -LiteralPath $package -Destination $target -Recurse
Copy-Item -LiteralPath "$PSScriptRoot\extension.toml" -Destination $target
Write-Output "Installed Unravel in $target"
