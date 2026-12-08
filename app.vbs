Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

base = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = base

pythonw = base & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pythonw) Then pythonw = "pythonw.exe"

' Inicia sem console (janela oculta) e sem bloquear o script.
sh.Run """" & pythonw & """ """ & base & "\bluemedia.py""", 0, False
