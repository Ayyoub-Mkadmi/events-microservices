$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$entries = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'slides.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Add-Type -AssemblyName System.Drawing
function Color([string]$hex) {
    return [Convert]::ToInt32($hex.Substring(0,2),16) + 256*[Convert]::ToInt32($hex.Substring(2,2),16) + 65536*[Convert]::ToInt32($hex.Substring(4,2),16)
}
$background = Color '101624'; $ink = Color 'E9EDF7'; $accent = Color '73E3C8'; $muted = Color 'ACBBD4'; $card = Color '1B2538'
function Box($slide,$x,$y,$width,$height) {
    $shape=$slide.Shapes.AddShape(5,$x,$y,$width,$height)
    $shape.Fill.ForeColor.RGB=$card; $shape.Line.Visible=0
    return $shape
}
function Text($slide,[string]$content,$x,$y,$width,$height,$size,$color,$bold=$false) {
    $shape=$slide.Shapes.AddTextbox(1,$x,$y,$width,$height)
    $frame=$shape.TextFrame
    $frame.MarginLeft=0; $frame.MarginRight=0; $frame.MarginTop=0; $frame.MarginBottom=0
    $frame.WordWrap=-1; $frame.AutoSize=0
    $frame.TextRange.Text=$content
    $frame.TextRange.Font.Name='Segoe UI'
    $frame.TextRange.Font.Size=[single]$size
    $frame.TextRange.Font.Color.RGB=$color
    $frame.TextRange.Font.Bold=$(if($bold){-1}else{0})
    while($frame.TextRange.BoundHeight -gt ($height+1) -and $frame.TextRange.Font.Size -gt 14) {
        $frame.TextRange.Font.Size=[single]($frame.TextRange.Font.Size-1)
    }
    if($frame.TextRange.BoundHeight -gt ($height+3)) { throw 'Text overflow in presentation.' }
    return $shape
}
function Arrow($slide,$x1,$y1,$x2,$y2) {
    $line=$slide.Shapes.AddLine($x1,$y1,$x2,$y2)
    $line.Line.ForeColor.RGB=$accent; $line.Line.Weight=2; $line.Line.EndArrowheadStyle=3
}
function MetadataLink($slide,$x1,$y1,$x2,$y2) {
    $line=$slide.Shapes.AddLine($x1,$y1,$x2,$y2)
    $line.Line.ForeColor.RGB=$muted; $line.Line.Weight=1; $line.Line.DashStyle=2
}
$application=New-Object -ComObject PowerPoint.Application
$previousAlerts=$application.DisplayAlerts
$application.DisplayAlerts=1
$previousCount=$application.Presentations.Count
$deck=$application.Presentations.Add(0)
$deck.PageSetup.SlideWidth=960; $deck.PageSetup.SlideHeight=540
try {
    foreach($entry in $entries) {
        $slide=$deck.Slides.Add($deck.Slides.Count+1,12)
        $slide.FollowMasterBackground=0; $slide.Background.Fill.ForeColor.RGB=$background
        [void](Text $slide 'EVENTSPROJECT / DS MICROSERVICES' 40 20 850 20 12 $accent $true)
        [void](Text $slide $entry.title 40 56 880 62 30 $ink $true)
        if($entry.type -eq 'platform') {
            [void](Box $slide 90 135 300 50); [void](Text $slide 'Config Server' 110 146 260 30 20 $ink $true)
            [void](Box $slide 570 135 300 50); [void](Text $slide 'Eureka' 590 146 260 30 20 $ink $true)
            [void](Box $slide 355 225 250 55); [void](Text $slide 'Gateway / API' 375 241 210 30 20 $accent $true)
            MetadataLink $slide 240 185 420 225; MetadataLink $slide 720 185 540 225
            Arrow $slide 480 280 480 305
            $bus=$slide.Shapes.AddLine(105,305,855,305); $bus.Line.ForeColor.RGB=$muted
            $domains=@(@('Participant x2','participants'),@('Rôles CQRS','roles'),@('Événements','event'),@('Logistique','logistics'),@('Avis','feedback'),@('Statistiques','statistics'))
            for($i=0;$i -lt $domains.Count;$i++) {
                $left=40+150*$i; $center=$left+65
                Arrow $slide $center 305 $center 325
                [void](Box $slide $left 325 130 60)
                [void](Text $slide $domains[$i][0] ($left+8) 334 114 44 16 $ink $true)
                Arrow $slide $center 385 $center 415
                [void](Box $slide $left 415 130 50)
                [void](Text $slide ("MySQL`n"+$domains[$i][1]) ($left+8) 420 114 40 14 $muted)
            }
            [void](Text $slide $entry.description 40 478 880 26 14 $muted)
        } elseif($entry.type -eq 'diagram') {
            $nodes=@(
                @(80,135,300,55,'Config Server'), @(550,135,300,55,'Eureka'),
                @(80,255,200,65,'Gateway'), @(380,255,200,65,'Rôles CQRS'), @(680,255,200,65,'Participant x2'),
                @(80,410,200,55,'Axon Server'), @(380,410,200,55,'MySQL rôles'), @(680,410,200,55,'MySQL participants')
            )
            Arrow $slide 280 287 380 287; Arrow $slide 580 287 680 287
            Arrow $slide 480 320 480 410; Arrow $slide 780 320 780 410
            Arrow $slide 400 320 200 410
            MetadataLink $slide 230 190 180 255
            MetadataLink $slide 380 190 480 255
            MetadataLink $slide 550 190 580 255
            MetadataLink $slide 700 190 780 255
            foreach($node in $nodes) {
                [void](Box $slide $node[0] $node[1] $node[2] $node[3])
                [void](Text $slide $node[4] ($node[0]+12) ($node[1]+15) ($node[2]-24) ($node[3]-20) 19 $ink $true)
            }
            [void](Text $slide $entry.description 40 478 880 26 14 $muted)
        } elseif($entry.image) {
            $imagePath=Join-Path $projectRoot $entry.image
            if(-not(Test-Path -LiteralPath $imagePath)){ throw "Missing authentic evidence: $($entry.image)" }
            $bitmap=[Drawing.Image]::FromFile($imagePath)
            $scale=[Math]::Min(620/$bitmap.Width,365/$bitmap.Height)
            $width=$bitmap.Width*$scale; $height=$bitmap.Height*$scale; $bitmap.Dispose()
            [void]$slide.Shapes.AddPicture($imagePath,0,-1,(40+(620-$width)/2),(126+(365-$height)/2),$width,$height)
            [void](Text $slide $entry.description 690 140 230 340 19 $ink)
        } else {
            [void](Box $slide 40 135 880 340)
            [void](Text $slide $entry.description 66 160 828 288 24 $ink)
        }
        [void](Text $slide "Ayyoub-Mkadmi/events-microservices  |  $($slide.SlideIndex) / $($entries.Count)" 40 510 850 18 11 $muted)
    }
    # All descriptions are visible. No NotesPage or speaker-note content is written.
    $deck.SaveAs((Join-Path $PSScriptRoot 'Events-Microservices-Soutenance.pptx'),24)
    $deck.SaveAs((Join-Path $PSScriptRoot 'Events-Microservices-Soutenance.pdf'),32)
    Write-Host "Generated $($entries.Count) French slides and PDF, without speaker notes."
} finally {
    $deck.Close()
    $application.DisplayAlerts=$previousAlerts
    if($previousCount -eq 0 -and $application.Presentations.Count -eq 0){ $application.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($deck)
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($application)
}
