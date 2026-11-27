const fs = require('fs');
const path = require('path');

function walk(dir) {
  let results = [];
  const list = fs.readdirSync(dir);
  list.forEach(file => {
    file = path.join(dir, file);
    const stat = fs.statSync(file);
    if (stat && stat.isDirectory()) results = results.concat(walk(file));
    else if (file.endsWith('.jsx')) results.push(file);
  });
  return results;
}

const files = walk(path.resolve(__dirname, '../../frontend/src'));
console.log('Total JSX files found:', files.length);

const lucideIcons = Object.keys(require(path.resolve(__dirname, '../../frontend/node_modules/lucide-react')));
const lucideSet = new Set(lucideIcons);

let issues = 0;
files.forEach(f => {
  const content = fs.readFileSync(f, 'utf8');
  // Match import { ... } from 'lucide-react'
  const importMatch = content.match(/import\s*\{([^}]+)\}\s*from\s*['"]lucide-react['"]/);
  const imported = new Set();
  if (importMatch) {
    importMatch[1].split(',').forEach(item => {
      const name = item.trim().split(/\s+as\s+/)[0].trim();
      if (name) imported.add(name);
    });
  }

  // Find all capitalized identifiers used like <Icon or icon: Icon
  const tagMatches = content.matchAll(/(?:<([A-Z][a-zA-Z0-9]+)|icon:\s*([A-Z][a-zA-Z0-9]+))/g);
  for (const match of tagMatches) {
    const ident = match[1] || match[2];
    if (lucideSet.has(ident) && !imported.has(ident)) {
      // Check if it's imported from somewhere else or defined in the file
      const isImportedElsewhere = new RegExp('import\\s+.*\\b' + ident + '\\b').test(content);
      const isDefinedInFile = new RegExp('(?:const|let|var|function|class)\\s+' + ident + '\\b').test(content);
      if (!isImportedElsewhere && !isDefinedInFile) {
        console.log('POTENTIAL MISSING LUCIDE ICON in', path.relative(path.resolve(__dirname, '../../frontend/src'), f), ':', ident);
        issues++;
      }
    }
  }
});

console.log('Scan complete. Missing icon issues:', issues);

