; Answers the messages of TIM's uninstaller, which has no silent mode.
; Argument: the uninstaller.
; Exit codes: 0 uninstalled, 1 TIM is running, 2 the uninstaller did not finish in time, 3 it closed too early,
; 4 another error, such as the uninstaller not starting.
#Requires AutoHotkey v2.0
#NoTrayIcon
#SingleInstance Force

; Without a desktop, such as in a scheduled task or a service, Windows reports windows as hidden
DetectHiddenWindows true

; An error would otherwise show a message and wait for someone to close it. /ErrorStdOut only prevents that while loading.
pid := 0
OnError(Fail)
Fail(*) {
  if pid
    ProcessClose pid
  ExitApp 4
}

Run '"' A_Args[1] '"', , , &pid
message := "ahk_class #32770 ahk_pid " pid
finished := false
started := A_TickCount

while ProcessExist(pid) {
  ; The mask keeps the elapsed time right even if the tick count starts again from 0, as a 32-bit one does after 49.7 days
  if (((A_TickCount - started) & 0xFFFFFFFF) > 300000) {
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
