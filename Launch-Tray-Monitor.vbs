Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dashDir = fso.GetParentFolderName(WScript.ScriptFullName)
psScript = dashDir & "\paltro_tray_monitor.ps1"
sh.Run "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & psScript & """", 0, False
