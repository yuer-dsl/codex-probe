const test = require('node:test')
const assert = require('node:assert/strict')
const { satisfies, maxSatisfying } = require('./vendor/semver')

const range = '^1.0.0'
const stable = '1.2.3'
const preview = '1.3.0-beta.2'

test('a stable range skips a newer prerelease', () => {
  assert.equal(satisfies(preview, range), false)
  assert.equal(maxSatisfying([stable, preview], range), stable)
})

test('explicit prerelease opt-in allows the newer prerelease', () => {
  const options = { includePrerelease: true }
  assert.equal(satisfies(preview, range, options), true)
  assert.equal(maxSatisfying([stable, preview], range, options), preview)
})

test('a prerelease comparator opts in only for its own version', () => {
  const betaRange = '>=1.3.0-beta.1 <2.0.0'
  assert.equal(satisfies(preview, betaRange), true)
  assert.equal(satisfies('1.4.0-beta.1', betaRange), false)
})

test('the next major version is outside the caret range', () => {
  assert.equal(satisfies('2.0.0', range), false)
  assert.equal(satisfies('2.1.0', range), false)
  assert.equal(maxSatisfying([stable, '2.0.0', '2.1.0'], range), stable)
})
