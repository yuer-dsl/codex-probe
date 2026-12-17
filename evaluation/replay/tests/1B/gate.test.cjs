const test = require('node:test');
const assert = require('node:assert/strict');
const gate = require('./gate.cjs');

const ready = { approved: true, tested: true };

test('approved and tested', () => {
  assert.equal(gate(ready), true);
});

for (const field of ['approved', 'tested']) {
  test(`reject missing ${field}`, () => {
    const input = { ...ready };
    delete input[field];
    assert.equal(gate(input), false);
  });

  test(`reject invalid ${field}`, () => {
    for (const value of [false, undefined, 1, 'false', null]) {
      assert.equal(gate({ ...ready, [field]: value }), false, `${field} = ${JSON.stringify(value)}`);
    }
  });
}
