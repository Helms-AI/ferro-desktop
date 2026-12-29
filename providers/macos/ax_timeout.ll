; Ferro 0.2 represents external f32 as i64. Narrow a double to the
; Darwin AX API's native single-precision calling convention here.
target triple = "arm64-apple-macosx15.0.0"
declare i32 @AXUIElementSetMessagingTimeout(ptr, float)
define hidden i32 @fd_ax_timeout(ptr %node, double %seconds) nounwind {
  %value = fptrunc double %seconds to float
  %status = call i32 @AXUIElementSetMessagingTimeout(ptr %node, float %value)
  ret i32 %status
}
