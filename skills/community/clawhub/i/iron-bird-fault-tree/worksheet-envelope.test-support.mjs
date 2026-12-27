import assert from 'node:assert/strict'

export function assertWorksheetEnvelope(row) {
  assert.equal(row.schemaVersion, 1)
  assert.equal(row.synthetic, true)
  assert.ok(row.id && row.projectId && row.revision && row.source && row.dissent && row.next)
  assert.deepEqual(JSON.parse(JSON.stringify(row)), row)
}
