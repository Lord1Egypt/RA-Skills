# Connect a wearable

Guides: `https://docs.wellnizz.com/use-cases/connect-whoop` and `https://docs.wellnizz.com/use-cases/connect-oura`.

Wearables are always last unless the user explicitly asks to connect one first.

1. Read `GET /capabilities`. Start WHOOP or Oura only when that source has `status: "available"` and `first_party_oauth: true`. If `status` is `requires_setup`, say the host has not configured the app, do not ask for a client id or secret, and offer a CSV or JSON export. Otherwise `POST /connections/wearables/start` with the user's IDs and `source_provider` (`whoop` or `oura`). Do not send client credentials.
2. Open the returned `authorization_url` in the user's default browser for them, falling back to sharing the URL when the environment cannot open one. Do not ask them to copy `code` or `state` back into chat.
3. Poll `GET /connections/wearables/status` until the provider reports `active`.
4. If a manual refresh is needed, use `POST /connections/oura/sync` for Oura or `POST /connections/whoop/sync` for WHOOP, then call `POST /wearables/analyze`. Do not call the retired generic `POST /connections/wearables/sync` route. Automatic webhook sync keeps first-party tokens fresh.

WHOOP and Oura use Wellnizz first-party OAuth when the host has configured the app. Do not ask for a client ID or secret.

For Google Health Connect on Android, the user installs the separate **[Wellnizz Connect](https://play.google.com/apps/testing/com.foreverbetterhealthconnect.myapp)** app, signs in with the same email, chooses Google Health Connect, grants read permissions, and starts background sync. Health Connect can aggregate Fitbit, Samsung Health, and Google Fit first. Then call `GET /sources` and `POST /wearables/analyze` after the first sync. Installing Google's own Health Connect app alone does not upload anything to Wellnizz. Wellnizz Connect performs the authenticated sync.

An approved agent can request that upload with `POST /connections/wearables/start` and `source_provider: "health_connect"`. The response field `device_sync.status` is `waiting_for_phone`. Wellnizz cannot pull Health Connect from the phone. Tell the user to open the signed-in Wellnizz Connect app and grant Health Connect when it asks. The app uploads after that grant. If they deny the permission, stop and say the phone still needs it. Poll `GET /connections/wearables/status` until `device_sync_status` is `synced`, then call `GET /sources` and `POST /wearables/analyze`.

For any wearable without a live connector, upload a CSV or JSON export with `POST /imports/file` (category `wearables`), as described in [Connect data](flow_connect.md).

Read [Safety](shared_safety.md) before you describe the analyzed wearable result.
