"""Offline investigation demo. Run from this directory with Python 3.10+."""
import json, math, random, webbrowser, argparse
from pathlib import Path
from urllib.request import Request, urlopen

FEATURES = ['New device','Off hours','Large transfer','Unusual region']
GUIDES = {
    'Authentication': 'Confirm the login through a trusted channel and review session history. Repeated failures can also mean a forgotten password.',
    'Transfer': 'Check the transfer against expected business activity and confirm the destination with the account owner.',
    'Context': 'Compare device, location and time with the account history. Travel and shift changes can produce benign deviations.'
}

def samples(seed, count):
    rng = random.Random(seed)
    for i in range(count):
        # Simulated 15-minute account summaries. Labels are for evaluation only.
        incident = rng.random() < .2
        rates = [.74,.55,.5,.65] if incident else [.12,.18,.04,.08]
        flags = [int(rng.random()<p) for p in rates]
        failures = rng.choice([0,1,2,4,6,8] if incident else [0,0,0,1,1,2,3,5])
        success = rng.random() < .86
        yield dict(account=f'DEMO-{i+1:03}', flags=flags, failures=failures,
                   success=success, label=incident)

def train(rows):
    # Bernoulli naive Bayes with add-one smoothing.
    model = []
    for label in [False, True]:
        group = [r for r in rows if r['label']==label]
        rates = [(sum(r['flags'][i] for r in group)+1)/(len(group)+2) for i in range(4)]
        model.append((len(group)/len(rows), rates))
    return model

def predict(model, flags):
    scores = [prior*math.prod(p if bit else 1-p for p,bit in zip(rates,flags))
              for prior,rates in model]
    return scores[1]/sum(scores)

def choose(model, available, evidence):
    prompt = ('Select the next relevant investigation tool. Use each at most once. '
              'Return JSON with only key tool. Choices '+str(available+['finish'])+
              ' Observations '+json.dumps(evidence))
    body = dict(model=model,prompt=prompt,format='json',stream=False,options={'temperature':0})
    req = Request('http://127.0.0.1:11434/api/generate',json.dumps(body).encode(),
                  {'Content-Type':'application/json'})
    with urlopen(req,timeout=30) as response:
        tool = json.loads(json.load(response)['response'])['tool']
    if tool not in available+['finish']:
        raise ValueError('Invalid tool')
    return tool

def investigate(row, model, llm=None, threshold=4):
    probability = predict(model,row['flags'])
    rule = row['failures']>=threshold and row['success']
    alert = rule or probability>=.5
    facts = [name for name,bit in zip(FEATURES,row['flags']) if bit]
    observed = [str(row['failures'])+' failed login attempts, '+('then success' if row['success'] else 'no success')]+facts
    required = (['Authentication'] if rule else [])+(['Transfer'] if row['flags'][2] else [])
    if facts or not required:
        required.append('Context')
    trace, notes = [], []
    available = list(GUIDES)
    if llm:
        for _ in range(3):
            try:
                action = choose(llm,available,observed+notes)
            except Exception as err:
                trace.append('Offline fallback • '+type(err).__name__)
                break
            trace.append('Local model → '+action)
            if action=='finish':
                break
            available.remove(action)
            notes.append(GUIDES[action])
    # Enforce minimum coverage even if the model stops early.
    for action in required:
        if action in available:
            trace.append(('Coverage check → ' if llm else 'Policy → ')+action)
            notes.append(GUIDES[action])
    return dict(account=row['account'], score=round(probability*100,2),rule=rule,
                alert=alert,observed=observed,trace=trace,notes=notes,
                reason='Both detectors' if rule and probability>=.5 else 'Login rule' if rule else 'ML score' if alert else 'Below threshold')

def evaluate(rows, cases):
    metrics=[]
    for name, pred in [('Rule',lambda c:c['rule']),('ML',lambda c:c['score']>=50),('Combined',lambda c:c['alert'])]:
        tp,fp,fn,tn = [sum(pred(c)==p and r['label']==y for r,c in zip(rows,cases))
                       for p,y in [(1,1),(1,0),(0,1),(0,0)]]
        metrics.append([name,tp,fp,fn,tn]+[round(100*a/max(b,1),1) for a,b in
                        [(tp,tp+fp),(tp,tp+fn),(2*tp,2*tp+fp+fn)]])
    return metrics

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--ollama',help='Installed model name for the first alert only')
    parser.add_argument('--quiet',action='store_true')
    args=parser.parse_args()
    model=train(list(samples(17,1000)))
    rows=list(samples(29,200))
    cases=[investigate(r,model) for r in rows]
    metrics=evaluate(rows,cases)
    cases.sort(key=lambda c:(c['alert'],c['score']),reverse=True)
    if args.ollama:
        row=next(r for r in rows if r['account']==cases[0]['account'])
        cases[0]=investigate(row,model,args.ollama)
        print(cases[0]['trace'])
    base = Path(__file__).resolve().parent
    html=(base / 'template.html').read_text(encoding='utf8')
    output=base / 'Dashboard.html'
    output.write_text(html.replace('TOKEN_HERE','').replace('/*DATA*/',json.dumps([cases,metrics]).replace('<',r'\u003c')),encoding='utf8')
    print(metrics)
    if not args.quiet:
        webbrowser.open(output.resolve().as_uri())

if __name__=='__main__':
    main()
