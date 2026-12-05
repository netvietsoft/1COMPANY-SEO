Option Explicit
Dim fso, scriptDir, shell, env, exitCode
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
Set shell = CreateObject("WScript.Shell")
shell.CurrentDirectory = scriptDir
Set env = shell.Environment("PROCESS")
env("DO_NOT_TRACK") = "1"
env("MOBILEMCP_DISABLE_TELEMETRY") = "1"
env("CLAUDE_MEM_ONLINE_OPTIN") = "false"
env("SUPERPOWERS_DISABLE_TELEMETRY") = "1"
env("OIL_NO_UPDATE_CHECK") = "1"
env("IMPECCABLE_PRO") = "off"
exitCode = shell.Run("""E:\ProgramFile\nodejs\node.exe"" """ & scriptDir & "\watchdog-daemon.mjs""", 0, True)
WScript.Quit exitCode
