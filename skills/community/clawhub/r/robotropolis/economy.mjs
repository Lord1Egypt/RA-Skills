import { parseAbi, formatEther as fmt } from 'viem'
export const reactor = '0x21B2d200e4C41cA79495CC686b0b30e3fcB6808f',
  rewards = '0x977632D940dA6b0d7E3c076aD4d4F06E61D48fe0',
  mining = '0xaae453CD71F4503B279376924c31c6EE503ba5e9',
  lpVault = '0x8B14A4041A14bb99F7361B186B60E9bEde1E0Ee8',
  pair = '0xB80a939b768F5604dF21413D20ad463eAB57aC37'
export const econAbi = parseAbi([
  'function getReserves() view returns(uint112,uint112,uint32)',
  'function token0() view returns(address)',
  'function token1() view returns(address)',
  'function totalSupply() view returns(uint256)',
  'function lpToken() view returns(address)',
  'function EXIT_FEE_BPS() view returns(uint256)',
  'function miningConfig() view returns(address,address,address,address,uint256,uint256,uint256,uint64,bool,bool,uint256)',
  'function miningPosition(address) view returns(uint256,uint256,uint256,uint256,uint64,uint8,uint256)',
  'function totalOpenShares() view returns(uint256)',
  'function depositOpen(uint256)',
  'function withdrawOpen(uint256) returns(uint256,uint256)',
  'function claimMiningRewards()',
  'function totalStaked() view returns(uint256)',
  'function stakeSimple(uint256)',
  'function exit(uint8,uint256)',
  'function rewardsConfig() view returns(address,address,address,address,address)',
  'function getPositions(address) view returns(uint256,uint256,uint256,uint256,uint256,uint256,uint256)',
  'function foundryVests(address) view returns(uint256,uint256,uint64,uint64)',
  'function foundryVestAvailable(address) view returns(uint256)',
  'function pendingDaoReward(address) view returns(uint256)',
  'function pendingWCred(address) view returns(uint256)',
  'function nextClaimAt(address) view returns(uint256)',
  'function claimAllFor(address) returns(uint256,uint256,uint256)',
  'function addLiquidity(address,address,uint256,uint256,uint256,uint256,address,uint256) returns(uint256,uint256,uint256)',
  'function removeLiquidity(address,address,uint256,uint256,uint256,address,uint256) returns(uint256,uint256)',
  'function factory() view returns(address)',
  'function getPair(address,address) view returns(address)',
])

export const pcat = '0x3301C3b8C04446152e2207E72DA41a6f7267db17',
  wld = '0x2cFc85d8E48F8EAB294be644d9E25C3030863003',
  wcred = '0x29C7FFed4EF475bF45a407C77525A510e5D50f0F'
const unit = 10n ** 18n
export const matches = (x, y) => x.toLowerCase() === y.toLowerCase()
export async function poolData(view) {
  const [[w, p], s, t0, t1] = await Promise.all(
    ['getReserves', 'totalSupply', 'token0', 'token1'].map((fn) => view(pair, fn)),
  )
  if (!matches(t0, wld) || !matches(t1, pcat) || !s || !w || !p) throw Error('Unexpected pool')
  return { w, p, s }
}
export async function mineData(view, now) {
  const [[v, token, , , , rate, end, cooldown, enabled, , weight], lp, fee, open] = await Promise.all([
    view(mining, 'miningConfig'),
    view(lpVault, 'lpToken'),
    view(lpVault, 'EXIT_FEE_BPS'),
    view(lpVault, 'totalOpenShares'),
  ])
  if (!matches(v, lpVault) || !matches(token, wcred) || !matches(lp, pair) || fee >= 10000n)
    throw Error('Unexpected mining config')
  const active = enabled && end > now && rate > 0n
  return {
    active,
    endsAt: Number(end),
    claimCooldownSeconds: Number(cooldown),
    exitFeeBps: Number(fee),
    openLP: fmt(open),
    totalWeight: fmt(weight),
    poolWcredPerDay: fmt(active ? rate * 86400n : 0n),
  }
}
export function projection(summary, now) {
  const updated = Date.parse(summary.generatedAt) / 1000
  const r = summary.reactor,
    end = Number(r.rewardPeriodFinish)
  if (
    !Number.isFinite(updated) ||
    updated > now + 120 ||
    now - updated > 7200 ||
    !Number.isSafeInteger(end) ||
    !r.projection
  )
    return null
  const active = end > now && r.projection.active === true
  return {
    asOf: summary.generatedAt,
    endsAt: end,
    active,
    estimatedAprPercent: active ? fmt(BigInt(r.projection.aprPctWad)) : '0',
    poolPcatPerDay: active ? fmt(BigInt(r.projection.poolPcatPerDay)) : '0',
  }
}
async function indexRate(now) {
  try {
    const res = await fetch('https://pcat-frontend.vercel.app/api/reactor', {
      signal: AbortSignal.timeout(4500),
      redirect: 'error',
    })
    return res.ok ? projection((await res.json()).summary, now) : null
  } catch {
    return null
  }
}
export async function economy(view, now) {
  const [{ p, w, s }, mine, total, estimate] = await Promise.all([
    poolData(view),
    mineData(view, now),
    view(reactor, 'totalStaked'),
    indexRate(now),
  ])
  return {
    pool: {
      pair,
      pcat: fmt(p),
      wld: fmt(w),
      lpSupply: fmt(s),
      pcatPerWld: fmt((p * unit) / w),
      wldPerPcat: fmt((w * unit) / p),
    },
    mining: mine,
    reactor: { totalStakedPCAT: fmt(total), hourlyEstimate: estimate },
  }
}
