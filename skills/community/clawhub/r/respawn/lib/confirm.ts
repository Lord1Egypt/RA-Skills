/**
 * The --confirm gate for commands that move tokens or publish a remark.
 *
 * The CLI previews a transaction and stops unless the command was run with
 * --confirm. Only then does confirmTransaction issue a ConfirmedTransaction,
 * and every signing function in this directory calls assertConfirmed before it
 * signs, so none of them can send a transaction the user did not approve.
 */

import { isConfirmed } from './cli.js'
import type { NetworkId } from './network.js'

export type Transaction =
  | {
      command: 'transfer' | 'evm-transfer' | 'fund-evm' | 'withdraw'
      network: NetworkId
      from: string
      to: string
      amount: string
    }
  | {
      command: 'remark'
      network: NetworkId
      from: string
      data: string
    }

/** A transaction as the preview shows it, including the wallet that signs it. */
export type PendingTransaction = Transaction & { wallet: string }

declare const confirmedBrand: unique symbol

export type ConfirmedTransaction = Readonly<PendingTransaction> & { readonly [confirmedBrand]: true }

const issued = new WeakSet<object>()

/**
 * Returns the transaction as confirmed when --confirm was passed, otherwise
 * undefined. Throws when --confirm was given a value.
 */
export function confirmTransaction(
  flags: Record<string, string>,
  pending: PendingTransaction,
): ConfirmedTransaction | undefined {
  if (!isConfirmed(flags)) return undefined
  const confirmed = Object.freeze({ ...pending }) as ConfirmedTransaction
  issued.add(confirmed)
  return confirmed
}

/**
 * Throws unless `confirmed` was issued by confirmTransaction for exactly this
 * transaction: same command, network, sender, recipient, and amount or data.
 */
export function assertConfirmed(confirmed: ConfirmedTransaction | undefined, transaction: Transaction): void {
  const matches =
    confirmed !== undefined &&
    issued.has(confirmed) &&
    Object.entries(transaction).every(([key, value]) => (confirmed as Record<string, unknown>)[key] === value)
  if (!matches) {
    throw new Error(
      `Refusing to sign this ${transaction.command}: it was not confirmed with --confirm for these exact details. Nothing was sent.`,
    )
  }
}
