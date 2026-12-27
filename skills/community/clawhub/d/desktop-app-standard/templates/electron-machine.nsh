!include "${__FILEDIR__}\nsis-busy.nsh"
!macro customCheckAppRunning
  !insertmacro RequireIdleFile "${APP_EXECUTABLE_FILENAME}"
  !insertmacro RequireIdleFile "busy.dat"
!macroend
