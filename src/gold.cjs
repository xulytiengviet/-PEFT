'use strict';
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
const converter=path.join(__dirname,'../vendor/cvnss.cjs');
const c=require(converter);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const expected='8137cdf0949444f5e7cec215befc9391d768701c9dafc5f93adcf3d0e58ba708';
function requireOk(v,msg){if(!v)throw Error(msg);}
function convert(s){
  requireOk(typeof s==='string'&&s.trim(),'empty text');
  const original=s.normalize('NFC');
  const cvss=c.fromCqn(original).cvss;
  requireOk(c.fromCvss(cvss).cqn===original,'ambiguous/non-reversible: quarantine');
  return {cqn:original,cvss};
}
function compile(rows,{strict=true}={}){
  requireOk(sha(fs.readFileSync(converter))===expected && c.selfTest().ok,'converter integrity');
  const ids=new Set(),groups=new Map(),sources=new Map(),questions=new Map(),encoded=new Map();
  const result={train:[],validation:[],test:[]};
  for(const r of rows){
    for(const k of ['id','group','split','instruction','context','output','source','source_revision','license','teacher_model','teacher_revision','teacher_response_sha256','reviewer'])
      requireOk(typeof r[k]==='string'&&r[k].trim(), 'missing '+k);
    requireOk(Object.hasOwn(result,r.split),'bad split');
    requireOk(!ids.has(r.id),'duplicate id');ids.add(r.id);
    requireOk(r.review_status==='approved'&&r.rights_review==='approved'&&r.pii_review==='passed','unreviewed');
    requireOk(/^[a-f0-9]{40}$/.test(r.teacher_revision)&&/^[a-f0-9]{64}$/.test(r.teacher_response_sha256),'teacher provenance');
    requireOk(typeof r.paraphrase==='boolean'&&typeof r.variant==='boolean','missing labels');
    for(const [key,map] of [[r.group,groups],[r.source+'|'+r.source_revision,sources]]){
      requireOk(!map.has(key)||map.get(key)===r.split,'group/source leakage');map.set(key,r.split);
    }
    const fields={};
    for(const k of ['instruction','context','output']){
      requireOk(!/[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b\d{9,12}\b/i.test(r[k]),'possible PII');
      fields[k]=convert(r[k]);
    }
    requireOk(fields.context.cqn.includes(fields.output.cqn),'answer not grounded');
    const key=fields.instruction.cqn.toLowerCase().replace(/[\p{P}\s]+/gu,'');
    const ck=fields.instruction.cvss.toLowerCase().replace(/[\p{P}\s]+/gu,'')+'|'+fields.context.cvss;
    requireOk(!questions.has(key),'duplicate question');questions.set(key,r.split);
    requireOk(!encoded.has(ck),'duplicate encoded input');encoded.set(ck,r.split);
    result[r.split].push({...r,instruction:fields.instruction,context:fields.context,output:fields.output});
  }
  for(const a of Object.values(result))a.sort((x,y)=>x.id<y.id?-1:x.id>y.id?1:0);
  if(strict){
    requireOk(result.train.length>0&&result.validation.length>0&&result.test.length>=200,'insufficient splits');
    requireOk(result.test.filter(x=>x.paraphrase).length/result.test.length>=.30,'holdout paraphrase <30%');
    requireOk(result.train.filter(x=>x.variant).length/result.train.length>=.20,'train variants <20%');
    for(const x of result.test)requireOk(typeof x.reviewer2==='string'&&x.reviewer2.trim()&&x.reviewer2!==x.reviewer,'holdout requires second reviewer');
  }
  return result;
}
function main(){
  const [input,out]=process.argv.slice(2);requireOk(input&&out,'usage: node src/gold.cjs reviewed.jsonl gold');
  const raw=fs.readFileSync(input);
  const rows=raw.toString('utf8').split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
  const result=compile(rows);
  requireOk(!fs.existsSync(out),'output already exists');fs.mkdirSync(out);
  const manifest={schema:1,source_sha256:sha(raw),converter_sha256:expected,files:{},counts:{}};
  for(const [split,a] of Object.entries(result)){
    const name=split+'.jsonl', body=a.map(x=>JSON.stringify(x)).join('\n')+'\n';
    fs.writeFileSync(path.join(out,name),body);manifest.files[name]=sha(body);manifest.counts[split]=a.length;
  }
  fs.writeFileSync(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
}
if(require.main===module)main();
module.exports={compile,convert};
