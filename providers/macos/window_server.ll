; ABI only. Ferro 0.2 cannot call optional C function pointers directly.
target triple = "arm64-apple-macosx15.0.0"
define hidden i32 @fd_window_connection(ptr %function) nounwind {
  %connection = call i32 %function()
  ret i32 %connection
}
define hidden i64 @fd_active_space(ptr %function, i32 %connection) nounwind {
  %space = call i64 %function(i32 %connection)
  ret i64 %space
}
define hidden ptr @fd_window_spaces(ptr %function, i32 %connection, i32 %scope, ptr %windows) nounwind {
  %spaces = call ptr %function(i32 %connection, i32 %scope, ptr %windows)
  ret ptr %spaces
}
define hidden ptr @fd_window_display(ptr %function, i32 %connection, i32 %window) nounwind {
  %display = call ptr %function(i32 %connection, i32 %window)
  ret ptr %display
}
define hidden i64 @fd_display_space(ptr %function, i32 %connection, ptr %display) nounwind {
  %space = call i64 %function(i32 %connection, ptr %display)
  ret i64 %space
}
