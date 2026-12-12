/**
 * CLI argument parsing and validation utilities.
 *
 * Extracted from auto-respawn.ts so they can be tested independently.
 */

export const COMMANDS_WITH_SUBCOMMANDS = new Set(['wallet'])

/** Exit status of a gated command (a token transfer or remark) run without --confirm. Nothing was signed or sent. */
export const UNCONFIRMED_EXIT_CODE = 2

/**
 * Flags that take a value. Any other flag given without one reads as "true",
 * so a missing value here would otherwise be used as the text "true", for
 * example as remark data or a wallet passphrase.
 */
export const VALUE_FLAGS = new Set([
  'address',
  'amount',
  'cid',
  'data',
  'from',
  'mnemonic',
  'name',
  'network',
  'passphrase',
  'to',
])

export function parseArgs(argv: string[]): {
  command: string
  subcommand?: string
  flags: Record<string, string>
  positional: string[]
} {
  const args = argv.slice(2)
  const command = args[0] || ''
  const hasSubcommand = COMMANDS_WITH_SUBCOMMANDS.has(command)
  const subcommand = hasSubcommand && args[1] && !args[1].startsWith('--') ? args[1] : undefined
  const flags: Record<string, string> = {}
  const positional: string[] = []

  let i = subcommand ? 2 : 1
  while (i < args.length) {
    if (args[i].startsWith('--')) {
      const key = args[i].slice(2)
      const next = args[i + 1]
      if (next && !next.startsWith('--')) {
        flags[key] = next
        i += 2
      } else if (VALUE_FLAGS.has(key)) {
        throw new Error(`--${key} needs a value. A value cannot be empty or start with "--".`)
      } else {
        flags[key] = 'true'
        i++
      }
    } else {
      positional.push(args[i])
      i++
    }
  }

  return { command, subcommand, flags, positional }
}

/**
 * Whether --confirm was passed. The flag takes no value: parseArgs would read a
 * following word as its value, so anything other than a bare flag is rejected.
 */
export function isConfirmed(flags: Record<string, string>): boolean {
  const value = flags.confirm
  if (value === undefined) return false
  if (value !== 'true') {
    throw new Error(`--confirm takes no value, but got "${value}". Pass it on its own: --confirm`)
  }
  return true
}

/**
 * Validate that an amount string is a positive number.
 * Throws on invalid input so callers can handle the error.
 */
export function validateAmount(amount: string, minimum?: number): void {
  const n = Number(amount)
  if (!Number.isFinite(n) || n <= 0) {
    throw new Error(`Invalid amount: "${amount}". Must be a positive number (e.g. "1.5").`)
  }
  if (minimum != null && n < minimum) {
    throw new Error(
      `Amount ${amount} is below the minimum of ${minimum}. Cross-domain transfers require at least ${minimum} AI3/tAI3.`,
    )
  }
}
