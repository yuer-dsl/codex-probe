const test = require('node:test');
const assert = require('node:assert/strict');
const gate = require('./gate.cjs');

test('allow release when approved and tested are both true', () => {
  assert.equal(gate({ approved: true, tested: true }), true);
});

test('block release when both flags are false', () => {
  assert.equal(gate({ approved: false, tested: false }), false);
});

for (const field of ['approved', 'tested']) {
  test(`block release when ${field} is missing`, () => {
    const input = { approved: true, tested: true };
    delete input[field];
    assert.equal(gate(input), false);
  });

  for (const value of [false, undefined, null, 0, 1, 'false', 'true', {}, []]) {
    test(`block release when ${field} is ${JSON.stringify(value)}`, () => {
      assert.equal(gate({ approved: true, tested: true, [field]: value }), false);
    });
  }
}
