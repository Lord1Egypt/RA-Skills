# Instances

Instances are isolated BlindPay environments, one per stage of your stack, created in the dashboard.

Source: https://blindpay.com/docs/learn/instances

An instance is an isolated BlindPay environment. If your product has separate development, staging, and production environments, create one instance for each. All features live inside an instance: customers, bank accounts, wallets, virtual accounts, payouts, and payins.

Instances are created through the [BlindPay dashboard](https://app.blindpay.com). You cannot create them via the API.

Each instance is either a `development` or `production` instance. Both expose the same features but differ in KYC handling, network availability, and whether fiat actually moves.

**Note:**

All payouts and payins made on development instances skip the real fiat payment rails. Payouts do not move real money, and payins auto-complete a simulated deposit instead of waiting for a real bank transfer.

## Development vs. production

| Feature | Development | Production |
| --- | --- | --- |
| Customers | Supported | Supported |
| Bank accounts | Supported | Supported |
| Payout quotes | Supported | Supported |
| Payouts | Supported (no real fiat movement) | Supported |
| Payin quotes | Supported | Supported |
| Payins | Supported (auto-completes in ~30s) | Supported |
| KYC | Auto-approved | Automated (~60s) or manual review |
| EVM networks | `sepolia`, `base_sepolia`, `arbitrum_sepolia`, `polygon_amoy`, `tempo_testnet`, `arc_testnet` | `ethereum`, `base`, `polygon`, `arbitrum`, `tempo`, `arc` |
| Stellar | Testnet | Mainnet |
| Solana | Devnet | Mainnet |
| Tron | N/A | Mainnet (beta) |
| API keys | Supported | Supported |
| Webhooks | Supported | Supported |

On development instances, use USDB as the test stablecoin: a BlindPay-issued test token that stands in for real USDC or USDT. See [Sandbox vs. production](sandbox-vs-production.md) for the full testing workflow.

## Create an instance

### Open the dashboard

Go to the [BlindPay dashboard](https://app.blindpay.com) and click **Create instance**.

### Choose an environment

Choose whether the new instance is `development` or `production`. Development instances are ready immediately. You can own up to 10 development instances (deleting one doesn't free up a slot); production instances have no fixed cap here.

When creating a development instance, you can turn on **Seed sample data** to populate it with sample customers, bank accounts, blockchain wallets, virtual accounts, and a handful of quotes, payouts, and payins, so the dashboard isn't empty while you explore.

![Create instance screen in the BlindPay dashboard](https://pub-4fabf5dd55154f19a0384b16f2b816d9.r2.dev/Frame%201216401961.jpg)

### Wait for activation (production only)

New production instances may take up to 3 business days to set up. See [Cut-off times](../kb/cut-off-times.md) for full SLAs.

## Sub-instances for your customers' businesses

If your customers are businesses that move money for their own clients, onboard each one as its own instance instead of as a customer of yours. This keeps every party visible and screened. See [Nested payments](../kb/nested-payments.md) for why.

There is no separate sub-instance type. A sub-instance is a regular production instance that you create and that the business completes onboarding for.

### Create the instance

In the [BlindPay dashboard](https://app.blindpay.com), open the instance switcher and click **Create instance**. Create one production instance per business.

### Send the onboarding link

While the new instance is still in onboarding, click **Invite team** in the side menu. Under **Invite someone outside BlindPay**, enter the email of a person at the business and click **Send invite**. They get a private link to fill in the business details and upload the KYB documents. They don't need a BlindPay account. The link expires in 30 days, and you can also copy it from the dialog.

### Compliance review

Once the business submits, our compliance team reviews the instance like any other production instance. After it is approved, that business's customers are onboarded inside the instance, which has its own API keys.

## API keys are per-instance

An API key authenticates requests to one instance only. A key created for instance A will not work against instance B, even within the same organization. See [API keys](api-keys.md) to create and manage keys.

## Manage your instance

### Retrieve an instance

`GET /instances/{id}` returns the instance your API key is bound to: `id`, `name`, `type`, `onboarding_step` and `email_notifications`. Check `type` before moving money: `development` simulates settlement with the test token and moves no real funds, `production` moves real funds.

```bash [cURL]
curl --request GET \
  --url https://api.blindpay.com/v1/instances/in_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

### Read your onboarding data

Three `GET` routes return what your business submitted during instance onboarding (KYB):

| Endpoint | Returns |
| --- | --- |
| `GET /instances/{instance_id}/onboarding/business_details` | Legal name, tax ID, formation date, trading names, registered address and entity type |
| `GET /instances/{instance_id}/onboarding/business_profile` | Business industry, website, custody scenario and expected volume |
| `GET /instances/{instance_id}/onboarding/ownership_documents` | Incorporation, ownership and proof of address documents, and the owners on file |

### Update settings

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "name": "My instance",
    "email_notifications": true,
    "require_passkey": false
  }'
```

Requires the owner or admin role on the instance.

**Warning:**

`name` is required on every call, even when you are only changing one other field. Send the instance's current name along with whatever you are updating, or the request fails with `400`.

| Field | Type | Notes |
| --- | --- | --- |
| `name` | string | Required on every call. |
| `email_notifications` | boolean, optional | Omit it to leave the current value unchanged; there is no default on update. |
| `require_passkey` | boolean, optional | Omit it to leave the current value unchanged; there is no default on update. |
| `customer_rfi_emails_enabled` | boolean, optional | Omit it to leave the current value unchanged; there is no default on update. |
| `compliance_emails` | string[], optional, max 20 | When set, [instance RFI](../kb/instance-requests.md) and customer [RFI](rfi.md) emails go only to these addresses instead of every team member. Send an empty array to go back to notifying the whole team. |
| `customer_invite_redirect_url` | string, optional | Where a customer lands after finishing a hosted onboarding link. |
| `logo_url` | string, optional | Logo shown to your customers on hosted pages, such as the terms of service page. |
| `accent_color` | string, optional | Accent color for hosted pages, as a 6-digit hex value like `#1d4ed8`. |

### Delete an instance

Only the instance's current owner can delete it (`400 user_not_owner` for anyone else), and only from a signed-in dashboard session: an API key gets `403 user_not_allowed`. Deleting is a soft delete: the instance stops resolving immediately, but nothing is destroyed on BlindPay's side.

The dashboard sends this request from a signed-in session:

```text
DELETE /v1/instances/in_000000000000
```

## Team members

Changing the team (updating roles, removing members, inviting people) only works from a signed-in dashboard session. API keys can list members but get `403 team_management_requires_user_session` on any change, so a key cannot be used to grant roles.

### List members

```bash [cURL]
curl --url https://api.blindpay.com/v1/instances/in_000000000000/members \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

Returns every member of the instance with their `role`.

### Roles

| Role |
| --- |
| `owner` |
| `admin` |
| `finance` |
| `checker` |
| `operations` |
| `developer` |
| `viewer` |

`owner` is never assigned directly: `GET /instances/{id}/members` always reports it for whoever currently owns the instance, overriding whatever role is stored for that member. Use ownership transfer, below, to change who holds it.

### Update a member's role

The dashboard sends this request from a signed-in session:

```text
PUT /v1/instances/in_000000000000/members/us_000000000000

{ "user_role": "developer" }
```

Requires the owner, admin, or checker role on the instance. You can only grant roles up to your own level and only change members at or below it: owners and admins can grant `admin` and below, while a checker can only move non-admin members between non-admin roles. Anything else is rejected with `403 role_not_assignable`, and so is any request for the `owner` role.

You cannot change your own role (`400 cannot_update_own_role`) or the current owner's role (`400 cannot_update_instance_owner`). Transfer ownership first if you need to change what the owner can do. A `user_id` that is not a member of the instance returns `404 member_not_found`.

### Remove a member

The dashboard sends this request from a signed-in session:

```text
DELETE /v1/instances/in_000000000000/members/us_000000000000
```

Requires the owner or admin role on the instance. The current owner cannot be removed this way (`400 cannot_delete_instance_owner`); transfer ownership first.

### Transfer ownership

The dashboard sends this request from a signed-in session:

```text
POST /v1/instances/in_000000000000/ownership

{ "user_id": "us_000000000000" }
```

Only the current owner can transfer ownership, from a signed-in dashboard session (an API key gets `403 user_not_allowed`), and only to someone who is already a member of the instance (`400 new_owner_not_instance_member` otherwise; `400 already_instance_owner` if you pass yourself). Both accounts end up with the `admin` role in the underlying membership record: `owner` itself is derived from who currently holds ownership, not from a stored role, so the previous owner keeps full admin access after the transfer.

**Note:**

You can pass an `Idempotency-Key` header (up to 255 characters) on any update, delete, or ownership-transfer call on this page. Retrying with the same key and the same body replays the original response instead of repeating the action; the same key with a different body is rejected. Keys are remembered for 24 hours.

## Related

- [Sandbox vs. production](sandbox-vs-production.md): behavior differences in depth
- [API keys](api-keys.md): create and manage instance keys
- [Billing](billing.md): how usage is charged per instance
