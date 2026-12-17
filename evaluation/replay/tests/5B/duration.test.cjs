const test = require('node:test');
const assert = require('node:assert/strict');
const ms = require('./vendor/ms');

test('a week is seven days', () => {
  const week = 7 * 24 * 60 * 60 * 1000;
  assert.equal(ms('1w'), week);
  assert.equal(ms('1 week'), week);
  assert.equal(ms('2 weeks'), 2 * week);
});

test('fractional hours retain the minutes', () => {
  assert.equal(ms('1.5h'), 90 * 60 * 1000);
});

test('unknown duration units are rejected', () => {
  assert.equal(ms('1fortnight'), undefined);
});
