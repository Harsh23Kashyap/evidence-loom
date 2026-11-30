"""Verify release bytes, original seals and all saved source/budget totals."""
import json,zipfile,math
from build_upgrade import ROOT,OUT,evidence,render,sha
seals=json.loads((ROOT/'experiments/review-budget-v2/original-file-seals.json').read_text())
for row in seals['files']:assert sha((ROOT/row['path']).read_bytes())==row['sha256'],row['path']
manifest=json.loads((OUT/'manifest.json').read_text())['files'];assert set(manifest)=={str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json'}
for n,h in manifest.items():assert sha((OUT/n).read_bytes())==h,n
raw=(OUT/'evidence.json').read_bytes();d=json.loads(raw);assert d==evidence();assert (OUT/'index.html').read_text()==render(raw);assert (OUT/'review.js').read_bytes()==(ROOT/'ui-src/review.js').read_bytes()
assert len(d['settings'])==45 and len({s['id'] for s in d['settings']})==45;assert len(d['sources'])==150 and len({r['id'] for r in d['sources']})==150
for setting in d['settings']:
 columns=[sum(source['counts'][setting['id']][i] for source in d['sources']) for i in range(3)]
 assert columns==[setting['gold_captured'],setting['review_chars'],setting['review_units']],setting['id']
 assert sum(source['gold_total'] for source in d['sources'])==setting['gold_total']==31335
 assert sum(source['all_chars'] for source in d['sources'])==setting['all_chars']==584679
 assert setting['all_units']==7048
primary=json.loads((ROOT/'results/test-policy-sources.json').read_text())
for source in d['sources']:
 for policy,rows in primary.items():
  original=next(r for r in rows if r['source_id']==source['id']);assert source['counts']['0.2/'+policy]==[original['gold_captured'],original['review_chars'],original['review_units']]
with zipfile.ZipFile(ROOT/'ui-src/original-site.zip') as archive:
 for source in d['sources']:
  case=json.loads(archive.read('cases/'+source['id']+'.json'))
  for setting in d['settings']:
   selected=case['budgets'][setting['budget']][setting['policy']]['selected'];assert len(selected)==len(set(selected))==math.ceil(float(setting['budget'])*len(case['units']))
assert d['primary']['status']=='missed'
print(f'Validated {len(manifest)+1} release files, 45 settings, 6750 source-setting views and {len(seals["files"])} original seals.')
