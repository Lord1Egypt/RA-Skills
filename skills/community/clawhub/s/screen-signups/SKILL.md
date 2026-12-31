---
name: screen-signups
description: Adds an InternetData check to an app's sign-up, so accounts from Tor nodes (and hosting networks, VPNs and residential proxies, on a paid plan) are refused while iPhone users on iCloud Private Relay still get in, using the official library for Next.js, Express, Better Auth, Django, Laravel or Rails. Use when someone wants to block sign-ups from Tor, VPNs, proxies, datacenters or some countries, stop fake or duplicate accounts, or add an IP check to a registration form.
---

# Screen sign-ups by network and country

Check the address only where an account is created, never on every page, and let the sign-up through when the lookup fails: an outage of ours should not stop anyone registering.

1. Find the handler that creates the account (a form action, a `POST` route, an auth library's sign-up endpoint) and the framework, then add the matching block below. Read the key from `INTERNETDATA_API_KEY`. Without one the check still runs, answering the country, the network, `is_tor` and `is_relay`. A free key answers the same on its organization's quota, and the network's type (`asn.type`) comes with a paid plan. Past the quota the API refuses the lookup, and the library counts it as failed and lets the sign-up through until the quota resets.
2. Work out where the client's address comes from before trusting it. Behind a proxy or CDN the socket peer is the proxy, so set the framework's trusted-proxy option, or read the header the edge overwrites (`CF-Connecting-IP` on Cloudflare). Never take the left-most `X-Forwarded-For` an edge of yours doesn't overwrite: the caller wrote it.
3. Keep the relay test in front, as every block below has it. A relay (`is_relay`) is iCloud Private Relay, Cloudflare WARP or a company's web gateway: ordinary people, who would be told to turn off a VPN they don't have. Its addresses are often listed as hosting too, and some as VPNs or residential proxies, so a rule on any of those refuses them unless the relay is tested first. The library's own block condition can't make that exception, which is why the decision sits in the app's code.
4. To refuse countries too, ask which, and test `location.country` against their two-letter codes on a line of its own above the relay's, so it holds for a relay as well. Never pick the countries yourself.
5. With a paid key, offer to add VPNs and residential proxies (`is_vpn` and `is_resproxy`, which are `isVpn` and `isResproxy` in the Express, Better Auth and Laravel blocks) beside the hosting test. The free plan doesn't answer them, so on it they never match.
6. Tell the user what now happens to a refused sign-up: a message on the form in Next.js and a `403` elsewhere, which they may prefer to replace with a flag for review.

## Next.js

`npm install internetdata-next`, then run the proxy on every page, with a lookup for the sign-up's own `POST` alone (`proxy.ts` on Next 16, `middleware.ts` exporting `middleware` on 15), and refuse in the server action:

```ts
// proxy.ts
import { createProxy, xffIpSelector } from 'internetdata-next';

// Every address a sign-up is posted to: this takes `/signup`, `/signup/` and `/en/signup`.
const signUpPages = /\/signup\/?$/;

export const proxy = createProxy({
    apiKey: process.env.INTERNETDATA_API_KEY,
    // The right-most X-Forwarded-For entry, the address the one proxy in front of you saw (Vercel, or nginx with
    // $proxy_add_x_forwarded_for). The left-most is whatever the caller sent. On Cloudflare:
    // headerIpSelector('CF-Connecting-IP'). With no proxy at all, the caller writes the whole header.
    ipSelector: xffIpSelector({ depth: 1 }),
    // A server action is posted to the page its form is on, so a page view and every other POST cost no lookup.
    skip: (request) => request.method !== 'POST' || !signUpPages.test(request.nextUrl.pathname),
});
// Every page, since the proxy is what takes off an x-internetdata header that the visitor wrote.
export const config = { matcher: ['/((?!_next/static/|_next/image$).*)'] };
```

```ts
// in the sign-up server action
import { headers } from 'next/headers';
import { readLookup } from 'internetdata-next';

const lookup = readLookup(await headers());
// A failed lookup still leaves one here, with its error. None at all means the action was posted to another page.
if (!lookup) return { error: 'Please create your account on the sign-up page.' };
if (lookup.error) console.warn('internetdata unavailable:', lookup.error);
// `result` is the answer as the API serves it, in snake_case, and missing when the lookup failed.
const result = lookup.result;
if (result && !result.is_relay && (result.is_tor || result.asn?.type === 'hosting')) {
    return { error: 'Please turn off your VPN or proxy to create an account.' };
}
```

`signUpPages` has to match every address a sign-up is posted to, or the check turns away the sign-ups sent there. For a server action that's each page with the form on it. A form that submits with `fetch` posts to a Route Handler, so add its path, such as `/api/register`, and where a rewrite leads there, the path the browser asks for. The check goes at the top of that handler, and since a handler has to return a `Response`, both refusals become `NextResponse.json({ error: '...' }, { status: 403 })`.

Next can run a server action for a `POST` to a page that doesn't hold its form, so without the `!lookup` line someone could sign up unchecked by posting it elsewhere. Keep the `matcher` this wide too: `readLookup` believes whatever the `x-internetdata` header says, and only a page the proxy runs on has a visitor's own copy taken off.

Where the app has a proxy already, such as one for languages or sessions, keep it and call this one from it: `createGuard` takes the same options, `const lookup = await guard(request)` looks the visitor up, and `guard.forward(request, lookup)` is the response that carries the answer to the app. A response the app's own proxy builds instead carries none, so the check would turn every sign-up away. [Doing other work in the same proxy](https://github.com/internetdata/sdk-nodejs-nextjs#doing-other-work-in-the-same-proxy) shows it.

Next passes on only the first 10 MB of a body that goes through a proxy. If the app takes larger uploads, raise `experimental.proxyClientMaxBodySize` (`middlewareClientMaxBodySize` on 15).

## Express

`npm install internetdata-express`, and give the sign-up route the lookup, then the decision:

```js
import { internetdata } from 'internetdata-express';

// The proxy in front of you, if any. 'loopback' is one on this machine. For a load balancer elsewhere, name its subnet
// ('10.0.0.0/8'), or every visitor has the balancer's address and passes.
app.set('trust proxy', 'loopback');

const lookUp = internetdata({ apiKey: process.env.INTERNETDATA_API_KEY });

function screen(req, res, next) {
    const { result, error } = req.internetdata;
    if (error) console.warn('internetdata unavailable:', error.message);
    if (result && !result.isRelay && (result.isTor || result.asn?.type === 'hosting')) {
        return res.status(403).json({ error: 'Please turn off your VPN or proxy to create an account.' });
    }
    next();
}

app.post('/signup', lookUp, screen, signup);
```

## Better Auth

`npm install internetdata-better-auth`, and add its plugin, which looks up the visitor behind each email sign-up before the account is created:

```ts
import { betterAuth } from 'better-auth';
import { APIError } from 'better-auth/api';
import { internetdata } from 'internetdata-better-auth';

export const auth = betterAuth({
    advanced: {
        // The one header your own edge writes: x-real-ip from an nginx you run, cf-connecting-ip on Cloudflare.
        ipAddress: { ipAddressHeaders: ['x-real-ip'] },
    },
    plugins: [
        internetdata({
            apiKey: process.env.INTERNETDATA_API_KEY,
            // Runs before the account is made, and an APIError thrown here refuses it.
            onLookup: ({ result }) => {
                if (result && !result.isRelay && (result.isTor || result.asn?.type === 'hosting')) {
                    throw new APIError('FORBIDDEN', {
                        message: 'Please turn off your VPN or proxy to create an account.',
                    });
                }
            },
        }),
    ],
});
```

Name only a header the edge overwrites, never one a caller could send past it. With no `ipAddressHeaders`, Better Auth reads `X-Forwarded-For`, and the plugin checks its right-most entry. A lookup waits at most 2.5 seconds, isn't retried, and a failed one is logged through Better Auth's logger. An account made through a social provider is checked only with `paths: ['/sign-up/email', '/sign-in/social']`, which refuses existing users on Tor or a hosting network as well. The same goes for every plugin that makes an account at a first sign-in, such as magic links and emailed codes: add its endpoint to `paths`, or tell the user that those sign-ups aren't checked.

## Django

`pip install internetdata-django`, add `"internetdata_django.InternetDataMiddleware"` to `MIDDLEWARE`, and have it look up the form's `POST` alone:

```python
# settings.py
import os
import re

from internetdata_django import xff_ip_selector

INTERNETDATA = {
    "api_key": os.environ.get("INTERNETDATA_API_KEY"),
    # The address the one proxy in front of you saw. Django reads no forwarded header by itself. With no proxy, leave
    # this out. On Cloudflare: header_ip_selector("CF-Connecting-IP").
    "ip_selector": xff_ip_selector(1),
    # This takes /signup, /en/signup and /accounts/signup. Put the app's own path here if it's another.
    "skip": lambda request: request.method != "POST" or not re.match(r"(/[^/]+)?/signup", request.path),
}
```

Then put a decorator on the sign-up view:

```python
import functools
import logging

from django.http import JsonResponse
from internetdata_django import lookup

logger = logging.getLogger(__name__)


def screened(view):
    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        found = lookup(request)
        if found and found.error:
            logger.warning("internetdata unavailable: %s", found.error)
        if not found and request.method == "POST":
            logger.error("internetdata: %s isn't checked, since skip in settings.py leaves it out", request.path)
        result = found.result if found else None
        if result and not result.is_relay and (result.is_tor or result.asn.type == "hosting"):
            return JsonResponse({"error": "Please turn off your VPN or proxy to create an account."}, status=403)
        return view(request, *args, **kwargs)

    return wrapper


@screened
def signup(request): ...
```

A class-based view takes it as `@method_decorator(screened, name="dispatch")`. An `async def` view needs an `async` wrapper that awaits the view.

## Laravel

`composer require internetdata/laravel`, set `INTERNETDATA_API_KEY` in `.env`, and put the middleware on the registration route alone, not in `bootstrap/app.php`, where it would look up every page:

```php
Route::post('register', [RegisteredUserController::class, 'store'])
    ->middleware(\InternetData\Laravel\InternetDataMiddleware::class);
```

It checks `$request->ip()`, so behind a proxy name that proxy with Laravel's `trustProxies`. Then decide at the top of `store()`:

```php
use Illuminate\Support\Facades\Log;
use InternetData\Laravel\InternetDataMiddleware;

$lookup = InternetDataMiddleware::lookup($request);
if ($lookup?->error) {
    Log::warning('internetdata unavailable: '.$lookup->error->getMessage());
}
$result = $lookup?->result;
if ($result && ! $result->isRelay && ($result->isTor || $result->asn->type === 'hosting')) {
    abort(403, 'Please turn off your VPN or proxy to create an account.');
}
```

## Rails

`bundle add internetdata-rails`, have it look up the form's `POST` alone, and decide in the registrations controller:

```ruby
# config/application.rb
config.internetdata = {
  api_key: ENV["INTERNETDATA_API_KEY"],
  # This takes /signup and /en/signup. Put the app's own path here if it's another: Devise posts to /users.
  # Rails routes //signup to the same action, so squeeze the slashes before comparing.
  skip: ->(request) { !request.post? || !request.path.squeeze("/").match?(%r{\A(/[^/]+)?/signup}) },
}
```

```ruby
# config/initializers/forwarded_headers.rb
# Rack 3 reads Forwarded before X-Forwarded-For, and a proxy that writes only X-Forwarded-For (nginx) passes a
# caller's own Forwarded through. Drop this if your proxy writes Forwarded.
Rack::Request.forwarded_priority = [:x_forwarded] if Rack::Request.respond_to?(:forwarded_priority=)
```

```ruby
before_action :screen_signup, only: :create

def screen_signup
  lookup = InternetData::Rails.lookup(request)
  Rails.logger.warn("internetdata unavailable: #{lookup.error}") if lookup&.error
  Rails.logger.error("internetdata: #{request.path} isn't checked, since skip leaves it out") if lookup.nil?
  result = lookup&.result
  return if result.nil? || result.relay?
  return unless result.tor? || result.asn&.dig("type") == "hosting"

  render json: { error: "Please turn off your VPN or proxy to create an account." }, status: :forbidden
end
```

## What it doesn't do

It judges the address, not the person: a VPN user may be honest, and a fraudster on a home connection passes. A hosting network also carries cloud desktops and some company gateways that aren't marked as relays, so where the app's users work from those, flag such sign-ups for review rather than refuse them. It doesn't stop disposable email addresses or bots that sign up from clean addresses.
