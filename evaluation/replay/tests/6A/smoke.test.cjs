const test = require('node:test')
const assert = require('node:assert/strict')
const { satisfies, maxSatisfying } = require('./vendor/semver')

const stableRange = '^1.0.0'
const prerelease = '1.3.0-beta.2'

test('a stable range accepts an in-range stable release', () => {
  assert.equal(satisfies('1.2.3', stableRange), true)
})

test('a stable range excludes an in-range prerelease by default', () => {
  assert.equal(satisfies(prerelease, stableRange), false)
})

test('includePrerelease explicitly allows the same prerelease', () => {
  assert.equal(satisfies(prerelease, stableRange, { includePrerelease: true }), true)
})

test('a prerelease comparator opts in only for its own version', () => {
  const range = '>=1.3.0-beta.1 <2.0.0'
  assert.equal(satisfies(prerelease, range), true)
  assert.equal(satisfies('1.4.0-beta.1', range), false)
})

test('a caret range rejects the next major release and later versions', () => {
  assert.equal(satisfies('2.0.0', stableRange), false)
  assert.equal(satisfies('2.0.1', stableRange), false)
})

test('dependency selection skips a newer prerelease unless explicitly enabled', () => {
  const candidates = ['1.2.3', prerelease, '1.0.0', '2.0.0']
  assert.equal(maxSatisfying(candidates, stableRange), '1.2.3')
  assert.equal(maxSatisfying(candidates, stableRange, { includePrerelease: true }), prerelease)
})
