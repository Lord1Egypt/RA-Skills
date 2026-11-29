# Twilio access policy

An access policy limits which endpoints Twilio connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/twilio#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Twilio: its 98 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create twilio --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Addresses.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Addresses/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Addresses/{id}/DependentPhoneNumbers.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Applications.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Applications/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AuthorizedConnectApps.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AuthorizedConnectApps/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/Local.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/Mobile.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/National.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/SharedCost.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/TollFree.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/AvailablePhoneNumbers/{id}/Voip.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Balance.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}/Events.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}/Notifications.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}/Notifications/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}/Recordings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Calls/{id}/Recordings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences/{id}/Participants.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences/{id}/Participants/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences/{id}/Recordings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Conferences/{id}/Recordings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/ConnectApps.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/ConnectApps/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/Local.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/Mobile.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/TollFree.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/{id}/AssignedAddOns.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/{id}/AssignedAddOns/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/{id}/AssignedAddOns/{id}/Extensions.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/IncomingPhoneNumbers/{id}/AssignedAddOns/{id}/Extensions/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Keys.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Keys/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Messages.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Messages/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Messages/{id}/Media.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Messages/{id}/Media/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Notifications.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Notifications/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/OutgoingCallerIds.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/OutgoingCallerIds/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Queues.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Queues/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Queues/{id}/Members.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Queues/{id}/Members/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/AddOnResults.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/AddOnResults/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/AddOnResults/{id}/Payloads.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/AddOnResults/{id}/Payloads/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/AddOnResults/{id}/Payloads/{id}/Data.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/Transcriptions.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Recordings/{id}/Transcriptions/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SigningKeys.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SigningKeys/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/CredentialLists.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/CredentialLists/**"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Calls/CredentialListMappings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Calls/CredentialListMappings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Calls/IpAccessControlListMappings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Calls/IpAccessControlListMappings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Registrations/CredentialListMappings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/Auth/Registrations/CredentialListMappings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/CredentialListMappings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/CredentialListMappings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/IpAccessControlListMappings.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/Domains/{id}/IpAccessControlListMappings/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/IpAccessControlLists.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/IpAccessControlLists/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/IpAccessControlLists/{id}/IpAddresses.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SIP/IpAccessControlLists/{id}/IpAddresses/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SMS/ShortCodes.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/SMS/ShortCodes/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Transcriptions.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Transcriptions/{id}"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/AllTime.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/Daily.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/LastMonth.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/Monthly.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/ThisMonth.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/Today.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/Yearly.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Records/Yesterday.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Triggers.json"},
    {"method": "GET", "path": "2010-04-01/Accounts/{id}/Usage/Triggers/{id}"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/twilio#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
