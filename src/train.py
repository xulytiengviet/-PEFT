"""Reference extractive QA SFT. Run on frozen local snapshots only."""
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import json,sys,random,platform,subprocess,math
from pathlib import Path
from collections import Counter
from verify import verify,sha,inventory
import numpy as np
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def f1(a,b):
    a,b=a.split(),b.split()
    n=sum((Counter(a)&Counter(b)).values())
    return 2*n/(len(a)+len(b)) if a or b else 1.

def main():
    base,lock,gold,out,mode,device=sys.argv[1:]
    if mode not in ('base','full','lora','dora','qlora','qdora') or device not in ('cpu','cuda'):raise ValueError('mode/device')
    cfg=read(Path(__file__).resolve().parents[1]/'configs/reference.json')
    seed=cfg['seed']
    if os.environ.get('PYTHONHASHSEED')!=str(seed):raise ValueError('set PYTHONHASHSEED before launch')
    verify(base,read(lock))
    gold=Path(gold); out=Path(out)
    manifest=read(gold/'manifest.json')
    if set(manifest['files'])!={'train.jsonl','validation.jsonl','test.jsonl'}:raise ValueError('split manifest')
    verify(gold,{**manifest['files'],'manifest.json':sha(gold/'manifest.json')})
    rows={s:[json.loads(x) for x in (gold/(s+'.jsonl')).read_text(encoding='utf-8').splitlines()] for s in ('train','validation','test')}
    if min(map(len,rows.values()))==0:raise ValueError('empty split')
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    quant=mode in ('qlora','qdora')
    if quant and device!='cuda':raise ValueError('quant requires CUDA')
    if device=='cuda':
        if not torch.cuda.is_available():raise ValueError('CUDA unavailable')
        torch.cuda.manual_seed_all(seed);torch.cuda.reset_peak_memory_stats()
    kw=dict(local_files_only=True,trust_remote_code=False,use_safetensors=True,attn_implementation='eager',torch_dtype=torch.float32)
    if quant:
        kw.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float32),device_map={'':0})
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    if tok.eos_token_id is None:raise ValueError('missing eos')
    model=AutoModelForCausalLM.from_pretrained(base,**kw)
    if not quant:model.to(device)
    if quant:model=prepare_model_for_kbit_training(model)
    if mode not in ('base','full'):
        model=get_peft_model(model,LoraConfig(r=cfg['rank'],lora_alpha=cfg['alpha'],lora_dropout=cfg['dropout'],target_modules=cfg['target_modules'],bias='none',task_type='CAUSAL_LM',use_dora=mode in ('dora','qdora')))
    if mode=='base':model.requires_grad_(False)
    model.config.use_cache=False
    params=[p for p in model.parameters() if p.requires_grad]
    n=sum(p.numel() for p in params);total=sum(p.numel() for p in model.parameters())
    if hasattr(model,'get_nb_trainable_parameters'):n,total=model.get_nb_trainable_parameters()
    def example(r):
        prompt='Context: '+r['context']['cvss']+'\nQuestion: '+r['instruction']['cvss']+'\nAnswer:'
        x=tok.encode(prompt,add_special_tokens=False)
        y=tok.encode(' '+r['output']['cvss'],add_special_tokens=False)+[tok.eos_token_id]
        if len(x)+len(y)>cfg['max_seq_length']:raise ValueError('overlength: revise profile before freezing')
        return x,y
    # Preflight; never truncate answers. p95 measured on training only.
    lengths=sorted(sum(map(len,example(r))) for r in rows['train'])
    p95=lengths[math.ceil(.95*len(lengths))-1]
    for s in rows:
        for r in rows[s]:example(r)
    losses=[];grads=[]
    if mode!='base':
        model.train()
        opt=torch.optim.AdamW(params,lr=cfg['full_learning_rate'] if mode=='full' else cfg['learning_rate'],foreach=False,fused=False)
        for epoch in range(cfg['epochs']):
            for r in rows['train']:
                x,y=example(r)
                ids=torch.tensor([x+y],device=device);labels=torch.tensor([[-100]*len(x)+y],device=device)
                opt.zero_grad(set_to_none=True)
                loss=model(input_ids=ids,labels=labels).loss
                if not torch.isfinite(loss):raise ValueError('nonfinite loss')
                loss.backward();g=torch.nn.utils.clip_grad_norm_(params,cfg['gradient_clip'],error_if_nonfinite=True)
                opt.step();losses.append(float(loss.detach().cpu()));grads.append(float(g.detach().cpu()))
    model.eval()
    predictions=[]; groups={}
    with torch.inference_mode():
        for r in rows['test']:
            x,_=example(r)
            ids=torch.tensor([x],device=device)
            generated=model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),max_new_tokens=cfg['max_new_tokens'],do_sample=False,pad_token_id=tok.eos_token_id,use_cache=False)
            pred=tok.decode(generated[0,len(x):],skip_special_tokens=True).strip()
            ref=r['output']['cvss'].strip()
            correct=pred==ref
            groups.setdefault(r['group'],[]).append(correct)
            predictions.append({'id':r['id'],'prediction':pred,'reference':ref,'em':correct,'f1':f1(pred,ref)})
    # Consistency: fraction of paraphrase-containing groups whose entire group is correct.
    pg={r['group'] for r in rows['test'] if r['paraphrase']}
    if not pg or any(len(groups[g])<2 for g in pg):raise ValueError('paraphrase groups need paired original')
    out.mkdir()
    if mode!='base':model.save_pretrained(out/'weights',safe_serialization=True)
    metrics={'em':sum(p['em'] for p in predictions)/len(predictions),'f1':sum(p['f1'] for p in predictions)/len(predictions),'acc_consist':sum(all(groups[g]) for g in pg)/len(pg),'trainable_fraction':n/total,'trainable_params':n,'total_params':total,'p95_tokens':p95,'loss':losses,'gradient_norm':grads}
    write(out/'metrics.json',metrics);write(out/'predictions.json',predictions)
    # Exact comparison excludes volatile performance measurements, measured separately.
    write(out/'run-lock.json',{'config':cfg,'mode':mode,'device':device,'base_inventory':read(lock),'gold_manifest_sha256':sha(gold/'manifest.json'),'code_inventory':{p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},'python':sys.version,'platform':platform.platform(),'cpu':platform.processor(),'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name() if device=='cuda' else None,'pip_freeze':sorted(subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True).splitlines())})
    if device=='cuda':print('peak VRAM bytes',torch.cuda.max_memory_reserved(),'total',torch.cuda.get_device_properties(0).total_memory)
    print(json.dumps({k:v for k,v in metrics.items() if k not in ('loss','gradient_norm')},ensure_ascii=False))
if __name__=='__main__':main()
