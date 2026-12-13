const _ = require('lodash');

function add(a, b) {
  return _.add(a, b);
}

function subtract(a, b) {
  return _.subtract(a, b);
}

module.exports = { add, subtract };

function multiply(a, b) {
  return _.multiply(a, b);
}

module.exports.multiply = multiply;
