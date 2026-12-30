Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
!define APPVER "1.8.0"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\NBPlayer.Desktop"
!define APPKEY "Software\Classes\Applications\NBPlayer.exe"
Name "NB Player"
OutFile "NBPlayer-1.8.0-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\NBPlayer"
RequestExecutionLevel user
SetCompressor zlib
VIProductVersion "1.8.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "NB Player"
VIAddVersionKey /LANG=1033 "FileDescription" "NB Player Windows Setup"
VIAddVersionKey /LANG=1033 "CompanyName" "NBird"
VIAddVersionKey /LANG=1033 "FileVersion" "1.8.0"
VIAddVersionKey /LANG=1033 "ProductVersion" "1.8.0"
!define MUI_ICON "nbird.ico"
!define MUI_UNICON "nbird.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to NB Player"
!define MUI_WELCOMEPAGE_TEXT "Install NB Player Free for Windows. Watch video, listen to audio, and capture clips from authorized media. Click Next to continue."
!define MUI_FINISHPAGE_RUN "$INSTDIR\NBPlayer.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Launch NB Player"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "This installer requires 64-bit Windows."
    Abort
  ${EndIf}
  SetRegView 64
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\NBPlayer"
  IfFileExists "$INSTDIR\Uninstall.exe" existing
  IfFileExists "$INSTDIR\NBPlayer.exe" existing
  ReadRegStr $0 HKCU "${UNKEY}" "UninstallString"
  StrCmp $0 "" done
  existing:
    MessageBox MB_ICONEXCLAMATION "NB Player is already installed. Uninstall it from Settings > Apps before installing this build. Your playback history is retained."
    Abort
  done:
FunctionEnd

Section "NB Player (required)" SEC_MAIN
  SectionIn RO
  !include "install-files.nsh"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\NB Player"
  CreateShortcut "$SMPROGRAMS\NB Player\NB Player.lnk" "$INSTDIR\NBPlayer.exe"
  CreateShortcut "$SMPROGRAMS\NB Player\Uninstall NB Player.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "NB Player"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${APPVER}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "NBird"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\NBPlayer.exe"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
  WriteRegStr HKCU "${APPKEY}" "FriendlyAppName" "NB Player"
  WriteRegStr HKCU "${APPKEY}\shell\open\command" "" '"$INSTDIR\NBPlayer.exe" "%1"'
  !include "register-types.nsh"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "Desktop shortcut" SEC_DESKTOP
  CreateShortcut "$DESKTOP\NB Player.lnk" "$INSTDIR\NBPlayer.exe"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_MAIN} "Player, media engines, Start Menu and Open with integration."
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} "Add a shortcut to your desktop."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function un.onInit
  SetRegView 64
  SetShellVarContext current
FunctionEnd

Section "Uninstall"
  Delete "$DESKTOP\NB Player.lnk"
  Delete "$SMPROGRAMS\NB Player\NB Player.lnk"
  Delete "$SMPROGRAMS\NB Player\Uninstall NB Player.lnk"
  RMDir "$SMPROGRAMS\NB Player"
  DeleteRegKey HKCU "${APPKEY}"
  DeleteRegKey HKCU "${UNKEY}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
  !include "uninstall-files.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
