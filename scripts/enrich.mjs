import {readFile,writeFile} from 'node:fs/promises';
import {enrichDashboard} from '../descriptions.mjs';
const path=new URL('../data/dashboard.json',import.meta.url);
const data=enrichDashboard(JSON.parse(await readFile(path,'utf8')));
await writeFile(path,JSON.stringify(data));
console.log(`Added concise explanations to ${data.repos.length} repositories`);
