# Google Analytics MCP (GA4 + Search Console) Tools

This MCP endpoint exposes **58 tools**. All tools are served by the Streamable HTTP endpoint `https://honetrue.top/mcp/analytics` (endpoint: `/mcp/analytics`), authenticated with a platform authorization code (`Authorization: Bearer gmp_...`).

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

## Site Verification (5)

- `siteverification_delete`
- `siteverification_get`
- `siteverification_get_token`
- `siteverification_list`
- `siteverification_verify`

## Google Account (1)

- `google_account_profile`
