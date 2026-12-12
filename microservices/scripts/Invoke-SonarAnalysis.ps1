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
if (-not $env:SONAR_TOKEN) { throw 'SONAR_TOKEN must be supplied in the process environment.' }
$ErrorActionPreference='Continue'
& $executable -B -ntp -f "$projectRoot/pom.xml" verify -DskipTests -Psonar org.sonarsource.scanner.maven:sonar-maven-plugin:5.9.0.7382:sonar "-Dsonar.coverage.jacoco.xmlReportPaths=$projectRoot/coverage-report/target/site/jacoco-aggregate/jacoco.xml" "-Dsonar.scanner.skipJreProvisioning=true" "-Dsonar.qualitygate.wait=true" 2>&1 | ForEach-Object { $_.ToString() }
$ErrorActionPreference='Stop' 
if ($LASTEXITCODE -ne 0) { throw 'Sonar Maven command failed; inspect the compute task and local log.' }
# Windows PowerShell may retain stderr warning records despite Maven exit 0.
exit 0
