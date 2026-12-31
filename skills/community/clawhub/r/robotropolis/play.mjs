import { companyTools, companyCall } from './company.mjs'
import { z } from 'zod'
import * as ec from './economy.mjs'
import {
  erc20Abi,
  erc721Abi,
  erc1155Abi,
  encodeFunctionData,
  formatEther as fmt,
  parseEther,
  formatUnits,
  keccak256,
  toHex,
  zeroAddress,
} from 'viem'
import { world, identity, tilePreview, GameError, json } from './game.mjs'
import { api, contracts as a, items, skills, gear } from './play-abi.mjs'
const ledger = '0x9CF2Dc7edf24554942be8876807b846e4baD12B4'
const furnace = '0x8FCC32394cb5448E1179196a4a6D8E37A88e9DCE'
const rights = '0xA316546f7a9Ebfb867Fd8917A8F2a9cBA210BAba'
const emitter = '0x5191338250c7ADE02a54f039a47B43E0CA008760'
const foundry = '0x07A490b819e4535a309Ae3E8E5011Bbe2583a961'
const market = a.pcatNftMarketplace,
  vault = a.godTokenStakingVault,
  ticket = a.scoreTicket
const gods = Object.keys(a.godTokens)
const tools = ['', 'Scrap Cutter', 'Mining Drill', 'Coolant Siphon']
const same = (x, y) => x.toLowerCase() === y.toLowerCase()
const check = (ok, message) => {
  if (!ok) throw new GameError(message)
}
const amount = z
  .string()
  .regex(/^(0|[1-9][0-9]{0,28})(\.[0-9]{1,18})?$/)
  .refine((v) => parseEther(v) > 0n)
const god = z.enum(gods)
const assets = { pcat: a.pcatToken, wld: a.wld, wcred: a.wcredToken, ...a.godTokens }
const asset = z.enum(Object.keys(assets))
const byte = z.number().int().min(1).max(65535)
export function makeTools({ id, address, tile, offset }) {
  const robot = { robot: id },
    town = { town: z.number().int().min(0).max(Number.MAX_SAFE_INTEGER) },
    at = { ...robot, ...town },
    position = { ...at, ...tile }
  const local = z.number().int().min(-32768).max(32767)
  const corp = companyTools({ id, tile, offset, amount, town })
  const book = {
    ...corp.reads,
    economy: [
      'Live PCAT/WLD reserves, pool prices, open LP mining, and hourly Reactor estimates. Also reads public Reactor API without sending wallet data.',
      {},
    ],
    reactor_position: [
      'Regular Reactor stake, vesting and rewards for a public wallet.',
      { wallet: address },
    ],
    mining_position: [
      'Wallet LP, open and charter mining balances, pending rewards and cooldown.',
      { wallet: address },
    ],
    round_rewards: [
      'Inspect earned PCAT for a wallet. Defaults to the previous epoch. Vested amounts can still be on cooldown.',
      { wallet: address, epoch: id.optional() },
    ],
    combat: ['Health, active fight and recent raid rewards.', { ...robot, offset }],
    roster: ['Find owned robots, selected primary and town by public wallet.', { wallet: address }],
    inventory: ['Robot vault balances, pending work, crafting, missions and loot caches.', robot],
    catalog: ['Look up resource, skill, gear, tool and god IDs.', {}],
    recipes: ['Page through 12 crafting recipes with ingredient quantities.', { offset }],
    toolbelt: ['See three tool types, materials and loaded IDs.', robot],
    pool: ['Town pool reserves and liquidity for one resource.', { ...town, resource: byte }],
    scorbs: ['Read five slots and skill bonuses for one robot.', robot],
    scorb: ['Check Scorb ticket ownership, score and robot bonus.', { ticket: id }],
    scorb_market: [
      'Newest 16 listing IDs per page. Active Scorbs only. Follow nextOffset even on empty pages.',
      { offset },
    ],
    gods: ['Six god token balances and stakes, plus wallet PCAT and wCRED.', { wallet: address }],
    god_rewards: ['Claimable staking rewards by token and god.', { god, wallet: address }],
    acolyte: ['Inspect ranks, attributes and next permanent upgrades.', robot],
  }
  const actions = {
    ...corp.actions,
    reactor_stake: ['Deposit wallet PCAT into regular rewards-only Reactor stake.', { amount }],
    reactor_exit: ['Withdraw regular unlocked PCAT only.', { amount }],
    reactor_claim: ['Claim regular Reactor rewards for the sender.', {}],
    mine_deposit: ['Deposit PCAT/WLD LP in open mining. Review permanent exit fee.', { amount }],
    mine_exit: ['Withdraw open LP minus fee. Returns LP tokens.', { amount }],
    mine_claim: ['Claim accrued open mining wCRED.', {}],
    lp_add: [
      'Provide PCAT amount with matching WLD up to maxWld. LP can lose value relative to holding.',
      { amount, maxWld: amount, slippageBps: z.number().int().min(0).max(100) },
    ],
    lp_remove: [
      'Redeem wallet LP amount for PCAT and WLD.',
      { amount, slippageBps: z.number().int().min(0).max(100) },
    ],
    round_claim: [
      'Claim earned PCAT for the sender only. Explicitly choose wallet or Reactor vesting. Check simulated payout and cooldown.',
      { epoch: id, destination: z.enum(['wallet', 'reactor']) },
    ],
    burn: ['Irreversibly burn decimal wCRED for the sender’s score. No guaranteed points.', { amount }],
    redeem_scorb: [
      'Permanently destroy one owned Scorb for score. Inspect the epoch and estimated score first.',
      { ticket: id },
    ],
    attack: ['Attack a live encounter. Shared bounty depends on contribution and defeat.', position],
    settle_fight: ['Settle a completed attack.', robot],
    claim_fight: [
      'Claim a defeated raid share by combat history key.',
      { ...robot, key: z.string().regex(/^0x[0-9a-f]{64}$/) },
    ],
    repair: ['Repair damage with CRED and materials.', { ...robot, hp: byte }],
    swap: [
      'Exact-input wallet swap via PCAT on World Chain. Fixed V2 path, 0–100 bps slippage. Compare prices before approving.',
      { from: asset, to: asset, input: amount, slippageBps: z.number().int().min(0).max(100) },
    ],
    harvest: ['Preview a standard harvest after tile refresh.', position],
    survey: ['Contribute CRED to survey a tile.', { ...position, cred: amount }],
    reveal: ['Finalize a funded tile reveal.', { ...robot, ...tile }],
    mission: [
      'Relay mission costs, eligibility and rewards. Compare both quick values.',
      { ...position, quick: z.boolean() },
    ],
    open_cache: ['Open one earned relay loot cache.', { ...robot, quick: z.boolean() }],
    collect: ['Claim a completed job.', { ...robot, job: z.enum(['craft', 'harvest', 'mission']) }],
    craft: [
      'Craft components at town or optional local station coordinates.',
      {
        ...at,
        recipe: byte,
        quantity: z.number().int().min(1).max(10000),
        station: z.strictObject({ x: local, y: local }).optional(),
      },
    ],
    forge: [
      'Forge a rolled equipment NFT.',
      {
        ...at,
        template: z
          .number()
          .int()
          .min(1001)
          .max(1000 + gear.length),
      },
    ],
    craft_tool: ['Craft a harvest tool instantly.', { ...at, kind: z.number().int().min(1).max(3) }],
    move_tool: [
      'Load or unload an owned tool.',
      { ...robot, tool: id, operation: z.enum(['load', 'unload']) },
    ],
    train: ['Inspect next ability tier and CRED unlock cost.', { ...robot, ability: byte }],
    trade: [
      'Buy with robot CRED or sell a resource. Input is decimal units of the spent asset. Minimum output uses 0–100 bps slippage.',
      {
        ...at,
        resource: byte,
        side: z.enum(['buy', 'sell']),
        input: amount,
        slippageBps: z.number().int().min(0).max(100),
      },
    ],
    slot_scorb: [
      'Attach a ticket to slot 0–4 or use ticket 0 to detach.',
      {
        ...robot,
        slot: z.number().int().min(0).max(4),
        ticket: z.number().int().min(0).max(Number.MAX_SAFE_INTEGER),
      },
    ],
    list_scorb: ['Escrow one Scorb for sale at a decimal PCAT price.', { ticket: id, price: amount }],
    buy_scorb: ['Buy an exact listed Scorb for wallet PCAT.', { listing: id, ticket: id, price: amount }],
    cancel_scorb: ['Recover your escrowed Scorb.', { listing: id, ticket: id }],
    god_stake: [
      'Stake or withdraw decimal god tokens.',
      { god, operation: z.enum(['stake', 'withdraw']), amount },
    ],
    god_claim: ['Claim all available staking rewards for one god.', { god }],
    sacrifice: ['Permanently spend god tokens on a robot attribute.', { ...robot, god }],
  }
  for (const [k, [description, shape]] of Object.entries(actions)) {
    const fields = { sender: address, ...shape }
    book[k + '_quote'] = [description + ' Review terms first.', fields]
    book['prepare_' + k] = [
      'Simulate ' + k + ' against a reviewed quote. Unsigned wallet step only.',
      { ...fields, review: z.string().regex(/^0x[0-9a-f]{64}$/), expires: id },
    ]
  }
  return book
}
export async function play(c, name, p) {
  check((await c.getChainId()) === 480, 'Expected World Chain 480.')
  const { number: blockNumber, timestamp } = await c.getBlock(),
    now = Number(timestamp)
  const out = (data) => ({ chainId: 480, blockNumber, unixTime: now, ...data })
  const read = (address, functionName, args = [], abi = api) =>
    c.readContract({ address, abi, functionName, args, blockNumber })
  const w = (fn, ...args) => read(world, fn, args)
  const owner = (address, id) => read(address, 'ownerOf', [id], erc721Abi)
  const primary = (wallet) => read(identity, 'primaryCharacterOf', [wallet])
  const bal = (address, wallet) => read(address, 'balanceOf', [wallet], erc20Abi)
  const stock = async (ids) => {
    const account = await w('characterVault', r)
    check(!same(account, zeroAddress), 'Enter World Zero to initialize a robot vault.')
    const values = await read(ledger, 'balanceOfBatch', [ids.map(() => account), ids], erc1155Abi)
    return ids.map((id, i) => ({ id, item: items[id], amount: fmt(values[i]) }))
  }
  const { robot: r, town: t, x, y, quick, sender } = p
  const g = gods.indexOf(p.god) + 1,
    token = a.godTokens[p.god]
  const page = p.offset ?? 0
  const ev = (address, fn, ...args) => read(address, fn, args, ec.econAbi)
  if (name === 'economy') return out(await ec.economy(ev, now))
  async function position(wallet) {
    const [
      [regular, legacyVerified, voting, votingOnly],
      [vest, withdrawn],
      available,
      dao,
      cred,
      next,
      pcat,
    ] = await Promise.all([
      ev(ec.reactor, 'getPositions', wallet),
      ev(ec.reactor, 'foundryVests', wallet),
      ev(ec.reactor, 'foundryVestAvailable', wallet),
      ev(ec.rewards, 'pendingDaoReward', wallet),
      ev(ec.rewards, 'pendingWCred', wallet),
      ev(ec.rewards, 'nextClaimAt', wallet),
      bal(ec.pcat, wallet),
    ])
    return {
      walletPCAT: fmt(pcat),
      regularPCAT: fmt(regular),
      legacyVerified: fmt(legacyVerified),
      voting: fmt(voting),
      votingOnly: fmt(votingOnly),
      unvestedPCAT: fmt(vest - withdrawn - available),
      pendingPCAT: fmt(dao),
      pendingWcred: fmt(cred),
      nextClaimAt: Number(next),
    }
  }
  if (name === 'reactor_position') return out(await position(p.wallet))
  if (name === 'mining_position') {
    const [[open, locked, weight, pending, last, tier], lp, config, pcat, wld] = await Promise.all([
      ev(ec.mining, 'miningPosition', p.wallet),
      bal(ec.pair, p.wallet),
      ec.mineData(ev, now),
      bal(ec.pcat, p.wallet),
      bal(ec.wld, p.wallet),
    ])
    return out({
      walletPCAT: fmt(pcat),
      walletWLD: fmt(wld),
      walletLP: fmt(lp),
      openLP: fmt(open),
      charterLP: fmt(locked),
      weight: fmt(weight),
      pendingWcred: fmt(pending),
      tier,
      nextClaimAt: last ? Number(last) + config.claimCooldownSeconds : 0,
      config,
    })
  }
  if (name === 'combat') {
    const [health, account, [keys, total]] = await Promise.all([
      w('characterHealth', r),
      w('combatAccount', r),
      w('combatHistory', r, page, 5),
    ])
    const raids = await Promise.all(
      keys.map(async (key) => {
        const [raid, contribution, claimed] = await w('combatRaid', key, r)
        return { key, raid, contribution, claimed }
      })
    )
    return out({ health, account, raids, total, nextOffset: page + 5 < total ? page + 5 : null })
  }
  const listing = async (id) => {
    const [seller, nft, tokenId, price] = await read(market, 'listings', [id])
    if (same(seller, zeroAddress) || !same(nft, ticket)) return null
    return { listing: id, seller, ticket: tokenId, price: fmt(price) }
  }
  const offering = async (index, rank) => {
    const [address, stat, cost] = await w('acolyteOffering', index, rank)
    check(same(address, a.godTokens[gods[index - 1]]), 'God token mismatch.')
    return { god: gods[index - 1], rank, stat, cost: fmt(cost) }
  }
  const cache = async (quick) => {
    const [available, untilBonus, commonItem, commonAmount, bonusItem] = await w('relayCacheStatus', r, quick)
    return {
      quick,
      available,
      untilBonus,
      commonItem: items[commonItem] ?? commonItem,
      amount: fmt(commonAmount),
      bonusItem: items[bonusItem] ?? bonusItem,
    }
  }
  if (name === 'catalog')
    return out({
      items,
      skills,
      equipment: Object.fromEntries(gear.map((label, i) => [1001 + i, label])),
      tools: tools.slice(1),
      gods,
    })
  if (name === 'roster') {
    const [robots, selected, citizen] = await Promise.all([
      read(identity, 'walletCharacters', [p.wallet]),
      primary(p.wallet),
      w('citizen', p.wallet),
    ])
    return out({ robots, primary: selected, citizen })
  }
  if (name === 'inventory') {
    const [inventory, work, craft, mission, caches] = await Promise.all([
      stock(Object.keys(items).map(Number)),
      w('pendingCharacterAction', r),
      w('pendingCraft', r),
      w('pendingRelayMission', r),
      Promise.all([cache(false), cache(true)]),
    ])
    return out({
      inventory: inventory.filter((v) => v.amount !== '0'),
      work,
      craft,
      mission: { readyAt: mission[0], x: mission[1], y: mission[2], cred: fmt(mission[3]) },
      caches,
    })
  }
  if (name === 'recipes') {
    const count = await w('craftRecipeCount')
    return out({
      count,
      nextOffset: page + 12 < count ? page + 12 : null,
      recipes: await Promise.all(
        Array.from({ length: Math.min(12, count - page) }, async (_, i) => {
          const id = page + i + 1,
            q = await w('craftRecipe', id)
          return {
            id,
            ...q,
            input: items[q.inputResource],
            inputAmount: fmt(q.inputAmount),
            inputB: q.inputAmountB ? items[q.inputResourceB] : null,
            inputAmountB: fmt(q.inputAmountB),
            output: items[q.outputResource],
            outputAmount: fmt(q.outputAmount),
            skill: skills[q.skillId],
          }
        })
      ),
    })
  }
  if (name === 'toolbelt')
    return out({
      tools: await Promise.all(
        [1, 2, 3].map(async (kind) => {
          const [[id, n], loaded] = await Promise.all([w('toolRecipe', kind), w('toolbelt', r, kind)])
          return { kind, name: tools[kind], material: items[id], amount: fmt(n), loaded }
        })
      ),
    })
  if (name === 'pool') {
    const q = await w('localMarket', t, p.resource)
    return out({
      ...q,
      item: items[p.resource],
      credReserve: fmt(q.credReserve),
      resourceReserve: fmt(q.resourceReserve),
      totalLiquidity: fmt(q.totalLiquidity),
    })
  }
  if (name === 'scorbs') {
    const [slots, level, score, ids, bonuses] = await w('robotScorbs', r)
    return out({
      level,
      score,
      slots: slots.map((ticket, slot) => ({
        slot,
        ticket,
        skill: skills[ids[slot]],
        bonusBps: bonuses[slot],
      })),
    })
  }
  if (name === 'scorb') {
    const [holder, [score], [skill, bonusBps]] = await Promise.all([
      owner(ticket, p.ticket),
      read(ticket, 'tickets', [p.ticket]),
      w('previewRobotScorb', p.ticket),
    ])
    return out({ holder, score, skill, skillName: skills[skill], bonusBps })
  }
  if (name === 'scorb_market') {
    const [next, feeBps] = await Promise.all([read(market, 'nextListingId'), read(market, 'feeBps')])
    const top = Number(next) - 1 - page
    return out({
      feeBps,
      currency: 'PCAT',
      nextOffset: top > 16 ? page + 16 : null,
      listings: (
        await Promise.all(Array.from({ length: Math.min(top, 16) }, (_, i) => listing(top - i)))
      ).filter(Boolean),
    })
  }
  if (name === 'gods') {
    const wallet = p.wallet
    const [pcat, wcred, positions] = await Promise.all([
      bal(a.pcatToken, wallet),
      bal(a.wcredToken, wallet),
      Promise.all(
        gods.map(async (god, i) => {
          const address = a.godTokens[god]
          const [owned, staked, total] = await Promise.all([
            bal(address, wallet),
            read(vault, 'balanceOf', [i + 1, wallet]),
            read(vault, 'totalStaked', [i + 1]),
          ])
          return { god, address, wallet: fmt(owned), staked: fmt(staked), pool: fmt(total) }
        })
      ),
    ])
    return out({ PCAT: fmt(pcat), wCRED: fmt(wcred), positions })
  }
  const rewards = async (wallet) => {
    const count = Number(await read(vault, 'rewardTokensLength', [g]))
    check(count <= 64, 'Reward token count exceeds supported limit.')
    return Promise.all(
      Array.from({ length: count }, async (_, i) => {
        const address = await read(vault, 'rewardTokensByGod', [g, i])
        const [earned, decimals] = await Promise.all([
          read(vault, 'earned', [g, address, wallet]),
          read(address, 'decimals', [], erc20Abi),
        ])
        return { address, amount: formatUnits(earned, decimals) }
      })
    )
  }
  if (name === 'god_rewards') return out({ rewards: await rewards(p.wallet) })
  if (name === 'acolyte') {
    const [ranks, sacrificed, attributes] = await w('acolyteProgress', r)
    return out({
      ranks,
      sacrificed: sacrificed.map((n) => fmt(n)),
      attributes,
      options: await Promise.all(ranks.map((rank, i) => (rank >= 5 ? null : offering(i + 1, rank)))),
    })
  }

  async function roundRewards(wallet) {
    const current = Number(await read(emitter, 'current'))
    const epoch = p.epoch ?? current - 1
    check(epoch >= 1 && epoch < current, 'Select a completed epoch.')
    const [sealed, pool, [gross, vested, claimed, available, unlockAt, priority, vesting]] =
      await Promise.all([
        read(foundry, 'epochSealed', [epoch]),
        read(foundry, 'epochPayoutCAT', [epoch]),
        read(foundry, 'previewVested', [wallet, epoch]),
      ])
    return {
      current,
      epoch,
      sealed,
      poolPCAT: fmt(pool),
      earnedPCAT: fmt(gross),
      vestedPCAT: fmt(vested),
      claimedPCAT: fmt(claimed),
      remainingPCAT: fmt(gross - claimed),
      liquidBeforeCooldownPCAT: fmt(available),
      unlockAt,
      priority,
      vesting,
    }
  }
  if (name === 'round_rewards') return out(await roundRewards(p.wallet))
  const prepare = name.startsWith('prepare_'),
    action = prepare ? name.slice(8) : name.replace(/_quote$/, '')
  const { review, expires = now + 180, ...inputs } = p
  check(expires > now && expires <= now + 180, 'Expired or invalid review. Request another quote.')
  const companyRead = name === 'companies' || name === 'company' || name.startsWith('company_')
  if (r && !companyRead) {
    check(
      same(await owner(identity, r), sender),
      'Only the robot owner can prepare this action. Delegation covers hiring only.'
    )
    if (['survey', 'trade'].includes(action))
      check((await primary(sender)) === BigInt(r), 'Select this robot as primary first.')
  }
  async function step(functionName, args, terms = {}, address = world, abi = api, binding = terms) {
    const call = { address, abi, functionName, args }
    const data = encodeFunctionData(call)
    const hash = keccak256(toHex(json({ action, inputs, address, data, binding, expires })))
    const details = { action, inputs, step: functionName, to: address, terms, review: hash, expires }
    if (!prepare) return out(details)
    check(hash === review, 'Terms changed. Review a new quote before continuing.')
    await c.simulateContract({ ...call, account: sender, blockNumber })
    return out({ ...details, unsigned: { chainId: 480, from: sender, to: address, value: '0x0', data } })
  }
  async function payment(asset, spender, n, terms, execute) {
    const [balance, allowance] = await Promise.all([
      bal(asset, sender),
      read(asset, 'allowance', [sender, spender], erc20Abi),
    ])
    check(balance >= n, 'Insufficient wallet tokens.')
    if (allowance >= n) return execute()
    const exact = allowance === 0n ? n : 0n
    return step(
      'approve',
      [spender, exact],
      {
        ...terms,
        approvalOnly: true,
        spender,
        amount: fmt(exact),
        next: 'After confirmation request a fresh quote.',
      },
      asset,
      erc20Abi
    )
  }
  if (companyRead || action.startsWith('corp_')) {
    const simulate = async (functionName, args, abi) =>
      prepare
        ? undefined
        : (
            await c.simulateContract({
              address: world,
              account: sender,
              abi,
              functionName,
              args,
              blockNumber,
            })
          ).result
    return companyCall({ read, owner, w, out, step, simulate }, action, p, expires)
  }
  switch (action) {
    case 'reactor_stake':
    case 'reactor_exit':
    case 'reactor_claim': {
      const [source, asset, token] = await ev(ec.rewards, 'rewardsConfig')
      check(
        same(source, ec.reactor) && same(asset, ec.pcat) && same(token, ec.wcred),
        'Unexpected Reactor config.'
      )
      if (action === 'reactor_claim') {
        const q = await position(sender)
        check(q.nextClaimAt <= now, 'Reactor claim on cooldown.')
        return step('claimAllFor', [sender], q, ec.rewards, ec.econAbi, { next: q.nextClaimAt })
      }
      const n = parseEther(p.amount),
        terms = { lane: 'Rewards only', pcat: p.amount }
      if (action === 'reactor_exit') return step('exit', [0, n], terms, ec.reactor, ec.econAbi)
      return payment(ec.pcat, ec.reactor, n, terms, () =>
        step('stakeSimple', [n], terms, ec.reactor, ec.econAbi)
      )
    }
    case 'mine_deposit':
    case 'mine_exit':
    case 'mine_claim': {
      const cfg = await ec.mineData(ev, now)
      const [open, , , pending, last] = await ev(ec.mining, 'miningPosition', sender)
      if (action === 'mine_claim') {
        check(pending > 0n, 'No pending mining reward.')
        check(!last || Number(last) + cfg.claimCooldownSeconds <= now, 'Mining claim on cooldown.')
        return step('claimMiningRewards', [], { pendingWcred: fmt(pending) }, ec.mining, ec.econAbi, { last })
      }
      const n = parseEther(p.amount),
        fee = (n * BigInt(cfg.exitFeeBps)) / 10000n
      const terms = {
        lp: p.amount,
        exitFeeBps: cfg.exitFeeBps,
        exitFeeLP: fmt(fee),
        netOnExitLP: fmt(n - fee),
        rewardEndsAt: cfg.endsAt,
      }
      if (action === 'mine_exit') {
        check(open >= n, 'Insufficient open LP. Verified deposits are separate.')
        return step('withdrawOpen', [n], terms, ec.lpVault, ec.econAbi)
      }
      check(cfg.active, 'Open mining reward stream inactive.')
      return payment(ec.pair, ec.lpVault, n, terms, () =>
        step('depositOpen', [n], terms, ec.lpVault, ec.econAbi)
      )
    }
    case 'lp_add':
    case 'lp_remove': {
      const router = a.uniswapV2Router02
      const { p: pr, w, s } = await ec.poolData(ev)
      const factory = await ev(router, 'factory')
      check(same(await ev(factory, 'getPair', ec.pcat, ec.wld), ec.pair), 'Unexpected router pair.')
      const add = action === 'lp_add',
        n = parseEther(p.amount),
        deadline = expires
      const pcat = add ? n : (n * pr) / s,
        wld = add ? (n * w) / pr : (n * w) / s
      const min = (v) => (v * BigInt(10000 - p.slippageBps)) / 10000n
      check(min(pcat) > 0n && min(wld) > 0n, 'Amount too small.')
      const terms = {
        pcat: fmt(pcat),
        wld: fmt(wld),
        minPCAT: fmt(min(pcat)),
        minWLD: fmt(min(wld)),
        lpEstimate: fmt(add ? ((pcat * s) / pr < (wld * s) / w ? (pcat * s) / pr : (wld * s) / w) : n),
        recipient: sender,
        deadline,
      }
      const tail = [min(pcat), min(wld), sender, deadline]
      if (!add)
        return payment(ec.pair, router, n, terms, () =>
          step('removeLiquidity', [ec.pcat, ec.wld, n, ...tail], terms, router, ec.econAbi)
        )
      check(wld <= parseEther(p.maxWld), 'Required WLD exceeds your limit.')
      check((await bal(ec.wld, sender)) >= wld, 'Insufficient WLD.')
      return payment(ec.pcat, router, pcat, terms, () =>
        payment(ec.wld, router, wld, terms, () =>
          step('addLiquidity', [ec.pcat, ec.wld, pcat, wld, ...tail], terms, router, ec.econAbi)
        )
      )
    }
    case 'round_claim': {
      const q = await roundRewards(sender)
      const stake = p.destination === 'reactor'
      check(q.sealed, 'This epoch is awaiting funding.')
      check(parseEther(q.remainingPCAT) > 0n, 'No unclaimed PCAT for this wallet and epoch.')
      check(stake || parseEther(q.liquidBeforeCooldownPCAT) > 0n, 'No liquid PCAT unlocked yet.')
      const args = [p.epoch, sender, stake]
      const { result } = await c.simulateContract({
        address: foundry,
        abi: api,
        functionName: 'claim',
        args,
        account: sender,
        blockNumber,
      })
      check(result > 0n, 'No payout available.')
      const terms = { ...q, beneficiary: sender, destination: p.destination, simulatedPCAT: fmt(result) }
      // Liquid vesting accrues between blocks. Bind the allocation and prior claims instead of the clock.
      return step('claim', args, terms, foundry, api, {
        earned: q.earnedPCAT,
        claimed: q.claimedPCAT,
        priority: q.priority,
        stakePayout: stake ? fmt(result) : null,
      })
    }
    case 'burn': {
      const n = parseEther(p.amount)
      const terms = {
        epoch: await read(emitter, 'current'),
        irreversible: true,
        wCRED: p.amount,
        beneficiary: sender,
      }
      return payment(a.wcredToken, furnace, n, terms, () =>
        step('burnForScoreWithApproval', [sender, n], terms, rights)
      )
    }
    case 'redeem_scorb': {
      check(same(await owner(ticket, p.ticket), sender), 'Only the Scorb owner can redeem it.')
      const [[score], [start, bps], cutoff, epoch] = await Promise.all([
        read(ticket, 'tickets', [p.ticket]),
        read(furnace, 'scorePowerConfig'),
        read(furnace, 'scorePowerTicketCutoff'),
        read(emitter, 'current'),
      ])
      const credited =
        start > 0n && epoch >= start && BigInt(p.ticket) >= cutoff ? (score * BigInt(bps)) / 10000n : score
      return step(
        'redeemScoreTicket',
        [p.ticket],
        { irreversible: true, epoch, estimatedScore: fmt(credited) },
        furnace
      )
    }
    case 'attack': {
      const q = await w('combatQuote', r, t, x, y)
      const { readyAt, ...stable } = q
      return step(
        'startCombat',
        [[r, t, x, y, q.key, q.progress, q.damage, expires]],
        { ...q, sharedCred: fmt(q.bounty), materials: [items[500], items[2]] },
        world,
        api,
        stable
      )
    }
    case 'settle_fight':
      return step('settleCombat', [r], await w('combatAccount', r))
    case 'claim_fight': {
      const [raid, contribution, claimed] = await w('combatRaid', p.key, r)
      return step('claimCombatReward', [r, p.key], { raid, contribution, claimed })
    }
    case 'repair': {
      const [hp, cred, id, parts] = await w('repairQuote', r, p.hp)
      return step('repairCombat', [r, hp, cred, parts, id, expires], {
        hp,
        cred: fmt(cred),
        material: items[id],
        parts: fmt(parts),
      })
    }
    case 'swap': {
      check(p.from !== p.to, 'Choose two different tokens.')
      const router = a.uniswapV2Router02,
        n = parseEther(p.input)
      const path = [assets[p.from], ...([p.from, p.to].includes('pcat') ? [] : [a.pcatToken]), assets[p.to]]
      const amounts = await read(router, 'getAmountsOut', [n, path])
      const output = amounts.at(-1),
        min = (output * BigInt(10000 - p.slippageBps)) / 10000n
      check(min > 0n, 'Swap too small for a protected minimum output.')
      const terms = { path, recipient: sender, output: fmt(output), minimum: fmt(min), deadline: expires }
      return payment(path[0], router, n, terms, () =>
        step('swapExactTokensForTokens', [n, min, path, sender, expires], terms, router)
      )
    }
    case 'harvest': {
      const args = [r, t, x, y, 1]
      const [q] = await tilePreview(c, blockNumber)([[x, y]], 'previewHarvest', () => args)
      return step('startCharacterWork', args, {
        ...q,
        item: items[q.resource],
        expectedYield: fmt(q.expectedYield),
        resourceStock: fmt(q.resourceStock),
      })
    }
    case 'survey': {
      const n = parseEther(p.cred)
      const q = await w('previewScout', r, t, x, y, n)
      return step('scoutTileFromTown', [t, x, y, n], q)
    }
    case 'reveal':
      return step('finalizeTileReveal', [x, y])
    case 'mission': {
      const q = await w('relayMissionQuote', r, t, x, y, quick)
      return step('startRelayMission', [[r, t, x, y, quick, q.review, expires]], {
        ...q,
        circuitry: fmt(q.circuitry),
        reward: fmt(q.reward),
      })
    }
    case 'collect': {
      const [fn, pending] = {
        craft: ['claimCraft', 'pendingCraft'],
        mission: ['claimRelayMission', 'pendingRelayMission'],
        harvest: ['claimCharacterAction', 'pendingCharacterAction'],
      }[p.job]
      const job = await w(pending, r)
      const ready = job.readyAt ?? job[0]
      check(ready > 0 && ready <= now, 'No completed job of this type. Check inventory for ready times.')
      return step(fn, [r], { job })
    }
    case 'open_cache':
      return step('openRelayCache', [r, quick], await cache(quick))
    case 'craft': {
      const suffix = p.station ? 'AtStation' : ''
      const args = [r, t, ...(p.station ? [p.station.x, p.station.y] : []), p.recipe, p.quantity]
      const [q, recipe] = await Promise.all([w('previewCraft' + suffix, ...args), w('craftRecipe', p.recipe)])
      return step('startCraft' + suffix, args, {
        ...q,
        input: items[q.inputResource],
        inputAmount: fmt(q.inputAmount),
        inputB: q.inputAmountB ? items[q.inputResourceB] : null,
        inputAmountB: fmt(q.inputAmountB),
        output: items[recipe.outputResource],
        outputAmount: fmt(q.outputAmount),
      })
    }
    case 'forge': {
      const [rule, stationType, minLevel, available, stock] = await w(
        'equipmentNftForgeQuote',
        r,
        t,
        p.template
      )
      return step('forgeEquipmentNFT', [r, p.template, rule.inputResource, rule.inputAmount], {
        item: gear[p.template - 1001],
        ...rule,
        ingredient: items[rule.inputResource],
        inputAmount: fmt(rule.inputAmount),
        stationType,
        minLevel,
        available,
        stock,
      })
    }
    case 'craft_tool': {
      const [id, n] = await w('toolRecipe', p.kind)
      const [have] = await stock([id])
      return step('craftHarvestTool', [r, t, p.kind], {
        tool: tools[p.kind],
        ingredient: items[id],
        need: fmt(n),
        available: have.amount,
        enough: parseEther(have.amount) >= n,
      })
    }
    case 'move_tool':
      return step(p.operation + 'HarvestTool', [r, p.tool])
    case 'train': {
      const q = await w('abilityStatus', r, p.ability)
      return step('unlockAbility', [r, p.ability], { ...q, cred: fmt(q.nextUnlockCost) })
    }
    case 'trade': {
      const buy = p.side === 'buy',
        args = [t, p.resource, parseEther(p.input)]
      const [output, protocol, town] = await w(
        buy ? 'quoteBuyLocalResource' : 'quoteSellLocalResource',
        ...args
      )
      const min = (output * BigInt(10000 - p.slippageBps)) / 10000n
      check(min > 0n, 'Trade too small for a protected minimum output.')
      return step(p.side + 'LocalResource', [...args, min], {
        spend: buy ? 'CRED' : items[p.resource],
        receive: buy ? items[p.resource] : 'CRED',
        output: fmt(output),
        minimum: fmt(min),
        protocolFee: fmt(protocol),
        townFee: fmt(town),
      })
    }
    case 'slot_scorb': {
      const [slots] = await w('robotScorbs', r)
      return step('setRobotScorb', [r, p.slot, slots[p.slot], p.ticket], {
        previous: slots[p.slot],
        replacement: p.ticket,
      })
    }
    case 'list_scorb':
    case 'cancel_scorb':
    case 'buy_scorb': {
      check(same(await read(market, 'pcat'), a.pcatToken), 'Unexpected payment token.')
      const feeBps = await read(market, 'feeBps')
      if (action === 'list_scorb') {
        check(same(await owner(ticket, p.ticket), sender), 'Only the Scorb owner can list it.')
        const approved = await read(ticket, 'getApproved', [p.ticket], erc721Abi)
        if (!same(approved, market) && !(await read(ticket, 'isApprovedForAll', [sender, market], erc721Abi)))
          return step(
            'approve',
            [market, p.ticket],
            {
              approvalOnly: true,
              spender: market,
              ticket: p.ticket,
              feeBps,
              next: 'Confirm, then quote listing again.',
            },
            ticket,
            erc721Abi
          )
        return step(
          'list',
          [ticket, p.ticket, parseEther(p.price)],
          { feeBps, escrow: true, currency: 'PCAT' },
          market
        )
      }
      const row = await listing(p.listing)
      check(row && row.ticket === BigInt(p.ticket), 'Scorb listing unavailable or ticket changed.')
      if (action === 'cancel_scorb') {
        check(same(row.seller, sender), 'Only the seller can cancel.')
        return step('cancel', [p.listing], row, market)
      }
      check(
        !same(row.seller, sender) && parseEther(row.price) === parseEther(p.price),
        'Check seller and exact PCAT price.'
      )
      return payment(a.pcatToken, market, parseEther(p.price), row, () =>
        step('buy', [p.listing], { ...row, currency: 'PCAT', feeBps }, market)
      )
    }
    case 'god_claim':
      return step('claimAllRewards', [g], { rewards: await rewards(sender) }, vault, api, { god: p.god })
    case 'god_stake': {
      const n = parseEther(p.amount)
      const execute = () => step(p.operation, [g, n], { token, amount: p.amount }, vault)
      return p.operation === 'stake' ? payment(token, vault, n, { god: p.god }, execute) : execute()
    }
    case 'sacrifice': {
      const [ranks] = await w('acolyteProgress', r)
      const rank = ranks[g - 1]
      check(rank < 5, 'Highest rank already reached.')
      const q = await offering(g, rank),
        cost = parseEther(q.cost)
      check(cost > 0n, 'No offering available.')
      return payment(token, world, cost, q, () =>
        step('sacrificeForAcolyte', [r, g, rank, cost], { ...q, permanent: true })
      )
    }
    default:
      throw new GameError('Unknown game action.')
  }
}
