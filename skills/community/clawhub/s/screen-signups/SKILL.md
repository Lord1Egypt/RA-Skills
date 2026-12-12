---
name: screen-signups
description: Adds an InternetData check to an app's sign-up, so accounts from Tor exits and relays (and hosting networks, VPNs and residential proxies, on a paid plan) are refused, using the official library for Next.js, Express, Better Auth, Django, Laravel or Rails. Use when someone wants to block sign-ups from Tor, VPNs, proxies, datacenters or some countries, stop fake or duplicate accounts, or add an IP check to a registration form.
---

# Screen sign-ups by network and country

Check the address only where an account is created, never on every page, and let the sign-up through when the lookup fails: an outage of ours should not stop anyone registering.

1. Find the handler that creates the account (a form action, a `POST` route, an auth library's sign-up endpoint) and the framework, then add the matching block below. Read the key from `INTERNETDATA_API_KEY`. Without one the check still runs, answering the country, the network, `is_tor` and `is_relay`. A free key answers the same on its organization's quota, and the network's type (`asn.type`) comes with a paid plan. Past the quota the API refuses the lookup, and the library counts it as failed and lets the sign-up through until the quota resets.
2. Work out where the client's address comes from before trusting it. Behind a proxy or CDN the socket peer is the proxy, so set the framework's trusted-proxy option, or read the header the edge overwrites (`CF-Connecting-IP` on Cloudflare). Never take the left-most `X-Forwarded-For` an edge of yours doesn't overwrite: the caller wrote it.
3. To refuse countries too, ask which, and add one more entry with their two-letter codes, `{ location: { country: ['CU', 'IR'] } }` in a condition, or a check of `location.country` where the block compares fields itself. Never pick the countries yourself.
4. With a paid key, offer to add VPNs and residential proxies (`is_vpn` and `is_resproxy`, `isVpn` and `isResproxy` in JavaScript and PHP). The free plan doesn't answer them, so on it they never match.
5. Tell the user what now happens to a refused sign-up, and that the default refuses with a `403`, which they may prefer to replace with a message on the form or a flag for review.

## Next.js

`npm install internetdata-next`, then run the proxy on the sign-up page alone (`proxy.ts` on Next 16, `middleware.ts` exporting `middleware` on 15), and refuse in the server action:

```ts
// proxy.ts
import { createProxy } from 'internetdata-next';

export const proxy = createProxy({ apiKey: process.env.INTERNETDATA_API_KEY });
export const config = { matcher: ['/signup'] };
```

```ts
// in the sign-up server action
import { headers } from 'next/headers';
import { readLookup } from 'internetdata-next';

// `result` is the answer as the API serves it, in snake_case.
const result = readLookup(await headers())?.result;
if (result?.is_tor || result?.is_relay || result?.asn?.type === 'hosting') {
    return { error: 'Please turn off your VPN or proxy to create an account.' };
}
```

## Express

`npm install internetdata-express`, and put it on the sign-up route alone:

```js
import { internetdata } from 'internetdata-express';

app.set('trust proxy', 'loopback'); // the proxy in front of you, if any
app.post('/signup', internetdata({
    apiKey: process.env.INTERNETDATA_API_KEY,
    blockCondition: [{ isTor: true }, { isRelay: true }, { asn: { type: 'hosting' } }],
}), signup);
```

## Better Auth

`npm install @internetdata/internetdata`, then a `before` hook on the sign-up endpoints:

```ts
import { betterAuth } from 'better-auth';
import { APIError, createAuthMiddleware } from 'better-auth/api';
import { InternetData } from '@internetdata/internetdata';

const internetdata = new InternetData({ apiKey: process.env.INTERNETDATA_API_KEY, timeoutMs: 2000 });

export const auth = betterAuth({
    hooks: {
        before: createAuthMiddleware(async (ctx) => {
            if (!ctx.path.startsWith('/sign-up')) return;
            const ip = ctx.headers?.get('cf-connecting-ip') ?? ctx.headers?.get('x-real-ip');
            if (!ip) return;
            const result = await internetdata.lookup(ip).catch(() => null);
            if (result?.isTor || result?.isRelay || result?.asn?.type === 'hosting') {
                throw new APIError('FORBIDDEN', { message: 'Please turn off your VPN or proxy to create an account.' });
            }
        }),
    },
});
```

Use the header the app's own edge sets: `cf-connecting-ip` on Cloudflare, `x-real-ip` from an nginx you run.

## Django

`pip install internetdata-django`, add `"internetdata_django.InternetDataMiddleware"` to `MIDDLEWARE`, skip every path but the sign-up's, and decorate the sign-up view:

```python
# settings.py
INTERNETDATA = {
    "api_key": os.environ.get("INTERNETDATA_API_KEY"),
    "skip": lambda request: not request.path.startswith("/signup"),
}
```

```python
from internetdata_django import block_if


@block_if([{"is_tor": True}, {"is_relay": True}, {"asn": {"type": "hosting"}}])
def signup(request): ...
```

## Laravel

`composer require internetdata/laravel`, `php artisan vendor:publish --tag=internetdata-config`, set `INTERNETDATA_API_KEY` in `.env`, and in `config/internetdata.php`:

```php
'block_condition' => [['isTor' => true], ['isRelay' => true], ['asn' => ['type' => 'hosting']]],
```

Then put the middleware on the registration route alone, not in `bootstrap/app.php`, where it would apply the condition to every page:

```php
Route::post('register', [RegisteredUserController::class, 'store'])
    ->middleware(\InternetData\Laravel\InternetDataMiddleware::class);
```

## Rails

`bundle add internetdata-rails`, configure it with no `block_condition` and a `skip` for every path but the sign-up's, and refuse in the registrations controller:

```ruby
# config/application.rb
config.internetdata = {
  api_key: ENV["INTERNETDATA_API_KEY"],
  skip: ->(request) { !request.path.start_with?("/signup") },
}
```

```ruby
before_action :refuse_network, only: :create

def refuse_network
  result = InternetData::Rails.lookup(request)&.result
  return unless result&.tor? || result&.relay? || result&.asn&.dig("type") == "hosting"

  redirect_back fallback_location: "/", alert: "Please turn off your VPN or proxy to create an account."
end
```

## What it doesn't do

It judges the address, not the person: a VPN user may be honest, and a fraudster on a home connection passes. A hosting network also carries company gateways and cloud desktops, so where the app's users work from those, flag such sign-ups for review rather than refuse them. It doesn't stop disposable email addresses or bots that sign up from clean addresses.
