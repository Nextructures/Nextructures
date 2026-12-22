# scripts/inspect_tekla_api.ps1
# Pure PowerShell Reflection Engine for Tekla Structures 2022 Open API Assemblies

$binDir = "D:\K2\TEKLA\2022.0\bin"
$assemblies = @(
    "Tekla.Structures.dll",
    "Tekla.Structures.Model.dll",
    "Tekla.Structures.Drawing.dll",
    "Tekla.Structures.Catalogs.dll"
)

$summary = @{}

foreach ($asmName in $assemblies) {
    $asmPath = Join-Path $binDir $asmName
    if (Test-Path $asmPath) {
        Write-Host "Analyzing: $asmName..."
        try {
            $bytes = [System.IO.File]::ReadAllBytes($asmPath)
            $asm = [System.Reflection.Assembly]::Load($bytes)
            $types = $asm.GetExportedTypes()
            
            $classes = @()
            $interfaces = @()
            $enums = @()
            
            foreach ($t in $types) {
                if ($t.IsInterface) {
                    $interfaces += $t.FullName
                } elseif ($t.IsEnum) {
                    $enumVals = [System.Enum]::GetNames($t)
                    $enums += @{ Name = $t.FullName; Values = $enumVals }
                } elseif ($t.IsClass) {
                    $props = $t.GetProperties([System.Reflection.BindingFlags]::Public -bor [System.Reflection.BindingFlags]::Instance) | ForEach-Object { $_.Name }
                    $methods = $t.GetMethods([System.Reflection.BindingFlags]::Public -bor [System.Reflection.BindingFlags]::Instance -bor [System.Reflection.BindingFlags]::DeclaredOnly) | ForEach-Object { $_.Name } | Select-Object -Unique
                    $classes += @{
                        Name = $t.FullName
                        BaseType = if ($t.BaseType) { $t.BaseType.FullName } else { "" }
                        PropertyCount = $props.Count
                        MethodCount = $methods.Count
                        Properties = $props
                    }
                }
            }
            
            $summary[$asmName] = @{
                TotalTypes = $types.Count
                ClassCount = $classes.Count
                InterfaceCount = $interfaces.Count
                EnumCount = $enums.Count
                Classes = $classes
                Interfaces = $interfaces
                Enums = $enums
            }
            Write-Host "  -> $asmName`: $($types.Count) types, $($classes.Count) classes, $($enums.Count) enums"
        } catch {
            Write-Warning "Failed to inspect ${asmName}: $_"
        }
    } else {
        Write-Warning "Not found: $asmPath"
    }
}

$outPath = "d:\K2\TEKLA\OpenBIM\scripts\tekla_2022_api_reflection.json"
$summary | ConvertTo-Json -Depth 5 | Out-File -FilePath $outPath -Encoding utf8
Write-Host "Reflection data saved to: $outPath"
