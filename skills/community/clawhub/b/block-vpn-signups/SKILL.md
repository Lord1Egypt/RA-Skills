---
name: block-vpn-signups
description: Adds a VPNDetection check to an app's sign-up that refuses accounts from VPNs and Tor nodes (and from residential proxies and hosting networks, on a paid plan that answers them), using the official package for Next.js, Express, Better Auth, Django, Laravel or Rails. Use when someone wants to block VPN or proxy sign-ups, stop fake or duplicate accounts, or add an IP check to a registration form.
---

# Block VPN and proxy sign-ups

Check the visitor's address only where an account is created, never on every page. Each block below decides in the app's own code, in this order:

- **No answer lets the sign-up through**, and the log says why, since an outage of ours should not stop anyone registering. The package waits at most 2.5 seconds for an answer and doesn't try twice.
- **A privacy relay (`is_relay`) gets through before any other flag is read.** iPhone users browse through iCloud Private Relay and people at work through their company's gateway, so refusing relays turns ordinary people away.
- **A Tor node or a VPN (`is_tor`, `is_vpn`) is refused**, with a sentence that says what to do about it.

Keep that order whatever you add: most relay addresses are flagged `is_hosting` too, and some carry a proxy or a VPN flag. The package's own block condition can't keep it, because it ignores `false`: `{ isHosting: true, isRelay: false }` still refuses people on a relay.

1. Find the handler that creates the account (a form action, a `POST` route, an auth library's sign-up endpoint) and the framework, then add the matching block.
2. Read the key from `VPNDETECTION_API_KEY`. A free key, with no card, answers all three flags: https://app.vpndetection.io/auth/signup. Set it wherever the app runs, because an app without a key still starts and lets VPNs in unnoticed.
3. Work out where the visitor's address comes from before you trust it. Behind a proxy or a CDN every connection comes from that proxy, so set the framework's trusted-proxy option, or read the header the edge overwrites (`CF-Connecting-IP` on Cloudflare) where no request can go around that edge. Never take the left-most `X-Forwarded-For` entry unless your edge overwrites the header, since the visitor wrote it. Each framework's setting is at https://docs.vpndetection.io/get-started/visitor-address.mdx.
4. On a paid plan, offer to refuse residential proxies and servers as well. Add them inside the parentheses that hold `isTor` and `isVpn`, so that a relay still gets through first: `|| (result.isResproxy && !result.isCarrier) || result.isHosting`. The names are `is_resproxy`, `is_carrier` and `is_hosting` in Next.js and Python, and `resproxy?`, `carrier?` and `hosting?` in Ruby. `isCarrier` spares phone networks, where one phone in a proxy pool flags an address that thousands of people share. Not every plan answers all three (https://docs.vpndetection.io/get-started/plans-and-fields.mdx), and a field that is missing never matches, so look one address up with the user's key first.
5. Test the rule. A request from your own machine has a private address, which no flag matches, so send one in the header the block reads: `X-Forwarded-For`, or `X-Real-IP` for Better Auth. `185.220.101.1` is a Tor node and must be refused. `172.224.236.25` is iCloud Private Relay and `130.237.28.40` a university, and both must get through. On Next.js, send the Tor node again with a clean answer in an `x-vpndetection` header of your own: it must still be refused. Then send it with a wrong key: it must get through, and the log must say why.
6. Tell the user what a refused visitor sees, and offer the softer answers: an email code before the account opens, which honest people on a VPN will type, or a note on the account for someone to review. Tell them about the quota as well. Each lookup counts against their organization's, and past it the API refuses lookups until the quota resets or, on a paid plan, they turn on overage. Every sign-up gets through unchecked until then, so suggest a usage alert in the console, under **API** > **Settings**.

## Next.js

`npm install vpndetection-next`, then run the proxy on every page but look up the sign-up's `POST` alone (`proxy.ts` on Next 16, `middleware.ts` exporting `middleware` on 15), and refuse in the server action:

```ts
// proxy.ts
import { createProxy, xffIpSelector } from 'vpndetection-next';

// Every path a sign-up can be posted to. This takes /signup, /signup/ and /en/signup.
const signUpPaths = /\/signup\/?$/;

export const proxy = createProxy({
    apiKey: process.env.VPNDETECTION_API_KEY,
    // The right-most X-Forwarded-For entry, the address the one proxy in front of you saw (Vercel, or nginx with
    // $proxy_add_x_forwarded_for). The left-most is whatever the visitor sent. On Cloudflare:
    // headerIpSelector('CF-Connecting-IP').
    ipSelector: xffIpSelector({ depth: 1 }),
    // A page view costs no lookup, and neither does any other form. Next marks an action that was posted to a page
    // without it and sent on by the server, whose address would then be the one looked up.
    skip: (request) => request.method !== 'POST' || !signUpPaths.test(request.nextUrl.pathname)
        || request.headers.has('x-action-forwarded'),
});
// The proxy deletes an x-vpndetection header that the visitor sent, so leave no page out. '/' is there for a basePath.
export const config = { matcher: ['/', '/((?!_next/static/).*)'] };
```

```ts
// in the sign-up server action
import { headers } from 'next/headers';
import { readLookup } from 'vpndetection-next';

const lookup = readLookup(await headers());
if (!lookup) {
    // `skip` left this path out. A lookup that failed is still here, with its error.
    return { error: 'Please sign up on the sign-up page.' };
}
// The answer as the API serves it, in snake_case. Missing when the lookup failed.
const result = lookup.result;
if (!result) {
    console.error('sign-up let through unchecked:', lookup.error ?? 'the lookup failed');
} else if (!result.is_relay && (result.is_tor || result.is_vpn)) {
    return { error: 'Please turn off your VPN or proxy to create an account.' };
}
```

- **List every path in `signUpPaths`.** A server action posts to the page its form is on, and Next also runs it for a `POST` to any other page. That's what `if (!lookup)` is for: a path you miss refuses everybody, which you see the first time you try it, where it would otherwise let a VPN in unseen.
- **A form that calls a Route Handler with `fetch`** posts to that handler, so add its path, `/api/register` say, or the one the browser asks for where a rewrite leads there. Put the same check at the top of the handler and answer with `NextResponse.json({ error: '...' }, { status: 403 })`.
- **If the app has a proxy already**, keep it and give it the `matcher` above, moving the paths its old `matcher` matched into a condition inside the proxy so its existing logic runs only there. `createGuard` takes the same options: call `const lookup = await guard(request)` first, return `guard.forward(request, lookup)` straight away for every other path, and return `guard.forward(request, lookup)` (with any cookies set on that) wherever the proxy lets a request through. A bare `NextResponse.next()` or `NextResponse.rewrite(url)` passes on an answer that the visitor forged, on any page. Where a rewrite is needed, give it `{ request: { headers } }`, a copy of the request's headers without `x-vpndetection`.
- **A library that builds the response itself**, as one for languages does, leaves the answer out, and every sign-up is refused. Post the form to a Route Handler, return `guard.forward` for its path, and hand the library `new NextRequest(request, { headers })` with that header taken out.
- **Next cuts a request body at 10 MB on every page a proxy runs on.** An app that takes larger uploads raises `experimental.proxyClientMaxBodySize`, or `middlewareClientMaxBodySize` on 15.

## Express

`npm install vpndetection-express`, and put the lookup and the decision on the sign-up route alone:

```js
import { vpndetection } from 'vpndetection-express';

// The proxy in front of you, if any: 'loopback' is one on this machine. For a load balancer, name the subnet it's in
// ('10.0.0.0/8'), or every visitor has its address and gets through.
app.set('trust proxy', 'loopback');

const lookUpVisitor = vpndetection({ apiKey: process.env.VPNDETECTION_API_KEY });

function refuseVpn(req, res, next) {
    const result = req.vpndetection?.result; // missing when the lookup failed
    if (!result) {
        console.error('sign-up let through unchecked:', req.vpndetection?.error?.message);
    } else if (!result.isRelay && (result.isTor || result.isVpn)) {
        return res.status(403).json({ error: 'Please turn off your VPN or proxy to create an account.' });
    }
    next();
}

app.post('/signup', lookUpVisitor, refuseVpn, signup);
```

## Better Auth

`npm install vpndetection-better-auth`, and add its plugin, which looks up the visitor behind each email sign-up before the account is created:

```ts
import { betterAuth } from 'better-auth';
import { APIError } from 'better-auth/api';
import { vpndetection } from 'vpndetection-better-auth';

export const auth = betterAuth({
    advanced: {
        // The one header your own edge writes: x-real-ip from an nginx you run, cf-connecting-ip on Cloudflare.
        ipAddress: { ipAddressHeaders: ['x-real-ip'] },
    },
    plugins: [
        vpndetection({
            apiKey: process.env.VPNDETECTION_API_KEY,
            // Throwing an APIError here refuses the sign-up. `result` is missing when the lookup failed.
            onLookup: ({ result }) => {
                if (result && !result.isRelay && (result.isTor || result.isVpn)) {
                    throw new APIError('FORBIDDEN', {
                        message: 'Please turn off your VPN or proxy to create an account.',
                    });
                }
            },
        }),
    ],
});
```

With no `ipAddressHeaders`, Better Auth reads `X-Forwarded-For`, and the plugin checks its right-most entry. A failed lookup is logged through Better Auth's logger. An account made through a social provider is checked only with `paths: ['/sign-up/email', '/sign-in/social']`, which refuses existing users on a VPN as well. Magic links and emailed codes make an account at the first sign-in too, so add their endpoints to `paths` where the app has them, or tell the user that those sign-ups go unchecked.

## Django

`pip install vpndetection-django`, add `"vpndetection_django.VPNDetectionMiddleware"` to `MIDDLEWARE`, and skip every request but the sign-up form's `POST`:

```python
# settings.py
import os
import re

from vpndetection_django import xff_ip_selector

VPNDETECTION = {
    "api_key": os.environ.get("VPNDETECTION_API_KEY"),
    # Django reads no forwarded header. 1 is the address the one proxy in front of you saw. Leave this out with
    # nothing in front, and on Cloudflare use header_ip_selector("CF-Connecting-IP").
    "ip_selector": xff_ip_selector(1),
    # This takes /signup, /signup/ and /en/accounts/signup, and no other path, such as /signups or /signup/<token>,
    # whose sign-ups would all be refused. Read the app's routes and name each path a sign-up is posted to.
    "skip": lambda request: request.method != "POST" or not re.fullmatch(r"(/[^/]+)*/signup/?", request.path),
}
```

Then refuse in the view, before it creates the account:

```python
import logging

from django.http import JsonResponse
from vpndetection_django import lookup

logger = logging.getLogger(__name__)


def signup(request):
    if request.method == "POST":
        refused = why_refuse(request)
        if refused:
            return JsonResponse({"error": refused}, status=403)
    ...


def why_refuse(request):
    """What to tell a visitor who is turned away, or None to let them sign up."""
    found = lookup(request)
    if found is None:  # `skip` left this path out. A lookup that failed is still here, with its error.
        logger.error("sign-up refused, no lookup was made for %s: change skip to take it", request.path)
        return "Please sign up on the sign-up page."
    result = found.result  # None when the lookup failed
    if result is None:
        logger.error("sign-up let through unchecked: %s", found.error)
    elif not result.is_relay and (result.is_tor or result.is_vpn):
        return "Please turn off your VPN or proxy to create an account."
    return None
```

A class-based view does the same at the top of its `post`, and so does an `async` view, since `why_refuse` waits for nothing. Have `skip` take every path the sign-up is posted to: one it misses refuses everybody, which the first try shows, where it would otherwise let a VPN in.

## Laravel

`composer require vpndetection/laravel`, set `VPNDETECTION_API_KEY` in `.env`, and put the middleware on the registration route alone, not in `bootstrap/app.php`, where it would look up every page view:

```php
use VPNDetection\Laravel\VPNDetectionMiddleware;

Route::post('register', [RegisteredUserController::class, 'store'])
    ->middleware(VPNDetectionMiddleware::class);
```

It looks up `$request->ip()`. Behind a proxy, name that proxy in `bootstrap/app.php`: `$middleware->trustProxies(at: '127.0.0.1')` for an nginx on the same machine. Then refuse at the top of the controller's `store()`:

```php
use Illuminate\Support\Facades\Log;
use VPNDetection\Laravel\VPNDetectionMiddleware;

$lookup = VPNDetectionMiddleware::lookup($request);
$result = $lookup?->result; // null when the lookup failed
if (! $result) {
    Log::error('Sign-up let through unchecked: '.($lookup?->error?->getMessage() ?? 'no lookup was made'));
} elseif (! $result->isRelay && ($result->isTor || $result->isVpn)) {
    abort(403, 'Please turn off your VPN or proxy to create an account.');
}
```

## Rails

`bundle add vpndetection-rails`, and skip every request but the sign-up form's `POST`:

```ruby
# config/application.rb
config.vpndetection = {
  api_key: ENV["VPNDETECTION_API_KEY"],
  # This takes /signup, /signup/ and /en/accounts/signup (and .json if the app uses format suffixes). Name the
  # app's own path if it's another: for Devise, anchor `/users(?:\.[a-z]+)?/?\z` so `/users/sign_in` stays skipped.
  # A sign-up posted to a path this doesn't take, such as /signups, is refused, so read the app's routes.
  # Rails routes //signup to the same action, so squeeze the slashes before comparing.
  skip: ->(request) { !request.post? || !request.path.squeeze("/").match?(%r{\A(/[^/]+)*/signup(?:\.[a-z]+)?/?\z}) },
}
```

```ruby
# config/initializers/forwarded_headers.rb
# Rack 3 reads Forwarded before X-Forwarded-For, and a proxy that writes only X-Forwarded-For (nginx) passes a
# visitor's own Forwarded through. Drop this if your proxy writes Forwarded.
Rack::Request.forwarded_priority = [:x_forwarded] if Rack::Request.respond_to?(:forwarded_priority=)
```

Then refuse in the registrations controller:

```ruby
before_action :refuse_vpn, only: :create

def refuse_vpn
  return if Rails.application.config.vpndetection[:enabled] == false # the middleware is off, as in tests

  lookup = VPNDetection::Rails.lookup(request)
  if lookup.nil? # `skip` left this path out. A lookup that failed is still here, with its error.
    Rails.logger.error("Sign-up refused, no lookup was made for #{request.path}: change skip to take it")
    return render(json: { error: "Please sign up on the sign-up page." }, status: :forbidden)
  end
  result = lookup.result # nil when the lookup failed
  if result.nil?
    Rails.logger.error("Sign-up let through unchecked: #{lookup.error}")
  elsif !result.relay? && (result.tor? || result.vpn?)
    render json: { error: "Please turn off your VPN or proxy to create an account." }, status: :forbidden
  end
end
```

## What it doesn't do

It judges an address and never the person behind it. A visitor on a VPN may be honest, and someone opening their tenth account from a home connection passes. It doesn't stop disposable email addresses, or bots that sign up from an address nothing flags.
