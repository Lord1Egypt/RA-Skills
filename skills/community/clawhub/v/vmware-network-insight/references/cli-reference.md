# CLI reference

All output is JSON except help/version. Remote commands share names, Policy and
audit with their MCP twins. Errors exit nonzero without raw remote exception text.
`doctor` is local-only; it shows aliases, token presence and TLS settings, never
tokens. There is no credential-fetch or generic HTTP command.

```sh
vmware-network-insight version
vmware-network-insight doctor
vmware-network-insight api-version -t lab
vmware-network-insight search 'VM' -t lab --limit 50 --start-time 1700000000 --end-time 1700003600
vmware-network-insight flow list -t lab --limit 50
vmware-network-insight flow get '1000:104:123' -t lab
vmware-network-insight application list -t lab
vmware-network-insight application get '1000:562:123' -t lab
vmware-network-insight application flows '1000:562:123' -t lab --limit 50 --offset 0
vmware-network-insight problem list -t lab --event-status open
vmware-network-insight problem get '1000:352:123' -t lab
vmware-network-insight mcp --expose read
```

Examples use synthetic IDs/windows. Discover real IDs first. Listing continuation
uses --cursor with the previous next_cursor, same target/filters/window. Stop at
null. Application flow summary instead uses --offset from next_offset; see the
refetch caveat in the contract. Default time window is last hour; explicit paired
--start-time/--end-time accepts epoch seconds, not milliseconds.

Opt-in authenticated HTTPS reuses family flags: --transport https --host --port
--cert --key --public-name --token-file. These are host/server configuration, not
tool arguments; see the installed vmware-policy transport documentation. Neither
this CLI nor the MCP tool accepts an arbitrary network endpoint.
