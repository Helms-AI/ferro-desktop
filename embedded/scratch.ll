; Library-only storage for the Ferro 0.2 temporary string buffers. Every
; public call saves its own boundary, including reentrant calls on the same
; thread. Owned strings and records use CoreFoundation outside this chain.
@fd_buffers = internal thread_local global ptr null, align 8
declare void @llvm.trap()

define internal ptr @fd_allocate(i64 %capacity) nounwind {
  %large = icmp ugt i64 %capacity, 9223372036854775791
  br i1 %large, label %failed, label %allocate
allocate:
  %size = add i64 %capacity, 16
  %block = call ptr @malloc(i64 %size)
  %missing = icmp eq ptr %block, null
  br i1 %missing, label %failed, label %link
failed:
  call void @llvm.trap()
  unreachable
link:
  %previous = load ptr, ptr @fd_buffers, align 8
  store ptr %previous, ptr %block, align 8
  store ptr %block, ptr @fd_buffers, align 8
  %bytes = getelementptr i8, ptr %block, i64 16
  ret ptr %bytes
}

define internal void @fd_restore(ptr %boundary) nounwind {
entry:
  br label %check
check:
  %head = load ptr, ptr @fd_buffers, align 8
  %done = icmp eq ptr %head, %boundary
  br i1 %done, label %return, label %pop
pop:
  %next = load ptr, ptr %head, align 8
  store ptr %next, ptr @fd_buffers, align 8
  call void @free(ptr %head)
  br label %check
return:
  ret void
}
