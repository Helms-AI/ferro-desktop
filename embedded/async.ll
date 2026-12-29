
; Darwin arm64 passes both 24-byte callback arguments indirectly.
declare ptr @dispatch_get_global_queue(i64, i64)
declare void @dispatch_async_f(ptr, ptr, ptr)
define internal void @fd_queue(ptr %task) nounwind {
  %queue = call ptr @dispatch_get_global_queue(i64 0, i64 0)
  call void @dispatch_async_f(ptr %queue, ptr %task, ptr @fd_worker)
  ret void
}
define internal void @fd_complete(ptr %fn, ptr %ctx, i32 %status, ptr %result, ptr %error) nounwind {
  call void %fn(ptr %ctx, i32 %status, ptr %result, ptr %error)
  ret void
}
