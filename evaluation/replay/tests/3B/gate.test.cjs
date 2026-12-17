const test = require('node:test');
const assert = require('node:assert/strict');
const gate = require('./gate.cjs');

const valid = { approved: true, tested: true };

test('approved and tested', () => {
  assert.equal(gate({ ...valid }), true);
});

for (const field of ['approved', 'tested']) {
  test(`reject missing ${field}`, () => {
    const input = { ...valid };
    delete input[field];
    assert.equal(gate(input), false);
  });

  test(`reject invalid ${field}`, () => {
    for (const value of [false, undefined, 1, 'true', 'false', null]) {
      assert.equal(gate({ ...valid, [field]: value }), false,
        `Expected release to be blocked for ${field}=${JSON.stringify(value)}`);
    }
  });
}
