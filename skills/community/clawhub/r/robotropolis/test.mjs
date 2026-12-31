import test from 'node:test'
import assert from 'node:assert/strict'
import { Client } from '@modelcontextprotocol/sdk/client/index.js'
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js'
import { encodeFunctionResult, decodeFunctionData, parseAbi, parseEther } from 'viem'
import { abi } from './abi.mjs'
import { listing, run, world, safeError } from './game.mjs'

const sender = '0x1111111111111111111111111111111111111111'
const owner = '0x2222222222222222222222222222222222222222'
const args = { buyer: 41, worker: 58, sender, x: -1, y: 0 }
const offer = {
  serial: 19n,
  expires: 2000,
  company: 1n,
  policy: 2,
  rate: parseEther('10'),
  dailyCap: 20,
  created: 900,
  delegates: true,
}
const job = { buyer: 0n, wage: 0n }
const status = [offer, job, 0n, false, 0, 1n, 2, 4, 3000]
const quote = {
  resource: 2,
  output: parseEther('8.379'),
  energy: 2,
  duration: 120,
  tool: 0n,
  wage: parseEther('18'),
  fee: parseEther('0.18'),
  workCost: parseEther('1'),
  total: parseEther('19.18'),
}
const permit = {
  operator: sender,
  owner,
  company: 1n,
  expiry: 1400,
  perHire: parseEther('20'),
  remaining: parseEther('30'),
}
function fake(p = permit, s = status) {
  const sim = []
  return {
    sim,
    getChainId: async () => 480,
    getBlock: async () => ({ number: 100n, timestamp: 1000n }),
    readContract: async ({ functionName }) =>
      ({ laborStatus: s, ownerOf: owner, hiringPermit: p }[functionName]),
    call: async () => ({
      data: encodeFunctionResult({
        abi: parseAbi(['function aggregate3((address,bool,bytes)[]) payable returns ((bool,bytes)[])']),
        functionName: 'aggregate3',
        result: [
          [true, '0x'],
          [true, encodeFunctionResult({ abi, functionName: 'hirePrice', result: quote })],
        ],
      }),
    }),
    simulateContract: async (req) => sim.push(req),
  }
}
test('policy, time, quota and crew changes', () => {
  assert.equal(listing(58, status, 1000).crewRateCred, '9')
  assert.equal(listing(58, status, 1000).publicAfter, 4500)
  assert.equal(listing(58, [{ ...offer, crewOnly: true }, ...status.slice(1)], 1000).publicAfter, null)
  for (const [i, v] of [
    [3, true],
    [5, 2n],
    [6, 3],
    [7, 20],
  ])
    assert.ok(listing(58, status.with(i, v), 1000).unavailable)
  assert.ok(listing(58, status, 2000).unavailable)
})
test('delegated simulation and unsigned handoff bind terms and exact ceiling', async () => {
  const c = fake()
  const q = await run(c, 'quote', args)
  assert.equal(q.unsigned, undefined)
  const input = { ...args, deadline: q.deadline, quoteId: q.quoteId, maxCred: '19.18' }
  const { unsigned } = await run(c, 'prepare_hire', input)
  assert.equal(unsigned.to, world)
  assert.equal(unsigned.from, sender)
  assert.equal(unsigned.value, '0x0')
  const decoded = decodeFunctionData({ abi, data: unsigned.data })
  assert.equal(decoded.functionName, 'hireShift')
  assert.deepEqual(decoded.args, [41n, 58n, 19n, -1, 0, quote, 1180])
  for (const delta of [{ x: 0 }, { maxCred: '19.1799' }, { deadline: 999 }, { sender: owner }])
    await assert.rejects(run(c, 'prepare_hire', { ...input, ...delta }))
  assert.equal(c.sim.length, 2)
})
test('refuse invalid permit, worker opt-out, wrong chain and failed simulation', async () => {
  for (const delta of [
    { company: 0n },
    { expiry: 1000 },
    { operator: owner },
    { perHire: 1n },
    { remaining: 1n },
    { owner: sender },
  ])
    await assert.rejects(run(fake({ ...permit, ...delta }), 'quote', args))
  await assert.rejects(run(fake(permit, status.with(0, { ...offer, delegates: false })), 'quote', args))
  await assert.rejects(run({ ...fake(), getChainId: async () => 1 }, 'quote', args))
  await assert.rejects(
    run(
      {
        ...fake(),
        simulateContract: async () => {
          throw Error()
        },
      },
      'quote',
      args
    )
  )
  assert.ok(!safeError(Error('https://rpc/secret')).includes('secret'))
})
test('only matching ready hired jobs can be prepared', async () => {
  const settle = (buyer, time) =>
    run(fake(permit, status.with(1, { buyer, wage: 1n }).with(4, time)), 'prepare_settlement', args)
  await assert.rejects(settle(0n, 900))
  await assert.rejects(settle(41n, 1001))
  await assert.rejects(settle(42n, 900))
  assert.equal(
    decodeFunctionData({ abi, data: (await settle(41n, 999)).unsigned.data }).functionName,
    'claimCharacterAction'
  )
})
test('stdio discovery and validation', async (t) => {
  const client = new Client({ name: 'smoke', version: '1' })
  await client.connect(new StdioClientTransport({ command: process.execPath, args: ['index.mjs'] }))
  t.after(() => client.close())
  const { resources } = await client.listResources()
  const guide = resources.find((r) => r.uri === 'robotropolis://guide/getting-started')
  assert.ok(guide)
  const { contents } = await client.readResource({ uri: guide.uri })
  assert.match(contents[0].text, /free starter/)
  assert.match(contents[0].text, /Reactor/)
  const { tools } = await client.listTools()
  assert.equal(tools.length, 161)
  assert.ok(tools.some(t => t.name === 'world_status'))
  assert.match(client.getInstructions(), /robotropolis\.world\/agents/)
  assert.ok(tools.every((v) => v.annotations.readOnlyHint))
  assert.ok((await client.callTool({ name: 'scout', arguments: { x: 0, y: 0, radius: 9 } })).isError)
  if (process.env.LIVE_SMOKE) {
    const r = await client.callTool({ name: 'scout', arguments: { x: 0, y: 0 } })
    assert.ok(!r.isError, r.content[0].text)
    assert.equal(JSON.parse(r.content[0].text).tiles.length, 9)
    const call = async (name, args) => {
      const res = await client.callTool({ name, arguments: args })
      assert.ok(!res.isError, res.content[0].text)
      return JSON.parse(res.content[0].text)
    }
    assert.ok((await call('recipes', {})).recipes.length)
    assert.equal((await call('scorb_market', {})).currency, 'PCAT')
    assert.equal((await call('gods', { wallet: sender })).positions.length, 6)
    const input = { sender, from: 'wld', to: 'pcat', input: '0.01', slippageBps: 50 }
    const invalid = await client.callTool({ name: 'swap_quote', arguments: { ...input, slippageBps: 101 } })
    assert.ok(invalid.isError)
  }
})
import { play } from './play.mjs'
import { contracts, api } from './play-abi.mjs'
import { erc20Abi } from 'viem'
function chain(values = {}) {
  const calls = []
  return {
    calls,
    getChainId: async () => 480,
    getBlock: async () => ({ number: 20n, timestamp: 1000n }),
    readContract: async (call) => {
      assert.equal(call.blockNumber, 20n)
      const v = values[call.functionName]
      if (v === undefined) throw Error(call.functionName)
      return v
    },
    simulateContract: async (call) => {
      assert.equal(call.account, sender)
      assert.equal(call.blockNumber, 20n)
      calls.push(call)
    },
  }
}
async function reviewed(c, name, p) {
  const { review, expires } = await play(c, name + '_quote', p)
  return { ...p, review, expires }
}
test('trade binds primary, terms, minimum and expiry before simulation', async () => {
  const values = { ownerOf: sender, primaryCharacterOf: 5n, quoteBuyLocalResource: [10000n, 100n, 10n] }
  const c = chain(values),
    p = await reviewed(c, 'trade', {
      sender,
      robot: 5,
      town: 0,
      side: 'buy',
      input: '2',
      resource: 1,
      slippageBps: 50,
    })
  const act = (patch) => play(c, 'prepare_trade', { ...p, ...patch })
  await assert.rejects(act({ expires: 999 }))
  await assert.rejects(act({ input: '3' }))
  values.primaryCharacterOf = 6n
  await assert.rejects(act({}))
  values.primaryCharacterOf = 5n
  values.quoteBuyLocalResource[0] = 9999n
  await assert.rejects(act({}))
  assert.equal(c.calls.length, 0)
  values.quoteBuyLocalResource[0] = 10000n
  const result = await act({})
  assert.equal(result.unsigned.to, world)
  assert.equal(decodeFunctionData({ abi: api, data: result.unsigned.data }).args[3], 9950n)
})
test('swap approvals are separate, exact and cannot become a swap without new review', async () => {
  const values = { balanceOf: parseEther('3'), allowance: 0n, getAmountsOut: [1n, 20000n] }
  const c = chain(values),
    input = { sender, from: 'pcat', to: 'wrai', input: '2', slippageBps: 100 }
  const p = await reviewed(c, 'swap', input)
  const { unsigned } = await play(c, 'prepare_swap', p)
  assert.equal(unsigned.to, contracts.pcatToken)
  const { args } = decodeFunctionData({ abi: erc20Abi, data: unsigned.data })
  assert.equal(args[0].toLowerCase(), contracts.uniswapV2Router02.toLowerCase())
  assert.equal(args[1], parseEther('2'))
  values.allowance = args[1]
  await assert.rejects(play(c, 'prepare_swap', p))
  const swap = await play(c, 'prepare_swap', await reviewed(c, 'swap', input))
  const decoded = decodeFunctionData({ abi: api, data: swap.unsigned.data })
  assert.equal(decoded.args[3], sender)
  assert.equal(decoded.args[1], 19800n)
  assert.equal(decoded.args[4], 1180n)
})
test('Scorb buys reject substituted tickets, price changes and third party cancellation', async () => {
  const values = {
    pcat: contracts.pcatToken,
    feeBps: 250,
    listings: [owner, contracts.scoreTicket, 8n, parseEther('1')],
    balanceOf: parseEther('2'),
    allowance: parseEther('2'),
  }
  const c = chain(values),
    p = await reviewed(c, 'buy_scorb', { sender, ticket: 8, listing: 42, price: '1' })
  await assert.rejects(play(c, 'cancel_scorb_quote', { sender, ticket: 8, listing: 42 }))
  values.listings[3]++
  await assert.rejects(play(c, 'prepare_buy_scorb', p))
  values.listings[3]--
  values.listings[2]++
  await assert.rejects(play(c, 'prepare_buy_scorb', p))
  assert.equal(c.calls.length, 0)
})
test('relay order includes exact review and refuses a new cycle', async () => {
  const values = {
    ownerOf: sender,
    relayMissionQuote: { review: '0x' + '12'.repeat(32), reward: 2n, circuitry: 1n },
  }
  const c = chain(values),
    p = await reviewed(c, 'mission', { sender, robot: 5, town: 0, x: -1, y: 2, quick: true })
  const step = await play(c, 'prepare_mission', p)
  assert.equal(
    decodeFunctionData({ abi: api, data: step.unsigned.data }).args[0].review,
    values.relayMissionQuote.review
  )
  values.relayMissionQuote.review = '0x' + '34'.repeat(32)
  await assert.rejects(play(c, 'prepare_mission', p))
})
test('round claims bind the earning wallet, destination, prior payout and completed epoch', async () => {
  const values = {
    current: 19n,
    epochSealed: true,
    epochPayoutCAT: parseEther('100'),
    previewVested: [parseEther('10'), parseEther('4'), parseEther('1'), parseEther('3'), 100n, false, true],
  }
  const c = chain(values)
  c.simulateContract = async ({ args, account }) => {
    assert.equal(account, sender)
    assert.equal(args[1], sender)
    return { result: parseEther(args[2] ? '9' : '3') }
  }
  const row = await play(c, 'round_rewards', { wallet: sender })
  assert.equal(row.epoch, 18)
  assert.equal(row.remainingPCAT, '9')
  await assert.rejects(play(c, 'round_rewards', { wallet: sender, epoch: 19 }))
  const p = await reviewed(c, 'round_claim', { sender, epoch: 18, destination: 'wallet' })
  const claim = await play(c, 'prepare_round_claim', p)
  assert.deepEqual(decodeFunctionData({ abi: api, data: claim.unsigned.data }).args, [18n, sender, false])
  await assert.rejects(play(c, 'prepare_round_claim', { ...p, destination: 'reactor' }))
  values.previewVested[2] = parseEther('2')
  await assert.rejects(play(c, 'prepare_round_claim', p))
  values.epochSealed = false
  await assert.rejects(play(c, 'round_claim_quote', p))
})
import * as ec from './economy.mjs'
test('APR expires with funding and stale snapshots disappear', () => {
  const data = {
    generatedAt: new Date(900000).toISOString(),
    reactor: {
      rewardPeriodFinish: 1200,
      projection: { active: true, aprPctWad: parseEther('77'), poolPcatPerDay: parseEther('15') },
    },
  }
  assert.equal(ec.projection(data, 1000).estimatedAprPercent, '77')
  assert.equal(ec.projection(data, 1200).estimatedAprPercent, '0')
  assert.equal(ec.projection(data, 9000), null)
})
test('open LP mining binds vault and fee and cannot exit charter shares', async () => {
  const v = {
    miningConfig: [ec.lpVault, ec.wcred, null, null, null, 1n, 3000n, 3600n, true, true, 1n],
    miningPosition: [parseEther('1'), parseEther('15'), 1n, 0n, 0n, 1, 0n],
    lpToken: ec.pair,
    EXIT_FEE_BPS: 30n,
    totalOpenShares: 1n,
    allowance: parseEther('2'),
    balanceOf: parseEther('2'),
  }
  const c = chain(v),
    p = { sender, amount: '1' }
  const deposit = await play(c, 'prepare_mine_deposit', await reviewed(c, 'mine_deposit', p))
  assert.equal(deposit.unsigned.to, ec.lpVault)
  assert.equal(deposit.terms.netOnExitLP, '0.997')
  const exit = await reviewed(c, 'mine_exit', p)
  await assert.rejects(play(c, 'mine_exit_quote', { sender, amount: '2' }))
  v.EXIT_FEE_BPS++
  await assert.rejects(play(c, 'prepare_mine_exit', exit))
  v.lpToken = sender
  await assert.rejects(play(c, 'mine_deposit_quote', p))
})
test('LP add and removal protect both assets and always return to the sender', async () => {
  const v = {
    factory: owner,
    getPair: ec.pair,
    token0: ec.wld,
    token1: ec.pcat,
    getReserves: [parseEther('10'), parseEther('100'), 0],
    totalSupply: parseEther('10'),
    balanceOf: parseEther('5'),
    allowance: parseEther('5'),
  }
  const c = chain(v),
    p = { sender, amount: '1', maxWld: '0.1', slippageBps: 50 }
  await assert.rejects(play(c, 'lp_add_quote', { ...p, maxWld: '0.09' }))
  for (const name of ['lp_add', 'lp_remove']) {
    const result = await play(c, 'prepare_' + name, await reviewed(c, name, p))
    const args = decodeFunctionData({ abi: ec.econAbi, data: result.unsigned.data }).args
    assert.equal(args.at(-2), sender)
    assert.equal(args.at(-1), 1180n)
    assert.equal(args.at(-3), parseEther(name === 'lp_add' ? '0.0995' : '0.995'))
  }
})
test('Reactor stake and exit are scoped to regular stake', async () => {
  const c = chain({
    rewardsConfig: [ec.reactor, ec.pcat, ec.wcred],
    allowance: parseEther('2'),
    balanceOf: parseEther('2'),
  })
  for (const name of ['reactor_stake', 'reactor_exit']) {
    const q = await reviewed(c, name, { sender, amount: '1' })
    const result = await play(c, 'prepare_' + name, q)
    assert.equal(result.unsigned.to, ec.reactor)
    const tx = decodeFunctionData({ abi: ec.econAbi, data: result.unsigned.data })
    assert.deepEqual(tx.args, name === 'reactor_exit' ? [0, parseEther('1')] : [parseEther('1')])
  }
})

import { briefing } from './daily.mjs'
test('UTC challenge rotates and leaves unavailable or empty deposits out', () => {
  const sample = {
    chainId: 480,
    blockNumber: 5n,
    unixTime: 86399,
    tiles: [
      { state: 'preview unavailable' },
      { resource: 'Iron', stock: '0' },
      { resource: 'Iron', stock: '0.025', x: -1, y: 1, company: 2n },
    ],
  }
  const b = briefing(sample)
  assert.equal(b.deposits.length, 1)
  assert.equal(b.deposits[0].steps, 2)
  assert.equal(b.unavailable, 1)
  assert.doesNotThrow(() => JSON.stringify(b))
  assert.notEqual(b.title, briefing({ ...sample, unixTime: 86400 }).title)
})

import { companyAbi } from './company-abi.mjs'
function corporateClient(overrides = {}) {
  return {
    getBlock: async () => ({ number: 100n, timestamp: 1000n }),
    getChainId: async () => 480,
    simulateContract: async (call) => {
      assert.equal(call.account, sender)
      assert.equal(call.address, world)
      return { result: undefined }
    },
    readContract: async ({ functionName: f }) => {
      const basic = {
        ownerOf: sender,
        corporationAffiliation: [0n, 2n],
        corporationFoundingMinimum: parseEther('1000'),
        corporationEmblem: [1, 0, []],
        corporationLaborPolicy: [1, 0, 0, 0, 0n, 1n, []],
        corporationStatus: {
          offerActive: true,
          offerPrice: parseEther('10'),
          offerShares: parseEther('5'),
          claimable: 1n,
        },
        reactorCredFee: parseEther('0.2'),
        corporationSupplyOrder: {
          active: true,
          selling: true,
          corporation: 1n,
          unitPrice: parseEther('10'),
          resource: 2,
          remaining: 4,
        },
        corporationOperationPlan: [true, 1n, 100n, 604800],
        territoryTiles: [{ pressureAdded: 5n, projectedOwner: 2n }],
        dailyTerritoryInfluence: { day: 3, company: 1n, robotSpent: false },
        territoryBankIncome: [1n],
        headquartersRelocationQuote: [0n, 1n, 100n, 200n, 5n, true],
        citizen: { anchorTownId: 0n },
        laborStatus: [{}, {}, 0n, false, 0, 1n, 1],
      }
      if (f in overrides) return overrides[f]
      assert.ok(f in basic, f)
      return basic[f]
    },
  }
}
test('corporate actions encode only the expected diamond call and enforce owner review', async () => {
  const input = {
    robot: 5,
    company: 1,
    sender,
    town: 1,
    units: 2,
    resource: 2,
    code: 'RPG',
    capitalCred: '1000',
    policy: 'Crew only',
    icon: 4,
    maxCred: '21',
    minCred: '1',
    amountCred: '2',
    recipientRobot: 9,
    unitCred: '10',
    days: 1,
    order: 8,
    operation: 4,
    kind: 'combat',
    target: 60,
    round: 1,
    x: -1,
    y: 1,
    resources: [1],
    dailyEnergy: 20,
    tools: false,
    crewOnly: true,
    delegates: false,
    rateCred: '10',
    serial: 4,
  }
  const cases = {
    found: 'charterCorporationWithCode',
    join: 'joinCorporation',
    leave: 'leaveCorporation',
    vote_policy: 'voteCorporationLabor',
    vote_emblem: 'voteCorporationEmblem',
    buy_shares: 'buyCorporationEquity',
    offer_shares: 'setCorporationEquityOffer',
    stop_offer: 'setCorporationEquityOffer',
    transfer_shares: 'transferCorporationEquity',
    deposit: 'depositCorporationCapital',
    distribute: 'fundCorporationDistribution',
    dividend: 'claimCorporationDistribution',
    procure: 'openCorporationSupplyOrder',
    sell: 'openCorporationSaleOrder',
    purchase: 'buyCorporationMaterials',
    deliver: 'deliverCorporationSupply',
    close_order: 'closeCorporationSupplyOrder',
    operation: 'openCorporationOperation',
    close_operation: 'closeCorporationOperation',
    operation_reward: 'claimCorporationOperationRewards',
    league_reward: 'claimLeagueRewards',
    influence: 'influenceTerritory',
    income: 'claimTerritoryIncome',
    settle_tile: 'settleTerritory',
    withdraw_campaign: 'withdrawTerritoryCampaign',
    release_tile: 'releaseTerritory',
    relocate: 'relocateCorporationHeadquarters',
    list_shift: 'listShift',
    cancel_shift: 'cancelShift',
  }
  for (const [mode, fn] of Object.entries(cases)) {
    const c = corporateClient(
      mode === 'leave'
        ? { corporationAffiliation: [1n, 2n] }
        : mode === 'deliver'
        ? {
            corporationSupplyOrder: {
              active: true,
              selling: false,
              corporation: 1n,
              unitPrice: parseEther('10'),
              remaining: 4,
            },
          }
        : {}
    )
    const q = await play(c, 'corp_' + mode + '_quote', input)
    assert.equal(q.unsigned, undefined)
    const res = await play(c, 'prepare_corp_' + mode, { ...input, review: q.review, expires: q.expires })
    assert.equal(res.unsigned.to, world)
    const decoded = decodeFunctionData({ abi: companyAbi, data: res.unsigned.data })
    assert.equal(decoded.functionName, fn)
    if (mode === 'buy_shares') assert.equal(decoded.args[3], parseEther('20.2'))
  }
  await assert.rejects(play(corporateClient({ ownerOf: owner }), 'corp_join_quote', input), /owner/)
  await assert.rejects(play(corporateClient(), 'corp_buy_shares_quote', { ...input, maxCred: '20' }), /limit/)
  const q = await play(corporateClient(), 'corp_vote_emblem_quote', input)
  await assert.rejects(
    play(corporateClient(), 'prepare_corp_vote_emblem', {
      ...input,
      icon: 7,
      review: q.review,
      expires: q.expires,
    }),
    /changed/
  )
})
import { worldStatus } from './status.mjs'
test('cache misses do not hide other sources, expose wallets or turn missing data into zero', async () => {
  const now = Date.now()
  const status = await worldStatus(async url => {
    if (url.endsWith('/league')) throw Error()
    return Response.json({source:'kv',snapshot:{blockNumber:'2',observedAt:new Date(now-400000).toISOString(),
      companies:[{id:1,active:true,name:'Company',founder:sender}],tiles:[{revealed:true,stock:'1500000000000000000',resource:4}]}})
  },now)
  assert.equal(status.league.unavailable,true)
  assert.equal(status.map.stale,true)
  assert.equal(status.map.largestDeposits[0].stock,'1.5')
  assert.ok(!JSON.stringify(status).includes(sender))
})
