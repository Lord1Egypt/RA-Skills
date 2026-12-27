; Tauri 2.13 NSIS, current-user installs with a dedicated application directory.
; Merge this body into an existing POSTUNINSTALL hook if one is already defined.
!macro NSIS_HOOK_POSTUNINSTALL
  ; An in-place updater may run the original uninstaller and own its replacement.
  StrCmp $UpdateMode "1" skill_uninstall_done
  StrCmp $EXEPATH "$INSTDIR\uninstall.exe" skill_uninstall_done
  IfFileExists "$INSTDIR\uninstall.exe" 0 skill_uninstall_done
  Push $0
  StrCpy $0 20
  skill_uninstall_retry:
    Sleep 250
    ClearErrors
    Delete "$INSTDIR\uninstall.exe"
    IfFileExists "$INSTDIR\uninstall.exe" 0 skill_uninstall_removed
    IntOp $0 $0 - 1
    IntCmp $0 0 skill_uninstall_failed skill_uninstall_failed skill_uninstall_retry
  skill_uninstall_failed:
    DetailPrint "Could not remove $INSTDIR\uninstall.exe"
    SetErrorLevel 1
    Goto skill_uninstall_restore
  skill_uninstall_removed:
    ; Only remove an empty directory. Never recurse into user files.
    RMDir "$INSTDIR"
    ClearErrors
  skill_uninstall_restore:
    Pop $0
  skill_uninstall_done:
!macroend
