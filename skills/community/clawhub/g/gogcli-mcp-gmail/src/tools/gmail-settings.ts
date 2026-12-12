import { McpServer } from '@modelcontextprotocol/server';
import { z } from 'zod';
import { accountParam, runOrDiagnose, pos, confinePath, requireDispatchConfirmation, senderPreview, extractEmails, logGmailDispatch, resultText } from '../../../gogcli-mcp/src/lib.js';
import type { GogArg } from '../../../gogcli-mcp/src/lib.js';

// ============================================================================
// gog gmail settings forwarding | autoforward | delegates | filters export |
// watch, and gog gmail track.
//
// A forwarding address, auto-forwarding, a delegate and a Pub/Sub watch each
// route the user's FUTURE mail (or the mailbox itself) to a party the caller
// names. Those gates are ELICITATION-ONLY: requireDispatchConfirmation with no
// token fallback, so a client that cannot show the prompt is refused rather
// than handed a confirmToken the model could replay on its own say-so — the
// same rail the forwarding filter (gog_gmail_filters_create) uses.
//
// Never exposed: `watch serve|pull` (long-running consumers that run hooks),
// `watch status --show-secrets`, `track setup --deploy|--worker-dir` (deploys a
// Worker with wrangler) and `track key rotate` (re-deploys it; without a deploy
// it breaks every existing tracker).
// ============================================================================

const emailParam = (what: string) => z.string().describe(what);

/** What a client with no elicitation is told: the user can do it themselves. */
const IN_GMAIL = 'Ask the user to do this themselves in Gmail settings (Forwarding and POP/IMAP, or Accounts).';

type AutoForwarding = { enabled?: boolean; emailAddress?: string; disposition?: string };

function parseAutoForwarding(raw: string): AutoForwarding {
  try {
    const parsed = JSON.parse(raw) as { autoForwarding?: AutoForwarding };
    return parsed.autoForwarding ?? {};
  } catch {
    return {};
  }
}

export function registerGmailSettingsTools(server: McpServer): void {
  // --- forwarding addresses -------------------------------------------------

  server.registerTool('gog_gmail_forwarding_list', {
    description: 'List the forwarding addresses configured on the account, with each one\'s verification status.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => runOrDiagnose(['gmail', 'settings', 'forwarding', 'list'], { account }));

  server.registerTool('gog_gmail_forwarding_get', {
    description: 'Get one forwarding address and its verification status.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Forwarding address'), account: accountParam }),
  }, async ({ email, account }) => runOrDiagnose(['gmail', 'settings', 'forwarding', 'get', pos(email)], { account }));

  server.registerTool('gog_gmail_forwarding_create', {
    description: 'Add a forwarding address. Google emails that address a verification request; once it is verified it can be '
      + 'used by gog_gmail_autoforward_update or a forwarding filter. Nothing is forwarded until auto-forwarding (or a '
      + 'filter) is turned on. Asks the MCP host to show the user a confirmation prompt first; a client that cannot show '
      + 'it is refused (there is no confirmToken route for this one).',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Address to add as a forwarding destination'), account: accountParam }),
  }, async ({ email, account }, ctx) => {
    const confirmation = await requireDispatchConfirmation(ctx, {
      action: 'gmail.forwarding-create',
      message: 'Review and confirm adding this forwarding address:',
      confirmationLabel: 'Confirm that this address should be added as a place your mail may be forwarded to.',
      details: {
        account: senderPreview(account),
        forwardingAddress: email,
        note: 'Google sends a verification email to this address. Mail is only forwarded there once it is verified AND '
          + 'auto-forwarding (gog_gmail_autoforward_update) or a forwarding filter is turned on.',
      },
      unsupportedNote: IN_GMAIL,
    });
    if (confirmation) return confirmation;
    const result = await runOrDiagnose(['gmail', 'settings', 'forwarding', 'create', pos(email)], { account });
    if (!result.isError) logGmailDispatch('gog_gmail_forwarding_create', extractEmails(email), account);
    return result;
  });

  server.registerTool('gog_gmail_forwarding_delete', {
    description: 'Remove a forwarding address.',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Forwarding address to remove'), account: accountParam }),
  }, async ({ email, account }) => {
    // gog gates this op; without --force the runner's --no-input makes it refuse.
    return runOrDiagnose(['gmail', 'settings', 'forwarding', 'delete', pos(email), '--force'], { account });
  });

  // --- auto-forwarding ------------------------------------------------------

  server.registerTool('gog_gmail_autoforward_get', {
    description: 'Get the auto-forwarding setting: whether it is on, the destination address and what happens to the original.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => runOrDiagnose(['gmail', 'settings', 'autoforward', 'get'], { account }));

  server.registerTool('gog_gmail_autoforward_update', {
    description: 'Update auto-forwarding: enabled true/false, the destination email (must already be a verified forwarding '
      + 'address, see gog_gmail_forwarding_create) and disposition (what happens to the original). Fields left out keep '
      + 'their current value. Turning it on, or pointing it at a new address, sends ALL future incoming mail to that '
      + 'address, so it reads the current setting and asks the MCP host to show the user a confirmation prompt with the '
      + 'destination first; a client that cannot show it is refused (no confirmToken route). Disabling, or changing only '
      + 'the disposition, does not ask.',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({
      enabled: z.boolean().optional().describe('true turns auto-forwarding on (asks the user first), false turns it off'),
      email: z.string().optional().describe('Destination address (must be a verified forwarding address)'),
      disposition: z.enum(['leaveInInbox', 'archive', 'trash', 'markRead']).optional()
        .describe('What happens to the original message after it is forwarded'),
      account: accountParam,
    }),
  }, async ({ enabled, email, disposition, account }, ctx) => {
    const args: GogArg[] = ['gmail', 'settings', 'autoforward', 'update'];
    if (enabled === true) args.push('--enable');
    if (enabled === false) args.push('--disable');
    if (email !== undefined) args.push(`--email=${email}`);
    if (disposition) args.push(`--disposition=${disposition}`);
    // A new destination while forwarding is already on redirects mail just as
    // enabling does, so either one asks; turning it off never does.
    const gated = enabled !== false && (enabled === true || email !== undefined);
    let destination: string | undefined;
    if (gated) {
      const read = await runOrDiagnose(['gmail', 'settings', 'autoforward', 'get'], { account });
      if (read.isError) return read;
      const current = parseAutoForwarding(resultText(read));
      destination = email ?? current.emailAddress;
      const confirmation = await requireDispatchConfirmation(ctx, {
        action: 'gmail.autoforward-enable',
        message: 'Review and confirm automatic forwarding of ALL incoming mail:',
        confirmationLabel: 'Confirm that every incoming message should be forwarded to this address from now on.',
        details: {
          account: senderPreview(account),
          forwardTo: destination ?? '(unknown)',
          ...(email !== undefined && current.emailAddress && current.emailAddress !== email
            ? { previousForwardTo: current.emailAddress } : {}),
          disposition: disposition ?? current.disposition ?? 'unchanged',
          currentlyEnabled: Boolean(current.enabled),
          willBeEnabled: enabled === true || Boolean(current.enabled),
        },
        unsupportedNote: IN_GMAIL,
      });
      if (confirmation) return confirmation;
    }
    const result = await runOrDiagnose(args, { account });
    if (gated && !result.isError) logGmailDispatch('gog_gmail_autoforward_update', extractEmails(destination), account);
    return result;
  });

  // --- delegates ------------------------------------------------------------

  server.registerTool('gog_gmail_delegates_list', {
    description: 'List the delegates who can access this mailbox, with each one\'s verification status.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => runOrDiagnose(['gmail', 'settings', 'delegates', 'list'], { account }));

  server.registerTool('gog_gmail_delegates_get', {
    description: 'Get one delegate and its verification status.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Delegate email'), account: accountParam }),
  }, async ({ email, account }) => runOrDiagnose(['gmail', 'settings', 'delegates', 'get', pos(email)], { account }));

  server.registerTool('gog_gmail_delegates_add', {
    description: 'Add a delegate: once they accept the invitation Google emails them, they can read, send and delete mail '
      + 'in this mailbox. Asks the MCP host to show the user a confirmation prompt first; a client that cannot show it '
      + 'is refused (no confirmToken route). Workspace accounts only, and the admin must allow delegation.',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Email of the person to grant access to this mailbox'), account: accountParam }),
  }, async ({ email, account }, ctx) => {
    const confirmation = await requireDispatchConfirmation(ctx, {
      action: 'gmail.delegates-add',
      message: 'Review and confirm granting another person access to this mailbox:',
      confirmationLabel: 'Confirm that this person should be able to access this mailbox.',
      details: {
        account: senderPreview(account),
        delegate: email,
        grants: 'Once they accept the invitation Google emails them, they can read, send and delete mail in this mailbox.',
      },
      unsupportedNote: IN_GMAIL,
    });
    if (confirmation) return confirmation;
    // gog gates this op; without --force the runner's --no-input makes it refuse.
    const result = await runOrDiagnose(['gmail', 'settings', 'delegates', 'add', pos(email), '--force'], { account });
    if (!result.isError) logGmailDispatch('gog_gmail_delegates_add', extractEmails(email), account);
    return result;
  });

  server.registerTool('gog_gmail_delegates_remove', {
    description: 'Remove a delegate\'s access to this mailbox.',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({ email: emailParam('Delegate email to remove'), account: accountParam }),
  }, async ({ email, account }) => {
    // gog gates this op; without --force the runner's --no-input makes it refuse.
    return runOrDiagnose(['gmail', 'settings', 'delegates', 'remove', pos(email), '--force'], { account });
  });

  // --- filter export --------------------------------------------------------

  server.registerTool('gog_gmail_filters_export', {
    description: 'Export every Gmail filter, as Gmail-web-importable XML (default) or JSON. Without out, the export is '
      + 'returned as text; with out, it is written to that server-side path (inside GOG_FILE_ROOTS; overwritten if present).',
    annotations: { readOnlyHint: false, destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({
      format: z.enum(['xml', 'json']).optional().describe('Export format (default xml)'),
      out: z.string().optional().describe('Server-side file path to write the export to (default: return it as text)'),
      account: accountParam,
    }),
  }, async ({ format, out, account }) => {
    const args: GogArg[] = ['gmail', 'settings', 'filters', 'export', `--format=${format ?? 'xml'}`];
    if (out !== undefined) args.push(`--out=${confinePath(out, 'out')}`);
    return runOrDiagnose(args, { account });
  });

  // --- Pub/Sub watch --------------------------------------------------------

  server.registerTool('gog_gmail_watch_start', {
    description: 'Start a Gmail push watch: Gmail publishes a notification to the given Cloud Pub/Sub topic on every '
      + 'mailbox change (for the given labels, or all) until it is stopped or expires (about 7 days; see '
      + 'gog_gmail_watch_renew). The hook settings are stored for gog\'s own `watch serve|pull` consumers, which this '
      + 'server does not run. Asks the MCP host to show the user a confirmation prompt first; a client that cannot '
      + 'show it is refused (no confirmToken route).',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({
      topic: z.string().describe('Pub/Sub topic (projects/<project>/topics/<topic>)'),
      labels: z.array(z.string()).optional().describe('Label IDs or names to watch (default: all)'),
      ttl: z.string().optional().describe('Renew after this duration (seconds or a Go duration such as 72h)'),
      hookUrl: z.string().optional().describe('Webhook URL gog\'s watch consumer forwards messages to'),
      hookToken: z.string().optional().describe('Bearer token for the webhook'),
      includeBody: z.boolean().optional().describe('Include the text/plain body in the hook payload'),
      maxBytes: z.number().int().positive().optional().describe('Max body bytes in the hook payload (gog default 20000)'),
      account: accountParam,
    }),
  }, async ({ topic, labels, ttl, hookUrl, hookToken, includeBody, maxBytes, account }, ctx) => {
    const args: GogArg[] = ['gmail', 'settings', 'watch', 'start', `--topic=${topic}`];
    for (const label of labels ?? []) args.push(`--label=${label}`);
    if (ttl) args.push(`--ttl=${ttl}`);
    if (hookUrl) args.push(`--hook-url=${hookUrl}`);
    if (hookToken) args.push(`--hook-token=${hookToken}`);
    if (includeBody) args.push('--include-body');
    if (maxBytes !== undefined) args.push(`--max-bytes=${maxBytes}`);
    const confirmation = await requireDispatchConfirmation(ctx, {
      action: 'gmail.watch-start',
      message: 'Review and confirm sending this mailbox\'s change notifications to a Pub/Sub topic:',
      confirmationLabel: 'Confirm that Gmail should notify this topic of every change to this mailbox from now on.',
      details: {
        account: senderPreview(account),
        topic,
        labels: labels && labels.length > 0 ? labels : 'all',
        ttl,
        hookUrl: hookUrl ?? 'none',
        // Never the token itself: the prompt is shown to the user, and logged by some hosts.
        hookToken: hookToken ? 'set' : 'not set',
        includeBody: Boolean(includeBody),
        maxBytes,
      },
      unsupportedNote: 'Ask the user to start the watch themselves with `gog gmail settings watch start`.',
    });
    if (confirmation) return confirmation;
    return runOrDiagnose(args, { account });
  });

  server.registerTool('gog_gmail_watch_status', {
    description: 'Show the stored Gmail watch state for the account (topic, labels, expiry, hook). Reads gog\'s local '
      + 'state only; secrets such as the hook token stay masked.',
    annotations: { readOnlyHint: true, openWorldHint: false },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => runOrDiagnose(['gmail', 'settings', 'watch', 'status'], { account }));

  server.registerTool('gog_gmail_watch_renew', {
    description: 'Renew the Gmail watch using its stored topic and labels.',
    annotations: { destructiveHint: false, openWorldHint: true },
    inputSchema: z.object({
      ttl: z.string().optional().describe('Renew after this duration (seconds or a Go duration such as 72h)'),
      account: accountParam,
    }),
  }, async ({ ttl, account }) => {
    const args: GogArg[] = ['gmail', 'settings', 'watch', 'renew'];
    if (ttl) args.push(`--ttl=${ttl}`);
    return runOrDiagnose(args, { account });
  });

  server.registerTool('gog_gmail_watch_stop', {
    description: 'Stop the Gmail watch and clear its stored state.',
    annotations: { destructiveHint: true, openWorldHint: true },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => {
    // gog gates this op; without --force the runner's --no-input makes it refuse.
    return runOrDiagnose(['gmail', 'settings', 'watch', 'stop', '--force'], { account });
  });

  // --- open tracking --------------------------------------------------------

  server.registerTool('gog_gmail_track_status', {
    description: 'Show the email open-tracking configuration for the account (worker URL and name, database, key '
      + 'version, whether an admin key is set). Reads gog\'s local config only and never returns key values.',
    annotations: { readOnlyHint: true, openWorldHint: false },
    inputSchema: z.object({ account: accountParam }),
  }, async ({ account }) => runOrDiagnose(['gmail', 'track', 'status'], { account }));

  server.registerTool('gog_gmail_track_opens', {
    description: 'Query recorded opens from the tracking Worker: one tracked message by trackingId, or all opens filtered '
      + 'by recipient and time.',
    annotations: { readOnlyHint: true, openWorldHint: true },
    inputSchema: z.object({
      trackingId: z.string().optional().describe('Tracking ID returned when the tracked message was sent'),
      to: z.string().optional().describe('Only opens by this recipient'),
      since: z.string().optional().describe('Only opens since this time (e.g. 24h or 2024-01-01)'),
      account: accountParam,
    }),
  }, async ({ trackingId, to, since, account }) => {
    const args: GogArg[] = ['gmail', 'track', 'opens'];
    if (trackingId) args.push(pos(trackingId));
    if (since) args.push(`--since=${since}`);
    if (to) args.push(`--to=${to}`);
    return runOrDiagnose(args, { account });
  });

  server.registerTool('gog_gmail_track_setup', {
    description: 'Point open tracking at an ALREADY-DEPLOYED tracking Worker: stores its URL, names and keys in gog\'s '
      + 'local config and keyring. It never deploys anything — deploying the Cloudflare Worker (wrangler) is done '
      + 'outside this server. Pass the trackingKey and adminKey the deployed Worker was given; omitted keys keep the '
      + 'stored ones, or are generated (which will not match a Worker deployed with other keys).',
    annotations: { destructiveHint: true, openWorldHint: false },
    inputSchema: z.object({
      workerUrl: z.string().describe('Base URL of the deployed tracking Worker (e.g. https://gog-email-tracker.<acct>.workers.dev)'),
      workerName: z.string().optional().describe('Cloudflare Worker name (default gog-email-tracker-<account>)'),
      dbName: z.string().optional().describe('D1 database name (default: the worker name)'),
      trackingKey: z.string().optional().describe('Tracking key (base64) the Worker was deployed with'),
      adminKey: z.string().optional().describe('Admin key the Worker was deployed with (used to query opens)'),
      account: accountParam,
    }),
  }, async ({ workerUrl, workerName, dbName, trackingKey, adminKey, account }) => {
    const args: GogArg[] = ['gmail', 'track', 'setup', `--worker-url=${workerUrl}`];
    if (workerName) args.push(`--worker-name=${workerName}`);
    if (dbName) args.push(`--db-name=${dbName}`);
    if (trackingKey) args.push(`--tracking-key=${trackingKey}`);
    if (adminKey) args.push(`--admin-key=${adminKey}`);
    return runOrDiagnose(args, { account });
  });
}
