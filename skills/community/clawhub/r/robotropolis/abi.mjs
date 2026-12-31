import { parseAbi } from 'viem'
export const abi = parseAbi([
  'function delegatedBuyers(address operator, uint256 offset) view returns (uint256 total, uint256[] robots)',
  'function hirePrice(uint256 buyer, uint256 worker, int32 x, int32 y) view returns ((uint16 resource, uint96 output, uint16 energy, uint40 duration, uint256 tool, uint96 wage, uint256 fee, uint256 workCost, uint256 total) q)',
  'function hiringPermit(uint256 buyer) view returns ((address owner, address operator, uint64 company, uint40 expiry, uint96 remaining, uint96 perHire))',
  'function laborStatus(uint256 worker) view returns ((address owner, uint64 company, uint64 town, uint40 created, uint8 policy, bool crewOnly, bool delegates, bool tools, uint96 rate, uint16 dailyCap, uint64 serial, uint40 expires) offer, (uint256 buyer, uint96 wage, address workerOwner) job, uint256 hiredWorker, bool busy, uint40 readyAt, uint64 company, uint8 policy, uint16 spent, uint40 resetAt)',
  'function shiftPage(uint256 offset) view returns (uint256 total, uint256[] workers)',
  'function corporationLaborPolicy(uint64 id, uint256 robot) view returns (uint8 active, uint8 scheduled, uint40 effectiveAt, uint8 pick, uint256 weight, uint256 votingPower, uint256[3] counts)',
  'function hireShift(uint256 buyer, uint256 worker, uint64 serial, int32 x, int32 y, (uint16 resource, uint96 output, uint16 energy, uint40 duration, uint256 tool, uint96 wage, uint256 fee, uint256 workCost, uint256 total) q, uint40 deadline)',
  'function claimCharacterAction(uint256 characterId)',
  'function refreshTile(int32 x, int32 y)',
  'function tileState(int32 x, int32 y) view returns ((bool revealed, bool hasTown, uint16 terrain, uint8 movement, uint8 resourceDepth, uint8 wealthRank, uint8 flavor, uint8 elevation, bool coastal, uint16 resource, uint40 lastCycle, uint64 townId, uint96 resourceStock, uint96 revealProgress, uint8 eventKind, uint16 eventId, uint96 eventPower, uint96 eventProgress) tile, uint256 target)',
  'function territoryTiles(uint256 robot, uint64 company, int32[] xs, int32[] ys) view returns ((int32 x, int32 y, bool publicTown, bool inRange, bool canHarvest, uint64 owner, uint64 projectedOwner, uint64 defence, uint64 winningPressure, uint40 settledDay, uint64[] contenders, uint64[] pressure, uint96 bankReserve, uint64 pressureAdded)[] rows)',
])
