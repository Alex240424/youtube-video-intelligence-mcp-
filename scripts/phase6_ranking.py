"""TR-7: evaluate annotated rich fixtures and historical public live outputs, offline."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def metrics(ids, labels, k):
    if k < 1 or len(ids)>k or len(set(ids))!=len(ids):
        raise ValueError('Invalid result count, duplicate IDs or K')
    unknown=set(ids)-set(labels)
    if unknown:
        raise ValueError('Unjudged returned IDs; annotate before scoring')
    n=sum(bool(labels[i]) for i in ids)
    return {'returned':len(ids),'relevant_returned':n,'k':k,'precision_at_k':n/k,
            'precision_returned':n/len(ids) if ids else None,'coverage_at_k':len(ids)/k}


def evaluate():
    os.environ.update(YT_PROVIDER='recorded',YT_CONFIG_PATH=str(ROOT/'config.toml'))
    os.environ.pop('YT_FIXTURES_DIR',None)
    from yt_mcp.server import MCPServer
    from yt_mcp.providers.recorded import RecordedProvider
    fixture=ROOT/'tests'/'fixtures'/'rich'; ev=ROOT/'evaluation'
    groups={}
    for mode in ('fixture','historical_live'):
        dataset=json.loads((ev/f'{mode}_ranking_labels.json').read_text(encoding='utf-8'))
        rows=[]
        for c in dataset['cases']:
            if mode=='fixture':
                srv=MCPServer(provider=RecordedProvider(fixture))
                arg=c['kind']; tool='find_similar_'+('videos' if arg=='video' else 'channels')
                raw=srv.handle_jsonrpc({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':tool,'arguments':{arg:c['seed'],'max_results':c['k']}}})
                result=json.loads(raw['result']['content'][0]['text'])
                if not result['ok']: raise RuntimeError(result['error']['code'])
                returned=[x[arg+'_id'] for x in result['data']['results']]
                labels={x['id']:x['relevant'] for x in c['labels']}
                positives=sum(labels.values()); negatives=len(labels)-positives
            else:
                returned=[x['id'] for x in c['results']]
                labels={x['id']:x['relevant'] for x in c['results']}
                positives=negatives=None
            row=dict(kind=c['kind'],seed=c['seed'],returned_ids=returned,**metrics(returned,labels,c['k']),labeled_positive_pairs=positives,labeled_negative_pairs=negatives)
            if mode=='fixture':
                row['negative_only_abstention_pass']=not returned if positives==0 else None
                row['precision_at_attainable_k']=row['relevant_returned']/min(c['k'],positives) if positives else None
            rows.append(row)
        aggregate={}
        for kind in ('video','channel','combined'):
            rr=[r for r in rows if kind=='combined' or r['kind']==kind]
            n=sum(r['relevant_returned'] for r in rr); m=sum(r['returned'] for r in rr); slots=sum(r['k'] for r in rr)
            aggregate[kind]={'seeds':len(rr),'relevant':n,'returned':m,'requested_slots':slots,'micro_precision_returned':n/m if m else None,'micro_precision_at_k':n/slots}
        groups[mode]={'cases':rows,'aggregate':aggregate,'label_source':dataset['source']}
    return groups


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.output and a.output.exists(): p.error('Choose a new output path')
    r=evaluate(); text=json.dumps(r,indent=2)
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with a.output.open('x',encoding='utf-8') as f: f.write(text+'\n')
    for mode,data in r.items():
        print(mode)
        for case in data['cases']:
            print(f"  {case['kind']} {case['seed']}: relevant {case['relevant_returned']}/{case['returned']} returned; P@{case['k']}={case['precision_at_k']:.3f}")
        print(json.dumps(data['aggregate'],indent=2))
    print('Offline evaluation only; human label review and broader live sampling pending.')
