// Construit dist/ : le code livré, sans les tests.
const fs = require('fs');

fs.mkdirSync('dist', { recursive: true });
fs.copyFileSync('operations.js', 'dist/operations.js');
const { version } = require('./package.json');
fs.writeFileSync('dist/VERSION', version + '\n');
console.log('dist/ construit, version ' + version);
