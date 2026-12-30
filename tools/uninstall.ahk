; Answers the messages of TIM's uninstaller, which has no silent mode.
; Argument: the uninstaller.
; Exit codes: 0 uninstalled, 1 TIM is running, 2 the uninstaller did not finish in time, 3 it closed too early.
#Requires AutoHotkey v2.0
#NoTrayIcon
#SingleInstance Force

; Without a desktop, such as in a scheduled task or a service, Windows reports windows as hidden
DetectHiddenWindows true

Run '"' A_Args[1] '"', , , &pid
message := "ahk_class #32770 ahk_pid " pid
finished := false
giveUp := A_TickCount + 300000

while ProcessExist(pid) {
  if (A_TickCount > giveUp) {
    ProcessClose pid
    ExitApp 2
  }
  ; Only answer the known messages. A window can close while it is being read, so try again if that fails.
  try {
    for window in WinGetList(message) {
      text := WinGetText(window)
      if InStr(text, "您确定要卸载此产品吗") {  ; Are you sure you want to uninstall this product? Yes
        ControlClick "Button1", window
      } else if InStr(text, "已成功地从您的计算机移除") {  ; Successfully removed from your computer. OK
        finished := true
        ControlClick "Button1", window
      } else if InStr(text, "TIM正在运行") {  ; TIM is running. Cancel
        ControlClick "Button2", window
        ProcessWaitClose pid, 10
        ProcessClose pid
        ExitApp 1
      }
    }
  }
  Sleep 500
}
ExitApp finished ? 0 : 3
