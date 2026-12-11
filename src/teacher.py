"""Generate candidates from approved source snapshots; never grants Gold status."""
import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import sys,json,hashlib
from pathlib import Path
from verify import verify
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM

def main():
    base,lock,source,out,model_id,revision=sys.argv[1:]
    import re
    if not re.fullmatch('[a-f0-9]{40}',revision):raise ValueError('pin teacher revision')
    verify(base,json.loads(Path(lock).read_text(encoding='utf-8')))
    torch.manual_seed(20261211);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    tok=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(base,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32,attn_implementation='eager').eval()
    raw=Path(source).read_bytes()
    source_sha=hashlib.sha256(raw).hexdigest()
    rows=[json.loads(x) for x in raw.decode('utf-8').splitlines() if x.strip()]
    with Path(out).open('x',encoding='utf-8',newline='\n') as f,torch.inference_mode():
        for r in rows:
            if r.get('rights_review')!='approved' or r.get('pii_review')!='passed':raise ValueError('source not approved')
            prompt='Dựa duy nhất vào đoạn văn sau, tạo một câu hỏi tiếng Việt và đáp án trích nguyên văn. Trả JSON với instruction và output. Không suy đoán.\n'+r['context']
            if tok.chat_template:
                text=tok.apply_chat_template([{'role':'user','content':prompt}],tokenize=False,add_generation_prompt=True)
            else:text=prompt+'\n'
            ids=tok(text,return_tensors='pt',add_special_tokens=False)
            if ids['input_ids'].shape[1]+256>min(getattr(model.config,'max_position_embeddings',4096),4096):raise ValueError('source too long')
            result=model.generate(**ids,do_sample=False,max_new_tokens=256,pad_token_id=tok.eos_token_id)
            response=tok.decode(result[0,ids['input_ids'].shape[1]:],skip_special_tokens=True)
            record={'source_record':r,'source_file_sha256':source_sha,'teacher_model':model_id,'teacher_revision':revision,'prompt':text,'response':response,'teacher_response_sha256':hashlib.sha256(response.encode()).hexdigest(),'decoding':{'do_sample':False,'max_new_tokens':256,'seed':20261211},'review_status':'pending'}
            f.write(json.dumps(record,ensure_ascii=False,sort_keys=True)+'\n')
if __name__=='__main__':main()
