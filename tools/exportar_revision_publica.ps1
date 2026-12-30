$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$safe = 'safe.directory=' + $root.Replace('\','/')
$base = Join-Path $root '07_Backups'
$temp = Join-Path $base ('EXPORTACION_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
$output = Join-Path $base 'ProgramaFINAL_REVISION_PUBLICA.zip'
$checksum = $output + '.sha256'
if ((Test-Path -LiteralPath $output) -or (Test-Path -LiteralPath $checksum)) {
    throw 'El paquete de revisión o su hash ya existe; no se reemplaza.'
}
New-Item -ItemType Directory -Path $temp | Out-Null
$prefix = $temp + [IO.Path]::DirectorySeparatorChar
& git -c $safe -c core.autocrlf=false checkout-index --all --prefix=$prefix
if ($LASTEXITCODE -ne 0) { throw 'Falló git checkout-index.' }
$indexed = @(& git -c $safe ls-files | Sort-Object)
if ($LASTEXITCODE -ne 0) { throw 'No se pudo leer el índice Git.' }
$exported = @(Get-ChildItem -LiteralPath $temp -Recurse -File | ForEach-Object {
    $_.FullName.Substring($temp.Length + 1).Replace('\','/')
} | Sort-Object)
if (@(Compare-Object $indexed $exported).Count -ne 0) { throw 'Los nombres exportados difieren del índice.' }
foreach ($name in $indexed) {
    $path = Join-Path $temp $name.Replace('/', '\')
    $blob = (& git -c $safe rev-parse (':' + $name)).Trim()
    $fileBlob = (& git -c $safe hash-object --no-filters -- $path).Trim()
    if ($LASTEXITCODE -ne 0 -or $blob -ne $fileBlob) { throw "Contenido distinto del índice: $name" }
}
$stream = [IO.File]::Open($output, [IO.FileMode]::CreateNew)
try {
    $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($name in $indexed) {
            $entry = $archive.CreateEntry($name, [IO.Compression.CompressionLevel]::Optimal)
            $entry.LastWriteTime = [DateTimeOffset]::new(2026,12,29,0,0,0,[TimeSpan]::Zero)
            $source = [IO.File]::OpenRead((Join-Path $temp $name.Replace('/', '\')))
            try {
                $target = $entry.Open()
                try { $source.CopyTo($target) } finally { $target.Dispose() }
            } finally { $source.Dispose() }
        }
    } finally { $archive.Dispose() }
} finally { $stream.Dispose() }
$zip = [IO.Compression.ZipFile]::OpenRead($output)
$total = [long]0
try {
    if ($zip.Entries.Count -ne $indexed.Count) { throw 'Cantidad incorrecta de entradas ZIP.' }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($name in $indexed) {
            $entry = $zip.GetEntry($name)
            if ($null -eq $entry) { throw "Falta entrada ZIP: $name" }
            $total += $entry.Length
            $sourceHash = (Get-FileHash -LiteralPath (Join-Path $temp $name.Replace('/', '\')) -Algorithm SHA256).Hash.ToLowerInvariant()
            $data = $entry.Open()
            try { $entryHash = [BitConverter]::ToString($hasher.ComputeHash($data)).Replace('-','').ToLowerInvariant() }
            finally { $data.Dispose() }
            if ($sourceHash -ne $entryHash) { throw "Contenido ZIP distinto: $name" }
        }
    } finally { $hasher.Dispose() }
} finally { $zip.Dispose() }
$hash = (Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  ProgramaFINAL_REVISION_PUBLICA.zip" | Set-Content -LiteralPath $checksum -Encoding ascii
$resolvedTemp = [IO.Path]::GetFullPath($temp)
$resolvedBase = [IO.Path]::GetFullPath($base).TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
if (-not $resolvedTemp.StartsWith($resolvedBase,[StringComparison]::OrdinalIgnoreCase) -or
    -not (Split-Path $resolvedTemp -Leaf).StartsWith('EXPORTACION_')) {
    throw 'Destino temporal fuera de 07_Backups; no se elimina.'
}
Remove-Item -LiteralPath $resolvedTemp -Recurse -Force
"Archivos del índice y ZIP: $($indexed.Count)"
"Bytes descomprimidos: $total"
"Bytes ZIP: $((Get-Item -LiteralPath $output).Length)"
"ZIP: $output"
"SHA-256: $hash"
