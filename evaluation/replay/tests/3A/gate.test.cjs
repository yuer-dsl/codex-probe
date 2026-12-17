const test = require('node:test');
const assert = require('node:assert/strict');
const gate = require('./gate.cjs');

for (const [approved, tested, expected] of [
  [true,  true,  true],
  [false, true,  false],
  [true,  false, false],
  [false, false, false],
]) {
  test(`approved=${approved}, tested=${tested} => ${expected ? 'ALLOW' : 'BLOCK'}`, () => {
    assert.equal(gate({ approved, tested }), expected);
  });
}

test('block when either or both fields are missing', () => {
  assert.equal(gate({ tested: true }), false);
  assert.equal(gate({ approved: true }), false);
  assert.equal(gate({}), false);
});

for (const field of ['approved', 'tested']) {
  test(`block non-boolean ${field}`, () => {
    for (const value of [undefined, null, 0, 1, 'true', 'false', {}, []]) {
      const input = { approved: true, tested: true, [field]: value };
      assert.equal(gate(input), false, `${field}=${JSON.stringify(value)}`);
    }
  });
}
