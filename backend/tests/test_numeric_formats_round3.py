"""Keep exact numerical marking aligned between Python and the shipped UI."""
from pathlib import Path
import base64, json, shutil, subprocess
import pytest
from app import skill_bank,check_bank
from app.helpers import evaluate_task_answer,evaluate_typed_answer
from app.models import Task
from app.seed import TOPICS_SEED
ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.parametrize('given,key', [('+00021','21'),('+0','0'),('-0009','-9'),('6/+2','3'),
    ('+6/-2','-3'),('+1,0','1'),('\u22123','-3'),('2/6','1/3')])
def test_exact_numeric_plus_and_normalization(given,key):
    assert evaluate_typed_answer(given,key,answer_type='exact_fraction')['ok']

@pytest.mark.parametrize('given', ['+','1/0','NaN','Infinity','--1','1e2','1 cm','1'*4097])
def test_numeric_bad_formats_have_no_grade(given):
    r=evaluate_typed_answer(given,'1',answer_type='integer')
    assert not r['ok'] and r['format_error']


def test_all_current_bank_format_probes_match_browser_checker():
    node=shutil.which('node')
    if not node:pytest.skip('Node is needed for UI checker parity; Python format tests still run')
    rows=[]
    for topic in TOPICS_SEED:
        for bank in (skill_bank,check_bank):
            for item in bank.variants(topic):
                k=int(item['answer']);task=Task(**item)
                probes=[str(k),f'{k},0',f'{2*k}/2',('+' if k>=0 else '-')+'000'+str(abs(k)),
                    str(k).replace('-','\u2212'),str(k+1),f'{2*k+1}/2','NaN','1/0',f'{k} cm']
                for value in probes:
                    rows.append([value,item['answer'],item['answer_type'],evaluate_task_answer(value,task)['ok']])
    assert len(rows)==15600
    module='data:text/javascript;base64,'+base64.b64encode((ROOT/'site/app/modules/utils.js').read_bytes()).decode()
    code='''import {readFileSync} from 'node:fs';
const {checkTypedAnswer}=await import(process.argv[1]);
const rows=JSON.parse(readFileSync(0,'utf8'));
for(let i=0;i<rows.length;i++){const [x,key,type,expected]=rows[i];
 const r=checkTypedAnswer(x,key,type);if(r.ok!==expected)throw new Error(JSON.stringify({i,x,key,type,expected,r}));}
console.log(JSON.stringify({checked:rows.length,failures:0}));'''
    result=subprocess.run([node,'--input-type=module','-e',code,module],input=json.dumps(rows),text=True,capture_output=True,timeout=40)
    assert result.returncode==0,result.stderr
    assert json.loads(result.stdout)['checked']==15600
