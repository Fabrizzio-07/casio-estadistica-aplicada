param([string]$Salida = 'docs/desarrollo')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dest = Join-Path $root $Salida
New-Item -ItemType Directory -Path $dest -Force | Out-Null
$files = Get-ChildItem -LiteralPath $root -Recurse -File | Where-Object {
    $_.FullName -notlike (Join-Path $dest '*') -and
    $_.FullName -notlike (Join-Path $root '07_Backups\AUDITORIA_*')
}
$items = foreach ($file in $files) {
    [pscustomobject]@{
        Ruta = $file.FullName.Substring($root.Length + 1).Replace('\','/')
        Bytes = $file.Length
        SHA256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
}
$items = @($items | Sort-Object Ruta)
$items | Export-Csv -LiteralPath (Join-Path $dest 'INVENTARIO_SHA256.csv') -NoTypeInformation -Encoding UTF8
$groups = @($items | Group-Object SHA256 | Where-Object Count -gt 1 | Sort-Object Count -Descending)
$lines = @('# Duplicados exactos SHA-256', '', "Archivos: $($items.Count). Grupos de duplicados exactos: $($groups.Count).", '')
foreach ($group in $groups) {
    $lines += "## $($group.Name) ($($group.Count) archivos)"
    $lines += @($group.Group | ForEach-Object { '- ' + $_.Ruta })
    $lines += ''
}
$lines | Set-Content -LiteralPath (Join-Path $dest 'DUPLICADOS_SHA256.md') -Encoding UTF8
$items | Group-Object { ($_.Ruta -split '/')[0] } | Sort-Object Name | ForEach-Object {
    '{0}: {1} archivos, {2} bytes' -f $_.Name,$_.Count,(($_.Group | Measure-Object Bytes -Sum).Sum)
}
"Duplicados exactos: $($groups.Count) grupos"
