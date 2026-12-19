# Failure signatures

Read this at step 3, when you have an error and need to know which layer failed. Each entry gives the shape, what it proves, what it doesn't, and the check that tells them apart.

## Empty results

- Shape. A search, list or inventory call returns nothing, or a field reads null.
- Proves. This query, through this channel, with this credential, returned nothing.
- Doesn't prove. That the thing is absent. A narrow query, a scoped token, a locked store, a page still loading or a parser reading the wrong key all look the same.
- Check. Run the same call against a record you know exists. Fetch the exact resource by ID. Print the total count and compare it with the known size of the account. The evidence-led-diagnosis skill has the full routine in its reference on absence and empty results.

## 401 Unauthorized

- Shape. A request is refused as unauthenticated.
- Proves. This request lacked something the server wanted.
- Doesn't prove. That the password or key is wrong. Cookie-authenticated APIs often need an anti-forgery token (a nonce or CSRF header) as well as the cookie. Tokens also expire on a schedule, and some OAuth apps left in a testing mode expire their tokens after a few days.
- Check. Read the status code, the header names and the error message field for the reason. Have the script strip cookie and token values before anything is printed, so the agent never sees them. Repeat the call the way a browser does, inside one script that signs in with the stored credential, takes the anti-forgery token from the admin page and sends it with the cookie. Print only whether the token was found and the status that came back, never the token or cookie itself. Refresh the grant and record the provider's own error.

## 403 Forbidden

- Shape. Authenticated, then refused.
- Proves. Something refused this request.
- Doesn't prove. That the account lacks the right. A firewall or security module in front of one path, a rate limit or a country block can all return 403.
- Check. Load sibling pages or endpoints with the same session. Read the account's own role or capabilities endpoint. One path refused while its siblings load is a filter. Everything refused is a permission or credential problem.

## Identity works, action fails

- Shape. A "who am I" call succeeds, the write fails.
- Proves. The credential is valid.
- Doesn't prove. Anything about the target. Identity calls need the least permission of any call.
- Check. Read the target's permission fields (for a shared file, whether this identity can edit). Report read access and edit capability as separate facts. If you proved edit capability without writing anything, say that in the report. Claiming a write test that never ran is a false report.

## Expired or revoked grant

- Shape. A refresh fails with an "invalid grant" style error.
- Proves. This stored grant no longer works.
- Doesn't prove. That the account was deleted or that access is gone. Another approved grant for the same account may sit in another agent's store or another file.
- Check. Look for other approved grants for that account before preparing a new consent flow. Check them by name, account and expiry only, never opening or printing the token values. A grant that fits is used by the script that needs it. Read each store as the user that owns it, because an unreadable folder looks like an empty one.

## Locked credential store

- Shape. The password manager or vault returns nothing or asks for its master password.
- Proves. This process can't read the store right now.
- Doesn't prove. That the secret doesn't exist, or that only a person can open the store.
- Check. Use the supported way for this process to open the store. A store opened in one shell or session is often still closed to another process. Then search by more than one name.

## Rate limit or lockout

- Shape. 429, "too many attempts", a temporary ban.
- Proves. The service is throttling this identity or address.
- Doesn't prove. A platform limit you can't work within. Your own retries may have caused it.
- Check. Reconstruct your own call history before blaming the service. Stop retrying metered actions (sign-in codes, login attempts), because each retry can extend the lock.

## Connection refused or name not found

- Shape. The host doesn't answer.
- Proves. Nothing answered at the address you used.
- Doesn't prove. That the service is down or retired. The address may be a guess, an old name or the wrong network.
- Check. Take the address from configuration. Confirm which machine runs the service today. A retired host name says nothing about an application that moved.

## Tool refuses or returns an error object

- Shape. A wrapper, connector or MCP tool errors or returns an empty success.
- Proves. That tool can't do it in its current form.
- Doesn't prove. That the underlying system can't. Wrappers often skip shared drives, archived items, pagination or less common endpoints.
- Check. Call the underlying API directly with the same approved credential.

## Approval or policy text

- Shape. A rule seems to forbid the step.
- Proves. Only what the rule's words cover.
- Doesn't prove. That this action is covered, or that the owner wrote it.
- Check. Quote the rule and its source. Compare the rule's action with yours word for word. Separate owner requirements, rules an agent wrote for itself and real tool or security boundaries.
