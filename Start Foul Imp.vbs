Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
folder = fs.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = folder
If fs.FileExists(folder & "\dist\0.37.0\Foul Imp.exe") Then
  shell.Run Chr(34) & folder & "\dist\0.37.0\Foul Imp.exe" & Chr(34), 1, False
ElseIf fs.FileExists(folder & "\dist\0.3.0\Foul Imp.exe") Then
  shell.Run Chr(34) & folder & "\dist\0.3.0\Foul Imp.exe" & Chr(34), 1, False
ElseIf fs.FileExists(folder & "\dist\0.2.1\Foul Imp.exe") Then
  shell.Run Chr(34) & folder & "\dist\0.2.1\Foul Imp.exe" & Chr(34), 1, False
ElseIf fs.FileExists(folder & "\dist\Foul Imp.exe") Then
  shell.Run Chr(34) & folder & "\dist\Foul Imp.exe" & Chr(34), 1, False
Else
  shell.Run "pythonw.exe " & Chr(34) & folder & "\run.py" & Chr(34), 0, False
End If
