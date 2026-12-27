# Google MCP Tools

Google MCP exposes **207 MCP tools**: 206 tools across 10 Google platforms plus 1 Google Account identity tool.

All 207 tools are available through the full-access Streamable HTTP endpoint at https://honetrue.top/mcp with one authorization code. Platform packages expose a scoped subset (plus the Google Account tool) on dedicated endpoints:

| Endpoint | Tools | Sections |
|---|---|---|
| `/mcp` (full access) | 207 | all sections below |
| `/mcp/analytics` | 58 | Google Analytics 4, Search Console, Site Verification, Google Account |
| `/mcp/youtube` | 43 | YouTube, Google Account |
| `/mcp/google-ads` | 25 | Google Ads, Google Account |
| `/mcp/google-drive` | 37 | Google Drive, Google Calendar, Google Sheets, Google Account |
| `/mcp/tag-manager` | 43 | Google Tag Manager, Google Account |
| `/mcp/pagespeed` | 6 | PageSpeed Insights, Google Account |

A platform authorization code is bound to its package and cannot call other platform endpoints.

## Google Ads (24)

- `google_ads_add_campaign_geo_targets`
- `google_ads_add_campaign_negative_keywords`
- `google_ads_add_keywords`
- `google_ads_create_ad_group`
- `google_ads_create_campaign`
- `google_ads_create_campaign_budget`
- `google_ads_create_responsive_search_ad`
- `google_ads_customer_service`
- `google_ads_generate_keyword_forecast`
- `google_ads_generate_keyword_ideas`
- `google_ads_keyword_historical_metrics`
- `google_ads_list_accessible_customers`
- `google_ads_mutate`
- `google_ads_query`
- `google_ads_remove_keyword`
- `google_ads_update_ad`
- `google_ads_update_ad_group`
- `google_ads_update_campaign`
- `google_ads_update_campaign_budget`
- `google_ads_update_campaign_status`
- `google_ads_update_keyword`
- `google_ads_upload_call_conversions`
- `google_ads_upload_click_conversions`
- `google_ads_upload_conversion_adjustments`

## Google Analytics 4 (40)

- `ga4_admin_request`
- `ga4_archive_custom_dimension`
- `ga4_archive_custom_metric`
- `ga4_batch_run_reports`
- `ga4_check_compatibility`
- `ga4_create_conversion_event`
- `ga4_create_custom_dimension`
- `ga4_create_custom_metric`
- `ga4_create_firebase_link`
- `ga4_create_google_ads_link`
- `ga4_create_key_event`
- `ga4_create_property`
- `ga4_create_web_data_stream`
- `ga4_delete_conversion_event`
- `ga4_delete_data_stream`
- `ga4_delete_firebase_link`
- `ga4_delete_google_ads_link`
- `ga4_delete_key_event`
- `ga4_get_data_stream`
- `ga4_get_metadata`
- `ga4_get_property`
- `ga4_list_account_summaries`
- `ga4_list_accounts`
- `ga4_list_conversion_events`
- `ga4_list_custom_dimensions`
- `ga4_list_data_streams`
- `ga4_list_firebase_links`
- `ga4_list_google_ads_links`
- `ga4_list_key_events`
- `ga4_list_properties`
- `ga4_realtime_report`
- `ga4_run_report`
- `ga4_update_conversion_event`
- `ga4_update_custom_dimension`
- `ga4_update_custom_metric`
- `ga4_update_data_retention`
- `ga4_update_data_stream`
- `ga4_update_google_ads_link`
- `ga4_update_key_event`
- `ga4_update_property`

## Search Console (12)

- `gsc_add_site`
- `gsc_delete_site`
- `gsc_delete_sitemap`
- `gsc_generative_ai`
- `gsc_get_site`
- `gsc_get_sitemap`
- `gsc_inspect_url`
- `gsc_list_sitemaps`
- `gsc_list_sites`
- `gsc_mobile_friendly_test`
- `gsc_query`
- `gsc_submit_sitemap`

## YouTube (42)

- `youtube_add_video_to_playlist`
- `youtube_analytics_add_group_item`
- `youtube_analytics_create_group`
- `youtube_analytics_delete_group`
- `youtube_analytics_delete_group_item`
- `youtube_analytics_list_group_items`
- `youtube_analytics_list_groups`
- `youtube_analytics_query`
- `youtube_channel_info`
- `youtube_create_playlist`
- `youtube_create_upload_link`
- `youtube_delete_caption`
- `youtube_delete_comment`
- `youtube_delete_playlist`
- `youtube_delete_video`
- `youtube_get_video`
- `youtube_get_video_rating`
- `youtube_list_captions`
- `youtube_list_comment_threads`
- `youtube_list_comments`
- `youtube_list_live_broadcasts`
- `youtube_list_live_streams`
- `youtube_list_my_videos`
- `youtube_list_playlist_items`
- `youtube_list_playlists`
- `youtube_list_subscriptions`
- `youtube_list_video_categories`
- `youtube_mark_comment_spam`
- `youtube_post_comment`
- `youtube_rate_video`
- `youtube_remove_playlist_item`
- `youtube_reply_comment`
- `youtube_search`
- `youtube_set_comment_moderation`
- `youtube_set_thumbnail`
- `youtube_subscribe`
- `youtube_unsubscribe`
- `youtube_update_caption`
- `youtube_update_playlist`
- `youtube_update_video`
- `youtube_upload_caption`
- `youtube_upload_video`

## Google Tag Manager (42)

- `gtm_container_snippet`
- `gtm_create_built_in_variable`
- `gtm_create_container`
- `gtm_create_tag`
- `gtm_create_trigger`
- `gtm_create_variable`
- `gtm_create_workspace`
- `gtm_delete_built_in_variable`
- `gtm_delete_container`
- `gtm_delete_tag`
- `gtm_delete_trigger`
- `gtm_delete_variable`
- `gtm_delete_version`
- `gtm_delete_workspace`
- `gtm_generic_create`
- `gtm_generic_delete`
- `gtm_generic_list`
- `gtm_generic_update`
- `gtm_get_container`
- `gtm_get_version`
- `gtm_get_workspace`
- `gtm_list_accounts`
- `gtm_list_built_in_variables`
- `gtm_list_container_resources`
- `gtm_list_containers`
- `gtm_list_tags`
- `gtm_list_triggers`
- `gtm_list_user_permissions`
- `gtm_list_variables`
- `gtm_list_versions`
- `gtm_list_workspaces`
- `gtm_live_version`
- `gtm_publish_workspace`
- `gtm_quick_preview`
- `gtm_set_latest_version`
- `gtm_sync_workspace`
- `gtm_undelete_version`
- `gtm_update_tag`
- `gtm_update_trigger`
- `gtm_update_variable`
- `gtm_update_workspace`
- `gtm_workspace_status`

## Google Drive (18)

- `drive_copy_file`
- `drive_create_comment`
- `drive_create_folder`
- `drive_create_permission`
- `drive_delete_file`
- `drive_delete_permission`
- `drive_download_file`
- `drive_export_file`
- `drive_get_file`
- `drive_list_comments`
- `drive_list_permissions`
- `drive_list_revisions`
- `drive_rename_file`
- `drive_search_files`
- `drive_update_file`
- `drive_update_file_content`
- `drive_update_permission`
- `drive_upload_file`

## Google Calendar (9)

- `calendar_create_event`
- `calendar_delete_event`
- `calendar_freebusy`
- `calendar_get_event`
- `calendar_list_calendars`
- `calendar_list_events`
- `calendar_move_event`
- `calendar_quick_add_event`
- `calendar_update_event`

## Google Sheets (9)

- `sheets_append_values`
- `sheets_batch_get_values`
- `sheets_batch_update`
- `sheets_batch_update_values`
- `sheets_clear_values`
- `sheets_create_spreadsheet`
- `sheets_get_spreadsheet`
- `sheets_get_values`
- `sheets_update_values`

## Site Verification (5)

- `siteverification_delete`
- `siteverification_get`
- `siteverification_get_token`
- `siteverification_list`
- `siteverification_verify`

## Google Account (1)

- `google_account_profile`

## PageSpeed Insights (5)

- `pagespeed_analyze_url`
- `pagespeed_audit_failures`
- `pagespeed_compare_strategies`
- `pagespeed_core_web_vitals`
- `pagespeed_opportunities`
