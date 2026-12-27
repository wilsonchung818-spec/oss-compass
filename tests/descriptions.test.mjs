import test from 'node:test';
import assert from 'node:assert/strict';
import {explainRepo,enrichDashboard} from '../descriptions.mjs';
test('known projects have separate factual purpose and use-case fields',()=>{
  const r=explainRepo({name:'facebook/react'});
  assert.match(r.introduction,/组件库/);
  assert.match(r.useCases,/Web 应用/);
  assert.notEqual(r.introduction,r.useCases);
});
test('unknown descriptions do not invent a feature or use case',()=>{
  const r=explainRepo({name:'unknown/new',description:''});
  assert.match(r.introduction,/尚未提供/);
  assert.match(r.useCases,/资料不足/);
});
test('narrow evidence is preferred over generic AI keywords and raw metadata is retained',()=>{
  const data=enrichDashboard({repos:[{name:'x/y',description:'vector database for AI',stars:1,growth:{}}]});
  assert.match(data.repos[0].introduction,/向量数据库/);
  assert.equal(data.repos[0].description,'vector database for AI');
  assert.equal(data.repos[0].stars,1);
});
