import { z } from 'zod'
import { parseEther, formatEther as fmt, toHex } from 'viem'
import { world, identity, GameError } from './game.mjs'
import { companyAbi as abi } from './company-abi.mjs'
import { items } from './play-abi.mjs'
import { abi as labor } from './abi.mjs'

const check = (ok, msg) => {
  if (!ok) throw new GameError(msg)
}
const names = ['None', 'Free trade', 'Crew priority', 'Crew only']
const num = (lo, hi) => z.number().int().min(lo).max(hi)
const resources = num(1, 520).refine((n) => n <= 12 || n >= 500)
const basket = z
  .array(resources)
  .min(1)
  .max(24)
  .refine((v) => new Set(v).size === v.length)
const units = num(1, 1000000)
const one = parseEther('1')
export function companyTools({ id, tile, offset, amount, town }) {
  const robot = { robot: id },
    company = { company: id },
    own = { ...robot, ...company },
    order = { ...own, order: id }
  const price = { units, unitCred: amount },
    material = { ...own, ...price, resource: resources, days: num(1, 29) }
  const map = { ...own, ...tile }
  const reads = {
    companies: ['Browse corporations, founding minimum, shares and capital in CRED.', { offset }],
    company: ['Robot membership, equity, founder, hiring and emblem votes, crew progress and leaders.', own],
    company_orders: ['Global corporate supply and sale order book. Check expiry before trading.', { offset }],
    company_operations: [
      'Company campaigns and this robot’s reward history across crews.',
      { ...own, offset },
    ],
    company_league: [
      'Weekly standings and robot history. Omit round for current.',
      { ...robot, round: id.optional(), offset },
    ],
    company_map: [
      'Controlled tiles, headquarters and daily influence. Optional bank income by resource ID.',
      { ...own, offset, resources: basket.optional() },
    ],
    company_tile: ['Check pressure, territory owner and access for one robot.', map],
  }
  const actions = {
    found: [
      'Charter a corporation using robot CRED. Choose a three-letter uppercase code. Check membership afterwards.',
      { ...robot, ...town, code: z.string().regex(/^[A-Z]{3}$/), capitalCred: amount },
    ],
    join: ['Join this workforce. One affiliation per robot.', own],
    leave: ['Leave this workforce. Check listings, votes and weekly eligibility.', own],
    vote_policy: [
      'Vote as a member for a hiring policy. One vote per robot.',
      { ...own, policy: z.enum(names.slice(1)) },
    ],
    vote_emblem: ['Vote for emblem 1–12 as a member.', { ...own, icon: num(1, 12) }],
    buy_shares: [
      'Buy newly issued shares with robot CRED including Reactor fee.',
      { ...own, units, maxCred: amount },
    ],
    offer_shares: [
      'Founder opens or replaces an equity offer. New shares dilute holders.',
      { ...own, ...price },
    ],
    stop_offer: ['Founder cancels remaining equity offer.', own],
    transfer_shares: [
      'Permanently transfer robot shares to another robot.',
      { ...own, units, recipientRobot: id },
    ],
    deposit: [
      'Contribute robot CRED to the company without receiving shares.',
      { ...own, amountCred: amount },
    ],
    distribute: ['Fund shareholder distributions from the robot’s own CRED.', { ...own, amountCred: amount }],
    dividend: ['Collect this robot’s pending shareholder CRED.', own],
    procure: ['Founder escrows bank CRED for materials.', material],
    sell: ['Founder escrows company materials for sale.', material],
    purchase: ['Buy company materials with robot CRED.', { ...order, units, maxCred: amount }],
    deliver: ['Supply robot materials for a net CRED payment.', { ...order, units, minCred: amount }],
    close_order: ['Return unused escrow to the company under game rules.', order],
    operation: [
      'Fund crew progress from company CRED.',
      {
        ...own,
        kind: z.enum(['survey', 'harvest', 'combat', 'any']),
        target: z.union([z.literal(20), z.literal(60), z.literal(180)]),
        maxCred: amount,
      },
    ],
    close_operation: ['Refund unused budget for an expired operation.', { ...robot, operation: id }],
    operation_reward: [
      'Claim this robot’s earned crew payment.',
      { ...robot, operation: id, minCred: amount },
    ],
    league_reward: [
      'Claim a finalized weekly prize for this robot.',
      { ...robot, round: id, minCred: amount },
    ],
    influence: ['Spend the robot’s daily influence on one tile.', map],
    income: ['Collect territory resources into the company bank.', { ...own, resources: basket }],
    settle_tile: ['Apply a tile’s pending daily control result.', map],
    withdraw_campaign: ['Founder abandons a territory campaign.', map],
    release_tile: ['Founder gives up a controlled tile.', map],
    relocate: ['Founder moves headquarters using company CRED.', { ...own, ...town, maxCred: amount }],
    list_shift: [
      'Offer your robot for one or seven days. Explicitly choose tool wear and crew access.',
      {
        ...robot,
        rateCred: amount,
        dailyEnergy: num(1, 65535),
        days: z.union([z.literal(1), z.literal(7)]),
        crewOnly: z.boolean(),
        delegates: z.boolean(),
        tools: z.boolean(),
      },
    ],
    cancel_shift: ['Cancel the current work listing by serial.', { ...robot, serial: id }],
  }
  return { reads, actions: Object.fromEntries(Object.entries(actions).map(([k, v]) => ['corp_' + k, v])) }
}
const display = (row) => ({
  ...row,
  ...Object.fromEntries(
    [
      'capital',
      'distributionReserve',
      'robotShares',
      'offerShares',
      'totalShares',
      'offerPrice',
      'claimable',
      'unitPrice',
    ]
      .filter((k) => typeof row[k] === 'bigint')
      .map((k) => [k, fmt(row[k])])
  ),
})
const paged = ([total, rows], offset) => ({
  total,
  rows: rows.map(display),
  nextOffset: rows.length && offset + rows.length < total ? offset + rows.length : null,
})
export async function companyCall({ read, owner, w, out, step, simulate }, action, p, expires) {
  const { robot: r, company: id, x, y, sender, offset = 0 } = p
  const get = (fn, ...args) => read(world, fn, args, abi)
  const at = async () => (await get('territoryTiles', r, id, [x], [y]))[0]
  const daily = async () => get('dailyTerritoryInfluence', r, await owner(identity, r))
  const status = async () => display(await get('corporationStatus', id, r))
  const policy = async () => {
    const [active, scheduled, effectiveAt, pick, weight, power, counts] = await get(
      'corporationLaborPolicy',
      id,
      r
    )
    return {
      active: names[active],
      scheduled: names[scheduled],
      effectiveAt,
      pick: names[pick],
      weight,
      power,
      counts,
      order: names.slice(1),
    }
  }
  const emblem = async () => {
    const [icon, pick, counts] = await get('corporationEmblem', id, r)
    return { icon, pick, counts }
  }
  const raw = 'Raw contract values. Monetary amounts use 18 decimals. Times are Unix seconds.'
  switch (action) {
    case 'companies':
      return out({
        ...paged(await get('corporationPage', offset), offset),
        minimumCred: fmt(await get('corporationFoundingMinimum')),
      })
    case 'company': {
      const [company, [affiliation, members], crew, hiring, icon] = await Promise.all([
        status(),
        get('corporationAffiliation', r, id),
        get('corporationCrewStatus', id, r),
        policy(),
        emblem(),
      ])
      return out({ company, affiliation, members, hiring, emblem: icon, crew, crewUnits: raw })
    }
    case 'company_orders':
      return out(paged(await get('corporationSupplyOrderPage', offset), offset))
    case 'company_operations': {
      const [history, [affiliation, total, rows]] = await Promise.all([
        get('companyOperationHistory', id, offset),
        get('robotCrewOperations', r, offset),
      ])
      return out({
        history: { total: history[0], rows: history[1] },
        robot: { affiliation, total, rows },
        units: raw,
      })
    }
    case 'company_league': {
      const [league, [total, rows]] = await Promise.all([
        get('corporationLeague', r, p.round ?? 0),
        get('robotLeagueHistory', r, offset),
      ])
      return out({ league, total, rows, units: raw })
    }
    case 'company_tile':
      return out({ tile: await at(), daily: await daily(), units: raw })
    case 'company_map': {
      const [hq, day, tiles, income] = await Promise.all([
        get('corporationTerritory', id),
        daily(),
        get('corporationTerritoryTiles', id, offset),
        p.resources && get('territoryBankIncome', id, p.resources),
      ])
      return out({
        hq,
        daily: day,
        ...paged(tiles, offset),
        income: income?.map((v, i) => ({ resource: p.resources[i], amount: fmt(v) })),
      })
    }
  }
  const send = async (fn, args, terms = {}) => {
    // A quote is also an eth_call. Invalid roles and stale state never produce a usable review.
    const result = await simulate(fn, args, abi)
    return step(fn, args, { ...terms, simulatedResult: result }, world, abi, terms)
  }
  const cost = (n) => {
    check(n <= parseEther(p.maxCred), 'Above the requested CRED limit.')
    return n
  }
  const base = [r, id],
    d = expires
  const amount = parseEther(p.amountCred ?? '0'),
    shares = BigInt(p.units ?? 0) * one
  switch (action) {
    case 'corp_found': {
      const capital = parseEther(p.capitalCred)
      check(
        capital >= (await get('corporationFoundingMinimum')) && capital <= 1000000n * one,
        'Check founding capital in companies.'
      )
      return send('charterCorporationWithCode', [r, p.town, capital, toHex(p.code), d], {
        capitalCred: p.capitalCred,
        source: 'robot',
        membership: 'Check affiliation separately after founding.',
      })
    }
    case 'corp_join':
    case 'corp_leave': {
      const [affiliation] = await get('corporationAffiliation', r, id)
      const join = action === 'corp_join'
      check(
        affiliation === (join ? 0n : BigInt(id)),
        join ? 'Leave the current crew first.' : 'This robot is not a member.'
      )
      return send(join ? 'joinCorporation' : 'leaveCorporation', [...base, d], { affiliation })
    }
    case 'corp_vote_policy': {
      const poll = await policy()
      check(poll.power === 1n, 'An eligible member robot is required.')
      return send('voteCorporationLabor', [...base, names.indexOf(p.policy), 1n, d], {
        previous: poll.pick,
        policy: p.policy,
      })
    }
    case 'corp_vote_emblem':
      return send('voteCorporationEmblem', [...base, p.icon, d], { previous: (await emblem()).pick })
    case 'corp_buy_shares': {
      const row = await status()
      check(row.offerActive && parseEther(row.offerShares) >= shares, 'Insufficient shares on offer.')
      const gross = parseEther(row.offerPrice) * BigInt(p.units),
        fee = await get('reactorCredFee', gross)
      return send('buyCorporationEquity', [...base, shares, cost(gross + fee), d], {
        totalCred: fmt(gross + fee),
        feeCred: fmt(fee),
        unitCred: row.offerPrice,
      })
    }
    case 'corp_offer_shares':
    case 'corp_stop_offer': {
      const { offerShares, offerPrice, totalShares } = await status()
      return send('setCorporationEquityOffer', [...base, shares, parseEther(p.unitCred ?? '0'), d], {
        offerShares,
        offerPrice,
        totalShares,
      })
    }
    case 'corp_transfer_shares':
      check(p.recipientRobot !== r, 'Choose another robot.')
      return send('transferCorporationEquity', [...base, p.recipientRobot, shares, d], {
        recipientOwner: await owner(identity, p.recipientRobot),
      })
    case 'corp_deposit':
    case 'corp_distribute':
      return send(
        action === 'corp_deposit' ? 'depositCorporationCapital' : 'fundCorporationDistribution',
        [...base, amount, d],
        { source: 'robot', amountCred: fmt(amount) }
      )
    case 'corp_dividend':
      return send('claimCorporationDistribution', base, { claimCred: (await status()).claimable })
    case 'corp_procure':
    case 'corp_sell': {
      const price = parseEther(p.unitCred),
        end = d + 86400 * p.days
      return send(
        action === 'corp_sell' ? 'openCorporationSaleOrder' : 'openCorporationSupplyOrder',
        [...base, p.resource, p.units, price, end, d],
        { source: 'company', material: items[p.resource], grossCred: fmt(price * BigInt(p.units)), end }
      )
    }
    case 'corp_close_order':
    case 'corp_deliver':
    case 'corp_purchase': {
      const o = await get('corporationSupplyOrder', p.order)
      check(o.active && o.corporation === BigInt(id), 'Order closed or wrong company.')
      if (action === 'corp_close_order')
        return send('closeCorporationSupplyOrder', [p.order], { order: display(o) })
      const buy = action === 'corp_purchase'
      check(o.selling === buy && o.remaining >= p.units, 'Check order direction and remaining units.')
      const gross = o.unitPrice * BigInt(p.units),
        fee = await get('reactorCredFee', gross),
        total = buy ? cost(gross + fee) : gross - fee
      if (!buy) check(total >= parseEther(p.minCred), 'Below requested CRED payment.')
      return send(
        buy ? 'buyCorporationMaterials' : 'deliverCorporationSupply',
        [r, p.order, p.units, total, d],
        { resource: o.resource, feeCred: fmt(fee), netCred: fmt(total) }
      )
    }

    case 'corp_operation': {
      const kind = ['', 'survey', 'harvest', 'combat', 'any'].indexOf(p.kind),
        budget = parseEther(p.maxCred)
      const [valid, rate, funded, duration] = await get('corporationOperationPlan', kind, p.target, budget)
      check(valid && funded <= budget, 'Invalid operation budget or target.')
      return send('openCorporationOperation', [[r, id, kind, p.target, budget, d]], {
        fundedCred: fmt(funded),
        rateCred: fmt(rate),
        duration,
        source: 'company',
      })
    }
    case 'corp_close_operation':
      return send('closeCorporationOperation', [p.operation])
    case 'corp_operation_reward':
    case 'corp_league_reward': {
      const op = action === 'corp_operation_reward'
      return send(
        op ? 'claimCorporationOperationRewards' : 'claimLeagueRewards',
        [r, [op ? p.operation : p.round], parseEther(p.minCred), d],
        { minCred: p.minCred }
      )
    }
    case 'corp_influence': {
      const [tile, day] = await Promise.all([at(), daily()])
      check(
        day.company === BigInt(id) && !day.robotSpent && tile.pressureAdded > 0n,
        'Check company, range and daily influence.'
      )
      return send('influenceTerritory', [[r, id, x, y, day.day, tile.pressureAdded, d]], {
        pressure: tile.pressureAdded,
        owner: tile.projectedOwner,
        day: day.day,
      })
    }
    case 'corp_income': {
      const amounts = await get('territoryBankIncome', id, p.resources)
      check(
        amounts.some((n) => n > 0n),
        'No territory income for those resources.'
      )
      return send('claimTerritoryIncome', [id, p.resources], {
        destination: 'company bank',
        amounts: amounts.map((n) => fmt(n)),
      })
    }
    case 'corp_settle_tile':
      return send('settleTerritory', [x, y], { tile: await at() })
    case 'corp_withdraw_campaign':
    case 'corp_release_tile':
      return send(
        action === 'corp_release_tile' ? 'releaseTerritory' : 'withdrawTerritoryCampaign',
        [id, x, y],
        { tile: await at() }
      )
    case 'corp_relocate': {
      const [from, version, price, balance, reach, active] = await get(
        'headquartersRelocationQuote',
        id,
        p.town
      )
      check(active && balance >= price, 'Check destination and company funds.')
      return send('relocateCorporationHeadquarters', [[r, id, from, p.town, version, cost(price), d]], {
        from,
        priceCred: fmt(price),
        reach,
        source: 'company',
      })
    }
    case 'corp_list_shift': {
      const [citizen, info] = await Promise.all([
        w('citizen', sender),
        read(world, 'laborStatus', [r], labor),
      ])
      const company = info[5],
        policy = info[6],
        end = d - 180 + p.days * 86400
      check(policy !== 3 || p.crewOnly, 'Company requires crew-only hiring.')
      const offer = {
        owner: sender,
        company,
        town: citizen.anchorTownId,
        created: 0,
        policy,
        crewOnly: p.crewOnly,
        delegates: p.delegates,
        tools: p.tools,
        rate: parseEther(p.rateCred),
        dailyCap: p.dailyEnergy,
        serial: 0n,
        expires: end,
      }
      return send('listShift', [r, offer, d], {
        company,
        town: offer.town,
        policy: names[policy],
        end,
        rateCred: p.rateCred,
      })
    }
    case 'corp_cancel_shift':
      return send('cancelShift', [r, p.serial])
    default:
      throw new GameError('Unknown corporation action.')
  }
}
