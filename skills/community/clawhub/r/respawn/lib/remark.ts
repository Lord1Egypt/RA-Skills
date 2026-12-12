import { remark } from '@autonomys/auto-consensus'
import { signAndSendTx, address as formatAddress } from '@autonomys/auto-utils'
import type { ApiPromise } from '@polkadot/api'
import type { KeyringPair } from '@polkadot/keyring/types'
import { type NetworkId, tokenSymbol, isMainnet } from './network.js'
import { assertConfirmed, type ConfirmedTransaction } from './confirm.js'

export interface RemarkResult {
  success: boolean
  txHash: string | undefined
  blockHash: string | undefined
  from: string
  data: string
  network: NetworkId
  symbol: string
  warning?: string
}

/** Signs and submits a remark, but only the one the user confirmed with --confirm. */
export async function submitRemark(
  api: ApiPromise,
  sender: KeyringPair,
  data: string,
  network: NetworkId,
  confirmed: ConfirmedTransaction,
): Promise<RemarkResult> {
  const from = formatAddress(sender.address)
  assertConfirmed(confirmed, { command: 'remark', network, from, data })

  const tx = remark(api, data)

  const result = await signAndSendTx(sender, tx)

  // The SDK's detectTxSuccess has a bug (forEach return doesn't propagate)
  // so result.success is always false. If signAndSendTx resolved without
  // throwing, the tx landed in a block — that's success.
  const remarkResult: RemarkResult = {
    success: !!(result.txHash && result.blockHash),
    txHash: result.txHash,
    blockHash: result.blockHash,
    from,
    data,
    network,
    symbol: tokenSymbol(network),
  }

  if (isMainnet(network)) {
    remarkResult.warning = 'This was a mainnet transaction with real AI3 tokens.'
  }

  return remarkResult
}
