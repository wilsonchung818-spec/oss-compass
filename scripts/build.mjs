import { mkdir, copyFile, rm } from 'node:fs/promises';
const dist = new URL('../dist/', import.meta.url);
await rm(dist,{recursive:true,force:true}); await mkdir(new URL('data/',dist),{recursive:true});
for(const file of ['index.html','styles.css','app.mjs','core.mjs','favicon.svg','data/dashboard.json','data/history.json']) await copyFile(new URL('../'+file,import.meta.url),new URL(file,dist));
console.log('Built dist/');
