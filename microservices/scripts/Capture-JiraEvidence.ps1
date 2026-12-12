param([string]$PageUrl='', [string]$OutputName='jira-board', [switch]$ExistingJiraTab, [switch]$ScrollToBottom, [switch]$DismissReviewedSearchTour)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class JiraEvidenceWindow {
 public delegate bool EnumDelegate(IntPtr hwnd,IntPtr value);
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumDelegate callback,IntPtr value);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h,StringBuilder text,int count);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int command);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out Rect value);
 [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint flags,uint x,uint y,uint data,UIntPtr extra);
 public struct Rect { public int Left,Top,Right,Bottom; }
 public static IntPtr FindOpera() {
  IntPtr result=IntPtr.Zero;
  EnumWindows((h,v)=>{var b=new StringBuilder(1024);GetWindowText(h,b,1024);
   if(IsWindowVisible(h)&&b.ToString().EndsWith(" - Opera")) {result=h;return false;}return true;},IntPtr.Zero);
  return result;
 }
}
'@
[void][JiraEvidenceWindow]::SetThreadDpiAwarenessContext([IntPtr](-4))
$jiraWindow=[JiraEvidenceWindow]::FindOpera()
if($jiraWindow -eq [IntPtr]::Zero){throw 'No visible signed-in Opera window found.'}
[void][JiraEvidenceWindow]::ShowWindow($jiraWindow,3)
[void][JiraEvidenceWindow]::SetForegroundWindow($jiraWindow)
Start-Sleep -Milliseconds 500
if([JiraEvidenceWindow]::GetForegroundWindow() -ne $jiraWindow){throw 'Opera did not receive focus; no keystroke sent.'}
if($ExistingJiraTab){[Windows.Forms.SendKeys]::SendWait('^2')}
elseif($PageUrl){
 [Windows.Forms.SendKeys]::SendWait('^t')
 Start-Sleep -Milliseconds 700
 [Windows.Forms.SendKeys]::SendWait('^l')
 # Literal URLs must escape SendKeys control characters.
 $jiraTyped=$PageUrl.Replace('%','{%}').Replace('+','{+}').Replace('~','{~}')
 [Windows.Forms.SendKeys]::SendWait($jiraTyped)
 [Windows.Forms.SendKeys]::SendWait('{ENTER}')
}
for($jiraWait=0;$jiraWait -lt 45;$jiraWait++) {
 $jiraPageTitle=New-Object Text.StringBuilder 1024
 [void][JiraEvidenceWindow]::GetWindowText($jiraWindow,$jiraPageTitle,1024)
 if($jiraPageTitle.ToString() -match 'Jira|Kanban|KAN-\d+') { break }
 Start-Sleep -Seconds 1
}
if($jiraPageTitle.ToString() -notmatch 'Jira|Kanban|KAN-\d+') {
 throw 'Target page has not been verified as Jira; no screenshot taken.'
}
[Windows.Forms.SendKeys]::SendWait('{F11}')
try {
 Start-Sleep -Seconds 6
 [void][JiraEvidenceWindow]::SetCursorPos(1000,110)
 [JiraEvidenceWindow]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
 [JiraEvidenceWindow]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
 $jiraAutomation=[Windows.Automation.AutomationElement]::FromHandle($jiraWindow)
 $jiraTour=$jiraAutomation.FindFirst([Windows.Automation.TreeScope]::Descendants,
   (New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty,'Got it')))
 if($jiraTour -and $jiraTour.Current.IsEnabled) {
  $jiraInvoke=$null
  if($jiraTour.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern,[ref]$jiraInvoke)) { $jiraInvoke.Invoke() }
 }
 if($DismissReviewedSearchTour) {
  # Explicit operator option for the Got it button visually reviewed at 1920x1080.
  if($PageUrl -notmatch '/issues/' -or [Windows.Forms.Screen]::PrimaryScreen.Bounds.Width -ne 1920) { throw 'Reviewed tour coordinates do not match this page/display.' }
  [void][JiraEvidenceWindow]::SetCursorPos(1568,498)
  [JiraEvidenceWindow]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
  [JiraEvidenceWindow]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
  Start-Sleep -Seconds 2
 }
 if($ScrollToBottom) {
  [void][JiraEvidenceWindow]::SetCursorPos(1200,800)
  [JiraEvidenceWindow]::mouse_event(2048,0,0,4294966336,[UIntPtr]::Zero)
 }
 # Leave the pointer on empty header space so assignee hover cards stay closed.
 [void][JiraEvidenceWindow]::SetCursorPos(1000,110)
 [JiraEvidenceWindow]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
 [JiraEvidenceWindow]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
 Start-Sleep -Seconds 5
 if([JiraEvidenceWindow]::GetForegroundWindow() -ne $jiraWindow){throw 'Browser focus lost before capture.'}
 $jiraBounds=New-Object JiraEvidenceWindow+Rect
 [void][JiraEvidenceWindow]::GetWindowRect($jiraWindow,[ref]$jiraBounds)
 $jiraBitmap=New-Object Drawing.Bitmap(($jiraBounds.Right-$jiraBounds.Left),($jiraBounds.Bottom-$jiraBounds.Top))
 $jiraGraphics=[Drawing.Graphics]::FromImage($jiraBitmap)
 try {
  $jiraGraphics.CopyFromScreen($jiraBounds.Left,$jiraBounds.Top,0,0,$jiraBitmap.Size)
  $jiraRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
  $jiraLocal=Join-Path $jiraRoot '.local'
  $jiraPath=Join-Path $jiraLocal ($OutputName+'.png')
  $jiraBitmap.Save($jiraPath,[Drawing.Imaging.ImageFormat]::Png)
  $jiraTitle=New-Object Text.StringBuilder 1024
  [void][JiraEvidenceWindow]::GetWindowText($jiraWindow,$jiraTitle,1024)
  @{page=$OutputName;url=$PageUrl;windowTitle=$jiraTitle.ToString();capturedAt=[DateTime]::UtcNow.ToString('o');sha256=(Get-FileHash -LiteralPath $jiraPath -Algorithm SHA256).Hash.ToLower();authenticBrowserCapture=$true;width=$jiraBitmap.Width;height=$jiraBitmap.Height;reviewStatus='PENDING_VISUAL_REVIEW'} |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $jiraLocal ($OutputName+'.json')) -Encoding UTF8
  Write-Host "Captured Opera page for visual verification: $jiraPath"
 } finally {$jiraGraphics.Dispose();$jiraBitmap.Dispose()}
} finally {[Windows.Forms.SendKeys]::SendWait('{F11}')}

