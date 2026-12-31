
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

; Keep the host callback address local to this loaded image. No lock is
; held during the indirect call. The host owns the callback lifetime.
@fd_log_slot = internal global ptr null, align 8
define internal void @fd_set_logger(ptr %fn) nounwind {
  store atomic ptr %fn, ptr @fd_log_slot release, align 8
  ret void
}
define internal ptr @fd_logger() nounwind {
  %fn = load atomic ptr, ptr @fd_log_slot acquire, align 8
  ret ptr %fn
}
define internal void @fd_log_call(ptr %fn, i32 %level, ptr %message) nounwind {
  call void %fn(i32 %level, ptr %message)
  ret void
}
