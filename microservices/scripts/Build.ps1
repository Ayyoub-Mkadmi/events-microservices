$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$projectJava = 'C:\Program Files\Java\jdk-22'
if (-not (Test-Path "$projectJava/bin/java.exe")) { throw 'Select an existing JDK 17+; no installation is performed.' }
$projectMaven = Get-Command mvn.cmd -ErrorAction SilentlyContinue
if (-not $projectMaven) {
    $projectMaven = Get-ChildItem "$env:USERPROFILE/.m2/wrapper/dists" -Recurse -Filter mvn.cmd |
      Where-Object FullName -Match 'apache-maven-3\.9\.14' | Select-Object -First 1
}
if (-not $projectMaven) { throw 'Select an existing Maven installation.' }
$env:JAVA_HOME = $projectJava
$env:Path = "$projectJava/bin;$env:Path"
$executable = if ($projectMaven.Source) { $projectMaven.Source } else { $projectMaven.FullName }
& $executable -B -ntp -f "$projectRoot/pom.xml" clean verify
if ($LASTEXITCODE -ne 0) { throw 'Build/test failure; do not start the stack.' }
# Windows PowerShell may retain stderr warning records despite Maven exit 0.
exit 0
