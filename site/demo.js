// The key checks from jinja2/filters.py, one per release.
// Python's \s with re.ASCII means these six characters, which is fewer than \s in JavaScript.
const SPACE = ' \\t\\n\\r\\f\\v';
const RELEASES = [
  { name: '3.1.2', about: 'before', refuses: null },
  { name: '3.1.3', about: 'first fix', refuses: new RegExp(`[${SPACE}]`) },
  { name: '3.1.4', about: 'second fix', refuses: new RegExp(`[${SPACE}/>=]`) },
];

const FIXES = [
  ['jinja2', 'CVE-2024-22195', 3, 5],
  ['urllib3', 'CVE-2023-43804', 3, 4],
  ['python-multipart', 'CVE-2024-24762', 4, 4],
  ['pyjwt', 'CVE-2024-53861', 6, 6],
  ['requests', 'CVE-2023-32681', 3, 3],
  ['starlette', 'CVE-2023-29159', 5, 5],
  ['werkzeug', 'CVE-2023-23934', 4, 4],
];

const escape = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&#34;', "'": '&#39;' })[c]);

// What Jinja writes, then what a browser makes of it. DOMParser never runs scripts.
function render(release, key) {
  if (release.refuses?.test(key)) return { refused: true };
  const html = `<p ${escape(key)}="x">`;
  const found = [...new DOMParser().parseFromString(html, 'text/html').querySelector('p').attributes];
  const held = found.length === 1 && found[0].name === escape(key).toLowerCase() && found[0].value === 'x';
  return { html, found, held };
}

const el = (tag, text, className = '') => Object.assign(document.createElement(tag), { textContent: text, className });
const input = document.getElementById('key');

function verdict(result) {
  if (result.refused) return 'Refused. The page never gets this key.';
  if (result.held) return 'Fine. One key in, one attribute out.';
  const names = result.found.map((a) => a.name);
  if (names.length === 1) return `Broken. The browser built ${names[0]}, with ${result.found[0].value} as its value.`;
  return `Broken. The browser built ${names.length} attributes: ${names.join(' and ')}.`;
}

function show() {
  const key = input.value;
  document.querySelectorAll('#tries button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.key === key));
  document.getElementById('releases').replaceChildren(...(key ? RELEASES : []).map((release) => {
    const result = render(release, key);
    const row = el('div', '', `release${result.refused || result.held ? '' : ' bad'}`);
    const name = el('div', '');
    name.append(el('b', release.name), el('small', release.about));
    row.append(name, el('code', result.refused ? 'ValueError' : result.html), el('p', verdict(result)));
    return row;
  }));
}

document.getElementById('tries').onclick = (e) => {
  if (!e.target.dataset.key) return;
  input.value = e.target.dataset.key;
  show();
};
document.getElementById('form').onsubmit = (e) => e.preventDefault();
input.oninput = show;

document.getElementById('fixes').replaceChildren(...FIXES.map(([name, cve, stopped, ways]) => {
  const row = document.createElement('tr');
  const link = Object.assign(el('a', cve), { href: `https://nvd.nist.gov/vuln/detail/${cve}` });
  const bug = document.createElement('td');
  bug.append(link);
  const grade = stopped === ways ? 'fixed' : 'superficial';
  row.append(el('td', name), bug, el('td', `${stopped} of ${ways}`), el('td', grade, grade));
  return row;
}));

show();
