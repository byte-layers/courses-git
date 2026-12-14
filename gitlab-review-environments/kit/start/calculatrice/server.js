// Sert la calculatrice en HTTP : GET /add?a=2&b=3 répond {"result":5}.
const http = require('http');
const { add, subtract, multiply } = require('./operations');

const operations = { add, subtract, multiply };
const PORT = Number(process.env.PORT || 3000);

// HTTP en clair : le TLS est terminé par le proxy placé devant le conteneur.
// nosemgrep: problem-based-packs.insecure-transport.js-node.using-http-server.using-http-server
const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const name = url.pathname.slice(1);
  if (url.pathname === '/') {
    res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Calculatrice : /add, /subtract ou /multiply, avec ?a=…&b=…\n');
    return;
  }
  const operation = operations[name];
  const a = Number(url.searchParams.get('a'));
  const b = Number(url.searchParams.get('b'));
  if (!operation || Number.isNaN(a) || Number.isNaN(b)) {
    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'opération ou nombres invalides' }));
    return;
  }
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ result: operation(a, b) }));
});

server.listen(PORT, () => {
  console.log('Calculatrice prête sur le port ' + PORT);
});
