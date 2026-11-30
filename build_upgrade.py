"""Build the review integration without running or changing original science."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'site-v2'
def sha(data): return hashlib.sha256(data).hexdigest()
def evidence():
    summary=json.loads((ROOT/'results/test-summary.json').read_text())
    sources=json.loads((ROOT/'results/test-sources.json').read_text())
    settings=[]
    for budget,policies in summary['curves'].items():
        for policy,values in policies.items():
            settings.append({'id':budget+'/'+policy,'budget':budget,'policy':policy,**{k:values[k] for k in ['review_units','all_units','gold_captured','gold_total','review_chars','all_chars']}})
    projected=[]
    with zipfile.ZipFile(ROOT/'ui-src/original-site.zip') as archive:
        for source in sources:
            case=json.loads(archive.read('cases/'+source['source_id']+'.json'))
            counts={}
            for setting in settings:
                selected=case['budgets'][setting['budget']][setting['policy']]['selected']
                counts[setting['id']]=[sum(case['units'][i]['gold_chars'] for i in selected),sum(case['units'][i]['end']-case['units'][i]['start'] for i in selected),len(selected)]
            projected.append({'id':source['source_id'],'gold_total':source['gold_total'],'all_chars':source['all_chars'],'counts':counts})
    return {'settings':settings,'sources':projected,'primary':summary['primary'],'source_hashes':{n:sha((ROOT/'results'/n).read_bytes()) for n in ['test-summary.json','test-policy-sources.json','test-units.jsonl.gz']}}
def render(raw):
    script=(ROOT/'ui-src/review.js').read_bytes()
    return (ROOT/'ui-src/template.html').read_text().replace('/* STYLES */',(ROOT/'ui-src/review.css').read_text()).replace('<!-- EDITOR -->',(ROOT/'ui-src/page-tools.html').read_text()).replace('DATA_SHA',sha(raw)).replace('APP_SRI','sha256-'+base64.b64encode(hashlib.sha256(script).digest()).decode())
def main():
    seals=json.loads((ROOT/'experiments/review-budget-v2/original-file-seals.json').read_text())
    for row in seals['files']: assert sha((ROOT/row['path']).read_bytes())==row['sha256'],row['path']
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    original=json.loads((ROOT/'ui-src/original-site-manifest.json').read_text())['files']
    with zipfile.ZipFile(ROOT/'ui-src/original-site.zip') as archive:
        assert set(archive.namelist())==set(original)
        assert sum(row.file_size for row in archive.infolist())<20000000
        for name in original:
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            raw=archive.read(name);assert sha(raw)==original[name]
            if name=='.nojekyll': continue
            target=OUT/'original'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    shutil.copytree(ROOT/'website/assets',OUT/'assets')
    shutil.copy2(OUT/'original/assets/favicon.svg',OUT/'favicon.svg')
    raw=(json.dumps(evidence(),separators=(',',':'),allow_nan=False)+'\n').encode()
    (OUT/'evidence.json').write_bytes(raw)
    (OUT/'index.html').write_text(render(raw))
    shutil.copy2(ROOT/'ui-src/review.js',OUT/'review.js')
    (OUT/'evidence').mkdir()
    for name in ['FINDINGS.md','PROTOCOL.md','SOURCE_COVERAGE.md']: shutil.copy2(ROOT/name,OUT/'evidence'/name)
    for name in ['test-summary.json','test-validation.json']: shutil.copy2(ROOT/'results'/name,OUT/'evidence'/name)
    files={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in sorted(OUT.rglob('*')) if p.is_file()}
    (OUT/'manifest.json').write_text(json.dumps({'files':files},indent=2)+'\n')
    print(f'Built {len(files)+1} files; all {len(seals["files"])} original seals preserved.')
if __name__=='__main__': main()
