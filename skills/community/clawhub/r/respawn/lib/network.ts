import { activate, disconnect } from '@autonomys/auto-utils'
import type { ApiPromise } from '@polkadot/api'
import type { ethers } from 'ethers'

export type NetworkId = 'chronos' | 'mainnet'

const NETWORK_TOKENS: Record<NetworkId, { symbol: string; name: string }> = {
  chronos: { symbol: 'tAI3', name: 'Testnet Auto Token' },
  mainnet: { symbol: 'AI3', name: 'Auto Token' },
}

export function resolveNetwork(flag?: string): NetworkId {
  if (flag === 'mainnet' || flag === 'chronos') return flag
  if (flag) {
    throw new Error(
      `Unknown network: "${flag}". Must be "chronos" or "mainnet".`,
    )
  }
  const env = process.env.AUTO_RESPAWN_NETWORK
  if (env === 'mainnet' || env === 'chronos') return env
  if (env) {
    throw new Error(
      `Unknown AUTO_RESPAWN_NETWORK: "${env}". Must be "chronos" or "mainnet".`,
    )
  }
  return 'chronos'
}

export function tokenSymbol(network: NetworkId): string {
  return NETWORK_TOKENS[network].symbol
}

export function isMainnet(network: NetworkId): boolean {
  return network === 'mainnet'
}

export const CHRONOS_FAUCET_URL = 'https://autonomysfaucet.xyz/'

/**
 * Tell the user how to get gas onto an EVM address. The Chronos faucet pays out
 * on Auto-EVM, so a testnet wallet does not need the consensus bridge at all.
 */
export function evmFundingHint(network: NetworkId, evmAddress: string, walletName?: string): string {
  const symbol = tokenSymbol(network)
  // Agents run the hint as written, so a name that would need shell quoting gets the placeholder.
  const from = walletName && /^[\w.-]+$/.test(walletName) ? walletName : '<wallet>'
  const bridge = `fund-evm --from ${from} --amount 1 --network ${network}`
  if (network === 'chronos') {
    return (
      `Send ${symbol} to ${evmAddress} on Auto-EVM: the faucet at ${CHRONOS_FAUCET_URL} pays out there, so no bridging is needed. ` +
      `If the wallet holds ${symbol} on its consensus address instead, run: ${bridge}`
    )
  }
  return `Bridge ${symbol} from the wallet's consensus address with: ${bridge}. Or send ${symbol} to ${evmAddress} on Auto-EVM.`
}

export async function connectApi(network: NetworkId): Promise<ApiPromise> {
  const api = await activate({ networkId: network })
  return api
}

export async function disconnectApi(api: ApiPromise): Promise<void> {
  await disconnect(api)
}

/**
 * Cleanly close an ethers WebSocket provider.
 */
export async function disconnectEvmProvider(provider: ethers.WebSocketProvider): Promise<void> {
  await provider.destroy()
}
