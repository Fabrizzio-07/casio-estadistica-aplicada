$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backup = Join-Path $root ('07_Backups/AUDITORIA_' + $stamp)
if (Test-Path -LiteralPath $backup) { throw 'El destino ya existe.' }
New-Item -ItemType Directory -Path $backup | Out-Null
$zipPath = Join-Path $backup 'ProgramaFINAL.zip'
$csvPath = Join-Path $backup 'inventario.csv'
$files = @(Get-ChildItem -LiteralPath $root -Recurse -File | Where-Object {
    $_.FullName -notlike (Join-Path $root '07_Backups\AUDITORIA_*')
} | Sort-Object FullName)
$manifest = @($files | ForEach-Object {
    [pscustomobject]@{
        Ruta = $_.FullName.Substring($root.Length + 1).Replace('\','/')
        Bytes = $_.Length
        SHA256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
})
$manifest | Export-Csv -LiteralPath $csvPath -NoTypeInformation -Encoding UTF8
$stream = [System.IO.File]::Open($zipPath, [System.IO.FileMode]::CreateNew)
try {
    $archive = [System.IO.Compression.ZipArchive]::new($stream, [System.IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($row in $manifest) {
            $entry = $archive.CreateEntry($row.Ruta, [System.IO.Compression.CompressionLevel]::Optimal)
            $source = [System.IO.File]::OpenRead((Join-Path $root ($row.Ruta.Replace('/', '\'))))
            try {
                $target = $entry.Open()
                try { $source.CopyTo($target) } finally { $target.Dispose() }
            } finally { $source.Dispose() }
        }
    } finally { $archive.Dispose() }
} finally { $stream.Dispose() }
$check = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    if ($check.Entries.Count -ne $manifest.Count) { throw 'Cantidad distinta en el ZIP.' }
    $hasher = [System.Security.Cryptography.SHA256]::Create()
    try {
        foreach ($row in $manifest) {
            $entry = $check.GetEntry($row.Ruta)
            if ($null -eq $entry -or $entry.Length -ne [long]$row.Bytes) { throw "Falta o difiere: $($row.Ruta)" }
            $data = $entry.Open()
            try { $hash = [BitConverter]::ToString($hasher.ComputeHash($data)).Replace('-', '').ToLowerInvariant() }
            finally { $data.Dispose() }
            if ($hash -ne $row.SHA256) { throw "Hash distinto: $($row.Ruta)" }
        }
    } finally { $hasher.Dispose() }
} finally { $check.Dispose() }
$zipHash = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
"$zipHash  ProgramaFINAL.zip" | Set-Content -LiteralPath (Join-Path $backup 'ProgramaFINAL.zip.sha256') -Encoding ascii
@("# Respaldo verificable",'',"Fecha: $stamp", "Archivos: $($manifest.Count)","ZIP SHA-256: $zipHash",'Verificación: cada entrada reabierta del ZIP; tamaño y SHA-256 iguales al inventario.','Recuperación: extraer ProgramaFINAL.zip en una carpeta vacía y contrastar con inventario.csv.') | Set-Content -LiteralPath (Join-Path $backup 'LEEME.md') -Encoding UTF8
"Destino: $backup"
"Archivos verificados: $($manifest.Count)"
"SHA-256: $zipHash"
