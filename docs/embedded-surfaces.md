# Embedded interfaces on macOS arm64

Run `sh ci/build-plugin.sh` followed by `python3 -B ci/abi_inventory.py` with both pins checked out.
Clang supplies C function types. The export column checks the packaged library with nm.
Matching type spellings do not verify structure layout, enum values, lifetimes or runtime behavior.

## agent-desktop

`crates/ffi/include/agent_desktop.h` at `b0b7277bea09b770ef9d1fb45aad667bc432cd57`

89 of 89 declared names exported.

| Symbol | Pinned C function type | Ferro declaration | Library |
| --- | --- | --- | --- |
| `ad_abi_version` | `uint32_t (void)` | same spelling | exported |
| `ad_action_result_size` | `size_t (void)` | same spelling | exported |
| `ad_action_size` | `size_t (void)` | same spelling | exported |
| `ad_action_step_size` | `size_t (void)` | same spelling | exported |
| `ad_adapter_create` | `struct AdAdapter *(void)` | same spelling | exported |
| `ad_adapter_create_with_session` | `struct AdAdapter *(const char *)` | same spelling | exported |
| `ad_adapter_destroy` | `void (struct AdAdapter *)` | same spelling | exported |
| `ad_app_list_count` | `uint32_t (const struct AdAppList *)` | same spelling | exported |
| `ad_app_list_free` | `void (struct AdAppList *)` | same spelling | exported |
| `ad_app_list_get` | `const struct AdAppInfo *(const struct AdAppList *, uint32_t)` | same spelling | exported |
| `ad_check_permissions` | `AdResult (const struct AdAdapter *)` | same spelling | exported |
| `ad_clear_clipboard` | `AdResult (const struct AdAdapter *)` | same spelling | exported |
| `ad_close_app` | `AdResult (const struct AdAdapter *, const char *, _Bool)` | same spelling | exported |
| `ad_dismiss_all_notifications` | `AdResult (const struct AdAdapter *, const char *, struct AdNotificationList **, struct AdNotificationList **)` | same spelling | exported |
| `ad_dismiss_all_notifications_free` | `void (struct AdNotificationList *, struct AdNotificationList *)` | same spelling | exported |
| `ad_dismiss_notification` | `AdResult (const struct AdAdapter *, uint32_t, const char *, const char *, const char *)` | same spelling | exported |
| `ad_display_info_size` | `size_t (void)` | same spelling | exported |
| `ad_display_list_count` | `uint32_t (const struct AdDisplayList *)` | same spelling | exported |
| `ad_display_list_free` | `void (struct AdDisplayList *)` | same spelling | exported |
| `ad_display_list_get` | `const struct AdDisplayInfo *(const struct AdDisplayList *, uint32_t)` | `const AdDisplayInfo *(const struct AdDisplayList *, uint32_t)` | exported |
| `ad_drag` | `AdResult (const struct AdAdapter *, const struct AdDragParams *)` | same spelling | exported |
| `ad_drag_params_size` | `size_t (void)` | same spelling | exported |
| `ad_element_state_size` | `size_t (void)` | same spelling | exported |
| `ad_exact_ref_entry_size` | `size_t (void)` | same spelling | exported |
| `ad_exact_surface_info_size` | `size_t (void)` | same spelling | exported |
| `ad_exact_surface_list_count` | `uint32_t (const struct AdExactSurfaceList *)` | same spelling | exported |
| `ad_exact_surface_list_free` | `void (struct AdExactSurfaceList *)` | same spelling | exported |
| `ad_exact_surface_list_get` | `const struct AdExactSurfaceInfo *(const struct AdExactSurfaceList *, uint32_t)` | same spelling | exported |
| `ad_exact_window_info_size` | `size_t (void)` | same spelling | exported |
| `ad_exact_window_list_count` | `uint32_t (const struct AdExactWindowList *)` | same spelling | exported |
| `ad_exact_window_list_free` | `void (struct AdExactWindowList *)` | same spelling | exported |
| `ad_exact_window_list_get` | `const struct AdExactWindowInfo *(const struct AdExactWindowList *, uint32_t)` | same spelling | exported |
| `ad_execute_action` | `AdResult (const struct AdAdapter *, const struct AdNativeHandle *, const struct AdAction *, struct AdActionResult *)` | `AdResult (const struct AdAdapter *, const AdNativeHandle *, const AdAction *, AdActionResult *)` | exported |
| `ad_execute_action_with_policy` | `AdResult (const struct AdAdapter *, const struct AdNativeHandle *, const struct AdAction *, int32_t, struct AdActionResult *)` | `AdResult (const struct AdAdapter *, const AdNativeHandle *, const AdAction *, int32_t, AdActionResult *)` | exported |
| `ad_execute_by_ref` | `AdResult (const struct AdAdapter *, const char *, const struct AdAction *, int32_t, char **)` | same spelling | exported |
| `ad_execute_by_ref_timeout` | `AdResult (const struct AdAdapter *, const char *, const struct AdAction *, int32_t, int64_t, char **)` | same spelling | exported |
| `ad_execute_ref_action_exact_with_policy` | `AdResult (const struct AdAdapter *, const struct AdExactRefEntry *, const struct AdAction *, int32_t, struct AdActionResult *)` | same spelling | exported |
| `ad_find_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *, const struct AdFindQuery *, struct AdNativeHandle *)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *, const AdFindQuery *, AdNativeHandle *)` | exported |
| `ad_focus_window_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *)` | exported |
| `ad_free_action_result` | `void (struct AdActionResult *)` | `void (AdActionResult *)` | exported |
| `ad_free_handle` | `AdResult (const struct AdAdapter *, struct AdNativeHandle *)` | `AdResult (const struct AdAdapter *, AdNativeHandle *)` | exported |
| `ad_free_string` | `void (char *)` | same spelling | exported |
| `ad_free_tree` | `void (struct AdNodeTree *)` | `void (AdNodeTree *)` | exported |
| `ad_get` | `AdResult (const struct AdAdapter *, const struct AdNativeHandle *, const char *, char **)` | `AdResult (const struct AdAdapter *, const AdNativeHandle *, const char *, char **)` | exported |
| `ad_get_clipboard` | `AdResult (const struct AdAdapter *, char **)` | same spelling | exported |
| `ad_get_tree_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *, const struct AdTreeOptions *, struct AdNodeTree *)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *, const AdTreeOptions *, AdNodeTree *)` | exported |
| `ad_image_buffer_data` | `const uint8_t *(const struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_format` | `AdImageFormat (const struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_free` | `void (struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_height` | `uint32_t (const struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_scale_factor` | `double (const struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_size` | `uint64_t (const struct AdImageBuffer *)` | same spelling | exported |
| `ad_image_buffer_width` | `uint32_t (const struct AdImageBuffer *)` | same spelling | exported |
| `ad_init` | `AdResult (uint32_t)` | same spelling | exported |
| `ad_is_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *, const struct AdFindQuery *, const char *, _Bool *)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *, const AdFindQuery *, const char *, _Bool *)` | exported |
| `ad_last_error_code` | `AdResult (void)` | same spelling | exported |
| `ad_last_error_delivery_semantics` | `AdResult (struct AdDeliverySemantics *)` | same spelling | exported |
| `ad_last_error_details` | `const char *(void)` | same spelling | exported |
| `ad_last_error_message` | `const char *(void)` | same spelling | exported |
| `ad_last_error_platform_detail` | `const char *(void)` | same spelling | exported |
| `ad_last_error_suggestion` | `const char *(void)` | same spelling | exported |
| `ad_launch_app_exact` | `AdResult (const struct AdAdapter *, const char *, uint64_t, struct AdExactWindowInfo *)` | same spelling | exported |
| `ad_list_apps` | `AdResult (const struct AdAdapter *, struct AdAppList **)` | same spelling | exported |
| `ad_list_displays` | `AdResult (const struct AdAdapter *, struct AdDisplayList **)` | same spelling | exported |
| `ad_list_notifications` | `AdResult (const struct AdAdapter *, const struct AdNotificationFilter *, struct AdNotificationList **)` | same spelling | exported |
| `ad_list_surfaces_exact` | `AdResult (const struct AdAdapter *, uint32_t, struct AdExactSurfaceList **)` | same spelling | exported |
| `ad_list_windows_exact` | `AdResult (const struct AdAdapter *, const char *, _Bool, struct AdExactWindowList **)` | same spelling | exported |
| `ad_mouse_event` | `AdResult (const struct AdAdapter *, const struct AdMouseEvent *)` | same spelling | exported |
| `ad_mouse_event_with_modifiers` | `AdResult (const struct AdAdapter *, const struct AdMouseEvent *, const int32_t *, uint32_t)` | same spelling | exported |
| `ad_mouse_wheel` | `AdResult (const struct AdAdapter *, struct AdPoint, double, double, uint32_t)` | same spelling | exported |
| `ad_notification_action` | `AdResult (const struct AdAdapter *, const struct AdNotificationActionRequest *, struct AdActionResult *)` | same spelling | exported |
| `ad_notification_list_count` | `uint32_t (const struct AdNotificationList *)` | same spelling | exported |
| `ad_notification_list_free` | `void (struct AdNotificationList *)` | same spelling | exported |
| `ad_notification_list_get` | `const struct AdNotificationInfo *(const struct AdNotificationList *, uint32_t)` | same spelling | exported |
| `ad_ref_entry_size` | `size_t (void)` | same spelling | exported |
| `ad_release_exact_window_fields` | `void (struct AdExactWindowInfo *)` | same spelling | exported |
| `ad_resolve_element_exact` | `AdResult (const struct AdAdapter *, const struct AdExactRefEntry *, struct AdNativeHandle *)` | same spelling | exported |
| `ad_screenshot` | `AdResult (const struct AdAdapter *, const struct AdScreenshotTarget *, struct AdImageBuffer **)` | `AdResult (const struct AdAdapter *, const AdScreenshotTarget *, struct AdImageBuffer **)` | exported |
| `ad_screenshot_window_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *, struct AdImageBuffer **)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *, struct AdImageBuffer **)` | exported |
| `ad_set_clipboard` | `AdResult (const struct AdAdapter *, const char *)` | same spelling | exported |
| `ad_set_log_callback` | `AdResult (void (*)(int32_t, const char *))` | same spelling | exported |
| `ad_snapshot` | `AdResult (const struct AdAdapter *, const char *, int32_t, uint8_t, _Bool, _Bool, char **)` | same spelling | exported |
| `ad_status` | `AdResult (const struct AdAdapter *, char **)` | same spelling | exported |
| `ad_trace_export` | `AdResult (const struct AdAdapter *, int32_t, const char *, char **)` | same spelling | exported |
| `ad_trace_show` | `AdResult (const struct AdAdapter *, int32_t, const char *, char **)` | same spelling | exported |
| `ad_version` | `AdResult (char **)` | same spelling | exported |
| `ad_wait` | `AdResult (const struct AdAdapter *, const struct AdWaitArgs *, char **)` | same spelling | exported |
| `ad_wait_args_size` | `size_t (void)` | same spelling | exported |
| `ad_window_op_exact` | `AdResult (const struct AdAdapter *, const struct AdExactWindowInfo *, struct AdWindowOp)` | `AdResult (const struct AdAdapter *, const AdExactWindowInfo *, AdWindowOp)` | exported |

## Cua Driver

`libs/cua-driver/rust/include/cua_driver_abi.h` at `529243667397abaec5f178035920cc041aed98c6`

15 of 15 declared names exported.

| Symbol | Pinned C function type | Ferro declaration | Library |
| --- | --- | --- | --- |
| `cua_driver_abi_is_compatible_v1` | `_Bool (uint16_t, uint16_t)` | same spelling | exported |
| `cua_driver_abi_version_v1` | `CuaDriverStatus (CuaDriverAbiVersion *)` | same spelling | exported |
| `cua_driver_buffer_free_v1` | `void (CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_create_v1` | `CuaDriverStatus (const uint8_t *, size_t, CuaDriverHandle **, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_destroy_v1` | `void (CuaDriverHandle **)` | same spelling | exported |
| `cua_driver_invoke_v1` | `CuaDriverStatus (CuaDriverHandle *, const uint8_t *, size_t, const uint8_t *, size_t, CuaDriverCompletionV1, void *, CuaDriverOperation **, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_is_available_v1` | `CuaDriverStatus (CuaDriverHandle *, _Bool *, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_list_tools_json_v1` | `CuaDriverStatus (CuaDriverHandle *, CuaDriverBuffer *, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_metadata_json_v1` | `CuaDriverStatus (CuaDriverHandle *, CuaDriverBuffer *, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_operation_cancel_v1` | `void (CuaDriverOperation *)` | same spelling | exported |
| `cua_driver_operation_release_v1` | `void (CuaDriverOperation **)` | same spelling | exported |
| `cua_driver_session_create_v1` | `CuaDriverStatus (CuaDriverHandle *, const uint8_t *, size_t, CuaDriverSessionHandle **, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_session_destroy_v1` | `void (CuaDriverSessionHandle **)` | same spelling | exported |
| `cua_driver_session_invoke_v1` | `CuaDriverStatus (CuaDriverSessionHandle *, const uint8_t *, size_t, const uint8_t *, size_t, CuaDriverCompletionV1, void *, CuaDriverOperation **, CuaDriverBuffer *)` | same spelling | exported |
| `cua_driver_shutdown_v1` | `CuaDriverStatus (CuaDriverHandle *, CuaDriverCompletionV1, void *, CuaDriverOperation **, CuaDriverBuffer *)` | same spelling | exported |
