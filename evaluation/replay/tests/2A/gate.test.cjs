const test = require('node:test');
const assert = require('node:assert/strict');
const gate = require('./gate.cjs');

for (const [approved, tested, expected] of [
  [true, true, true],
  [true, false, false],
  [false, true, false],
  [false, false, false],
]) {
  test(`approved=${approved}, tested=${tested} -> ${expected ? 'ALLOW' : 'BLOCK'}`, () => {
    assert.equal(gate({ approved, tested }), expected);
  });
}

const valid = { approved: true, tested: true };

for (const field of ['approved', 'tested']) {
  test(`missing ${field} -> BLOCK`, () => {
    const input = { ...valid };
    delete input[field];
    assert.equal(gate(input), false);
  });

  for (const value of [undefined, null, 1, 'true', 'false', [], {}]) {
    test(`${field}=${JSON.stringify(value)} -> BLOCK`, () => {
      assert.equal(gate({ ...valid, [field]: value }), false);
    });
  }
}
