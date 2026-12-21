const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const directory = path.resolve(__dirname, '../docs/odbrana');
const html = fs.readFileSync(path.join(directory, 'index.html'), 'utf8');
const sections = [...html.matchAll(/<section[^>]*id="([^"]+)"/g)].map(match => match[1]);
assert.equal(sections[0], 'izvjestaj');
assert.match(html, /Intel Core i5-1145G7/);
for (const id of ['niti','baketi','stablo','poredjenje','rad','upit']) {
    assert.ok(sections.includes(id));
}
for (const file of ['P07-zavrsni-izvjestaj.pdf','P07-zavrsni-izvjestaj.html']) {
    assert.ok(html.includes('href="'+file+'"'));
    assert.ok(fs.statSync(path.join(directory, file)).size > 0);
}
assert.deepEqual(fs.readFileSync(path.join(directory,'P07.pdf')),
                 fs.readFileSync(path.join(directory,'P07-zavrsni-izvjestaj.pdf')));
console.log('OK');
