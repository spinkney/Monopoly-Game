"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const { randomDie } = require("../web/game.js");

function randomValueSource(values) {
  let calls = 0;
  return {
    fill(array) {
      array[0] = values[calls];
      calls += 1;
      return array;
    },
    calls: () => calls,
  };
}

test("each accepted residue maps evenly onto the six die faces", () => {
  const faceCounts = [0, 0, 0, 0, 0, 0];
  for (let value = 0; value < 252; value += 1) {
    const source = randomValueSource([value]);
    const face = randomDie(source.fill);
    assert.equal(face, (value % 6) + 1);
    faceCounts[face - 1] += 1;
  }
  assert.deepEqual(faceCounts, [42, 42, 42, 42, 42, 42]);
});

test("values that would create modulo bias are rejected", () => {
  const source = randomValueSource([252, 253, 254, 255, 5]);
  assert.equal(randomDie(source.fill), 6);
  assert.equal(source.calls(), 5);
});
