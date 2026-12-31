import {
  createPublicClient,
  http,
  parseAbi,
  encodeFunctionData,
  decodeFunctionResult,
  decodeErrorResult,
  formatEther,
  parseEther,
  keccak256,
  concatHex,
  zeroAddress,
} from 'viem'
import { worldchain } from 'viem/chains'
import { abi as labor } from './abi.mjs'
import { api } from './play-abi.mjs'
const abi = [...labor, ...api]

export const world = '0xAe1661906812ACfEE3811D7617870EA741E535E3'
export const identity = '0xFB1935c6806903AA5C3072a78C76761d57B87eaf'
const identityAbi = parseAbi([
  'function ownerOf(uint256) view returns (address)',
  'function primaryCharacterOf(address) view returns (uint256)',
])
const multiAbi = parseAbi([
  'function aggregate3((address target,bool allowFailure,bytes callData)[] calls) payable returns ((bool success,bytes returnData)[])',
])
const policies = ['None', 'Free trade', 'Crew priority', 'Crew only']
const resources = [
  'CRED',
  'Iron Scrap',
  'Circuitry',
  'Quartz',
  'Coolant',
  'Biofiber',
  'Fuel Gel',
  'Data Glass',
  'Alloy',
  'Resin',
  'Ore',
  'Relic Shard',
  'Reactive Dust',
]
const name = (id) => resources[id] ?? 'Resource #' + id
export { name as resourceName }
const same = (a, b) => a.toLowerCase() === b.toLowerCase()
const encode = (functionName, args) => encodeFunctionData({ abi, functionName, args })
export const json = (value) => JSON.stringify(value, (_, v) => (typeof v === 'bigint' ? String(v) : v))
export class GameError extends Error {}
export function safeError(error) {
  if (error instanceof GameError) return error.message
  for (let e = error; e; e = e.cause) {
    const reason = e.reason ?? e.data?.args?.[0]
    if (reason === 'FoundryVest: claim window')
      return 'This round claim is on cooldown. Check the claim timer in Robotropolis.'
    if (typeof reason === 'string' && /^(Labor|WorldZero|Territory|Corporation|Crew|League): [a-zA-Z0-9 .-]{1,80}$/.test(reason))
      return reason
  }
  return 'World Chain read or simulation failed. Check RPC availability, primary robot, town, crew, energy and tile access.'
}
export function client() {
  return createPublicClient({
    chain: worldchain,
    transport: http(process.env.ROBOTROPOLIS_RPC_URL || 'https://worldchain-mainnet.g.alchemy.com/public', {
      timeout: 12000,
      retryCount: 1,
    }),
    batch: { multicall: { batchSize: 4096 } },
  })
}

export function listing(worker, status, now) {
  const [o, job, , busy, readyAt, company, policy, spent, resetAt] = status
  let unavailable
  if (!o.serial || o.expires <= now) unavailable = 'Expired or unlisted'
  else if (o.company !== company || o.policy !== policy) unavailable = 'Crew or policy changed'
  else if (job.buyer || busy) unavailable = 'Worker busy'
  else if (spent >= o.dailyCap) unavailable = 'Daily limit reached'
  const internal = o.crewOnly || policy === 3
  return {
    worker,
    company,
    town: o.town,
    serial: o.serial,
    policy: policies[policy],
    crewOnly: internal,
    publicAfter: internal ? null : o.created + (policy === 2 ? 3600 : 0),
    delegates: o.delegates,
    tools: o.tools,
    expires: o.expires,
    remainingEnergyLimit: Math.max(0, o.dailyCap - spent),
    resetAt,
    rateCred: formatEther(o.rate),
    crewRateCred: formatEther(policy === 2 ? o.rate - o.rate / 10n : o.rate),
    unavailable,
    readyAt,
  }
}

export async function run(c, tool, input) {
  if ((await c.getChainId()) !== 480) throw new GameError('Expected World Chain 480.')
  const { number: blockNumber, timestamp } = await c.getBlock()
  const now = Number(timestamp)
  const result = (data) => ({ chainId: 480, blockNumber, unixTime: now, ...data })
  const read = (functionName, ...args) =>
    c.readContract({ address: world, abi, functionName, args, blockNumber })
  const idRead = (functionName, ...args) =>
    c.readContract({ address: identity, abi: identityAbi, functionName, args, blockNumber })
  const status = (id) => read('laborStatus', BigInt(id))
  const { buyer, worker, operator, x, y, offset = 0 } = input
  if (tool === 'shifts' || tool === 'delegations') {
    const [total, ids] =
      tool === 'shifts'
        ? await read('shiftPage', BigInt(offset))
        : await read('delegatedBuyers', operator, BigInt(offset))
    const nextOffset = ids.length && offset + ids.length < total ? offset + ids.length : null
    if (tool === 'delegations')
      return result({
        total,
        nextOffset,
        buyerIds: ids,
        check: 'Verify the current permit with robot before hiring.',
      })
    const rows = await Promise.all(ids.map(async (id) => listing(id, await status(id), now)))
    return result({
      total,
      nextOffset,
      offers: rows.filter((r) => input.includeUnavailable || !r.unavailable),
    })
  }
  if (tool === 'robot') {
    const id = BigInt(input.robot)
    const [s, p, owner] = await Promise.all([status(id), read('hiringPermit', id), idRead('ownerOf', id)])
    const primary = await idRead('primaryCharacterOf', owner)
    const [o, j, hiredWorker, busy, readyAt, company, policy] = s
    const vote = company ? await read('corporationLaborPolicy', company, id) : null
    return result({
      robot: id,
      owner,
      primary,
      company,
      policy: policies[policy],
      busy,
      readyAt,
      scheduled: vote && vote[2] > now ? { policy: policies[vote[1]], at: vote[2] } : null,
      hiredWorker,
      workingFor: j.buyer,
      wageCred: formatEther(j.wage),
      offer: o.serial ? listing(id, s, now) : null,
      permit:
        p.operator === zeroAddress
          ? null
          : {
              operator: p.operator,
              company: p.company,
              expiry: p.expiry,
              remainingCred: formatEther(p.remaining),
              perHireCred: formatEther(p.perHire),
              current:
                p.expiry > now &&
                same(owner, p.owner) &&
                p.company === company &&
                primary === id &&
                p.remaining > 0n,
            },
    })
  }

  // Match the app's temporary tile refresh. Only eth_call sees the simulated writes.
  const preview = tilePreview(c, blockNumber)
  if (tool === 'scout') {
    const radius = input.radius ?? 1,
      points = []
    for (let dy = -radius; dy <= radius; dy++)
      for (let dx = -radius; dx <= radius; dx++) points.push([x + dx, y + dy])
    const [tiles, territory] = await Promise.all([
      preview(points, 'tileState', (pt) => pt),
      read(
        'territoryTiles',
        0n,
        0n,
        points.map((pt) => pt[0]),
        points.map((pt) => pt[1]),
      ),
    ])
    return result({
      tiles: points.map(([x, y], i) => {
        const t = tiles[i]?.[0],
          area = territory[i]
        if (!t?.revealed) return { x, y, state: t ? 'undiscovered' : 'preview unavailable' }
        return {
          x,
          y,
          eventKind: t.eventKind,
          eventId: t.eventId,
          relayCandidate: t.eventKind === 2 && t.eventId >= 2000 && t.eventId < 2064 && !t.eventProgress,
          town: t.hasTown ? t.townId : null,
          company: area.projectedOwner,
          publicTown: area.publicTown,
          resource: t.resource ? name(t.resource) : null,
          stock: formatEther(t.resourceStock),
        }
      }),
    })
  }

  const b = BigInt(buyer),
    w = BigInt(worker)
  const [s, owner, permit] = await Promise.all([status(w), idRead('ownerOf', b), read('hiringPermit', b)])
  const [offer, job, , , readyAt] = s
  const { sender } = input
  const simulate = async (functionName, args) => {
    await c.simulateContract({ address: world, abi, functionName, args, account: sender, blockNumber })
    return { chainId: 480, from: sender, to: world, value: '0x0', data: encode(functionName, args) }
  }
  if (tool === 'prepare_settlement') {
    if (!job.buyer || job.buyer !== b || !readyAt || readyAt > now)
      throw new GameError('No matching hired harvest ready for settlement.')
    return result({
      buyer,
      worker,
      wageCred: formatEther(job.wage),
      unsigned: await simulate('claimCharacterAction', [w]),
    })
  }
  if (tool !== 'quote' && tool !== 'prepare_hire') throw new GameError('Unknown tool.')
  const row = listing(w, s, now)
  if (row.unavailable) throw new GameError(row.unavailable)
  const delegated = !same(owner, sender)
  if (
    delegated &&
    (!offer.delegates ||
      !offer.company ||
      !same(permit.operator, sender) ||
      !same(permit.owner, owner) ||
      permit.company !== offer.company ||
      permit.expiry <= now)
  )
    throw new GameError('A current matching crew permit and worker opt-in are required.')
  const [q] = await preview([[x, y]], 'hirePrice', () => [b, w, x, y])
  if (delegated && (q.total > permit.remaining || q.total > permit.perHire))
    throw new GameError('Hire exceeds delegated budget.')
  const latestDeadline = Math.min(now + 180, offer.expires - 1, delegated ? permit.expiry - 1 : Infinity)
  const deadline = input.deadline ?? latestDeadline
  if (deadline > latestDeadline || deadline <= now) throw new GameError('Offer or permit expiring.')
  const args = [b, w, offer.serial, x, y, q, deadline]
  const quoteId = keccak256(concatHex([sender, encode('hireShift', args)]))
  if (tool === 'prepare_hire') {
    if (quoteId !== input.quoteId) throw new GameError('Terms changed. Request a new quote.')
    if (q.total > parseEther(input.maxCred)) throw new GameError('Total exceeds approved CRED ceiling.')
  }
  const unsigned = await simulate('hireShift', args)
  return result({
    buyer,
    worker,
    sender,
    delegated,
    x,
    y,
    town: offer.town,
    quoteId,
    deadline,
    resource: name(q.resource),
    output: formatEther(q.output),
    energy: q.energy,
    seconds: q.duration,
    toolWearId: q.tool || null,
    wageCred: formatEther(q.wage),
    feeCred: formatEther(q.fee),
    workCred: formatEther(q.workCost),
    totalCred: formatEther(q.total),
    unsigned: tool === 'prepare_hire' ? unsigned : undefined,
  })
}

export function tilePreview(c, blockNumber) {
  return async function preview(points, fn, args) {
    const calls = points.flatMap((pt) =>
      ['refreshTile', fn].map((f) => ({
        target: world,
        allowFailure: true,
        callData: encode(f, f === 'refreshTile' ? pt : args(pt)),
      })),
    )
    const { data } = await c.call({
      to: worldchain.contracts.multicall3.address,
      blockNumber,
      data: encodeFunctionData({ abi: multiAbi, functionName: 'aggregate3', args: [calls] }),
    })
    const rows = decodeFunctionResult({ abi: multiAbi, functionName: 'aggregate3', data })
    return points.map((_, i) => {
      const [refresh, r] = rows.slice(i * 2, i * 2 + 2)
      if (!refresh.success || !r.success) {
        if (fn === 'tileState') return null
        const failure = refresh.success ? r : refresh
        if (failure.returnData.startsWith('0x08c379a0'))
          throw { reason: decodeErrorResult({ abi: [], data: failure.returnData }).args[0] }
        throw new GameError('No harvest quote. Check the tile, worker availability and buyer location.')
      }
      return decodeFunctionResult({ abi, functionName: fn, data: r.returnData })
    })
  }
}
