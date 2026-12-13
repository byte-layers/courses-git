const assert = require('assert');
const { add, subtract } = require('./operations');

describe('calculatrice', () => {
  it('additionne deux nombres', () => {
    assert.strictEqual(add(2, 3), 5);
  });
  it('soustrait deux nombres', () => {
    assert.strictEqual(subtract(5, 3), 2);
  });
});
