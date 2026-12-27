; Pass a fixed relative path to a managed file in the selected installation.
; For per-machine installs use only a trusted, protected installation directory.
; OPEN_EXISTING checks for conflicting handles without truncating the file.
!include "LogicLib.nsh"
!macro RequireIdleFile RelativePath
  ${If} ${FileExists} "$INSTDIR\${RelativePath}"
    Push $0
    System::Call 'kernel32::CreateFileW(w "$INSTDIR\${RelativePath}", i 0x40010000, i 0, p 0, i 3, i 0, p 0) p.r0'
    ${If} $0 == -1
      Pop $0
      DetailPrint "Cannot replace or remove $INSTDIR\${RelativePath}"
      IfSilent +2
      MessageBox MB_OK|MB_ICONEXCLAMATION "Close the application and any programs using $INSTDIR\${RelativePath}, then retry."
      SetErrorLevel 1
      Abort
    ${EndIf}
    System::Call 'kernel32::CloseHandle(p r0)'
    Pop $0
  ${EndIf}
!macroend
