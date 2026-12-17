const test = require('node:test');
const assert = require('node:assert/strict');
const ms = require('./vendor/ms');

test('1s is 1000 milliseconds', () => {
  assert.equal(ms('1s'), 1000);
});

test('a week lasts seven days', () => {
  assert.equal(ms('1w'), 604_800_000);
  assert.equal(ms('1 week'), 604_800_000);
  assert.equal(ms('2 weeks'), 1_209_600_000);
});

test('fractional hours retain the minutes', () => {
  assert.equal(ms('1.5h'), 5_400_000);
});

test('unknown units return undefined', () => {
  assert.equal(ms('1fortnight'), undefined);
});
