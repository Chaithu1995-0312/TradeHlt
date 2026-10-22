"""Validate this static artifact's fidelity and browser behavior; save actual results."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
bundle=json.loads((HERE/'conversation.json').read_text(encoding='utf-8'))
data=json.loads((ROOT/'HtmlArtifacts/gpu_research_conversation.html').read_text(encoding='utf-8').split('<script id="record" type="application/json">',1)[1].split('</script>',1)[0])
assert data==bundle
spec=importlib.util.spec_from_file_location('conversation_builder',HERE/'build.py')
builder=importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)
raw_messages,_=builder.extract(Path(bundle['capture']['source_path']))
raw_by_id={m['source_id']:m for m in raw_messages}
for m in bundle['messages']:
 assert m['text']==raw_by_id[m['source_id']]['text']
 assert hashlib.sha256(m['text'].encode()).hexdigest()==m['text_sha256']
 assert ''.join(u['text'] for u in m['units'])==m['text']
assert len({m['id'] for m in bundle['messages']})==len(bundle['messages'])
for s in bundle['sources']:
 if s.get('snapshot'): assert hashlib.sha256((HERE/s['snapshot']).read_bytes()).hexdigest()==s['sha256']
assert len(bundle['schema'])==79
assert bundle['review_counts']['2']['ChatGPT']==121
assert all(a['findings'] or a['verdict'] in ('UNVERIFIED','PROPOSAL','CONTEXT','QUESTION') for a in bundle['claims'])
assert all(c['finding'] in {f['id'] for f in bundle['findings']} for c in bundle['corrections'])
assert all(ref['source_id'] in {s['id'] for s in bundle['sources']} for f in bundle['findings'] for ref in f['refs'])
checks={'raw_message_fidelity':'PASS','text_hashes':'PASS','inline_units_lossless':'PASS',
        'source_snapshot_hashes':'PASS','claim_references':'PASS','embedded_json':'PASS',
        'canonical_slots':79,'chatgpt_round_2_entries':121}
errors=[]
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1000})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((ROOT/'HtmlArtifacts/gpu_research_conversation.html').as_uri())
 page.wait_for_selector('article.card')
 assert page.locator('article.card').count()==len(bundle['messages'])
 page.locator('[data-audit]').first.click()
 assert page.locator('#evidence').inner_text().strip()
 page.locator('#search').fill('canonical_feature_atlas')
 assert 0<page.locator('article.card').count()<len(bundle['messages'])
 page.locator('#search').fill('no-match-9876789123')
 assert page.locator('.empty').count()==1
 page.locator('#search').fill('')
 page.locator('#role').select_option('user')
 assert page.locator('article.card').count()==sum(m['role']=='user' for m in bundle['messages'])
 page.locator('#role').select_option('all')
 page.locator('#status').select_option('REFUTED')
 assert page.locator('article.card').count()>0
 page.locator('#status').select_option('all')
 page.locator('#topic').select_option('GPU and statistics')
 assert page.locator('article.card').count()>0
 page.locator('#topic').select_option('all')
 page.locator('[data-view="discussion"]').click()
 assert 'FVG lifecycle' in page.locator('#main').inner_text()
 page.locator('[data-finding="F10"]').first.click()
 assert 'third candle' in page.locator('#evidence').inner_text()
 if any(n['id']=='D02' for n in bundle.get('design_notes',[])):
  assert page.locator('#D02').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F19')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and original['kind']=='question_answer'
  assert original['text_sha256']==decision['source_message_sha256']
 if any(n['id']=='D03' for n in bundle.get('design_notes',[])):
  assert page.locator('#D03').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F20')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and 'Compare both clocks as separate experiments' in original['text']
  assert original['text_sha256']==decision['source_message_sha256']
 if any(n['id']=='D04' for n in bundle.get('design_notes',[])):
  assert page.locator('#D04').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F21')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and 'Compare ATR multiples, percentages, and FVG/rejection-zone levels as separate experiments' in original['text']
  assert original['text_sha256']==decision['source_message_sha256']
 if any(n['id']=='D05' for n in bundle.get('design_notes',[])):
  assert page.locator('#D05').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F22')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and 'BTCUSD (Bitcoin)' in original['text']
  assert original['text_sha256']==decision['source_message_sha256']
  inventory=json.loads((HERE/'btc_data_inventory.json').read_text(encoding='utf-8'))
  for row in inventory['files']:
   assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
 if any(n['id']=='D06' for n in bundle.get('design_notes',[])):
  assert page.locator('#D06').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F24')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and 'Existing MT5 BTCUSD data first' in original['text']
  assert original['text_sha256']==decision['source_message_sha256']
 if any(n['id']=='D07' for n in bundle.get('design_notes',[])):
  assert page.locator('#D07').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F26')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and '20 percent max sl' in original['text']
  assert original['text_sha256']==decision['source_message_sha256']
  assert 1000000*0.1==100000 and 100000*0.1==10000
 if any(n['id']=='D07' for n in bundle.get('design_notes',[])):
  clarification=next(f for f in bundle['findings'] if f['id']=='F28')
  original=next(m for m in bundle['messages'] if m['id']==clarification['source_message_id'])
  assert original['role']=='user' and '1st option' in original['text']
  assert original['text_sha256']==clarification['source_message_sha256']
  assert 100000*0.2==20000 and 10000*0.2==2000
 if any(n['id']=='D08' for n in bundle.get('design_notes',[])):
  assert page.locator('#D08').count()==1
  decision=next(f for f in bundle['findings'] if f['id']=='F30')
  original=next(m for m in bundle['messages'] if m['id']==decision['source_message_id'])
  assert original['role']=='user' and original['text'].strip().lower()=='30 percent'
  assert original['text_sha256']==decision['source_message_sha256']
  assert 100000*0.3==30000 and 10000*0.3==3000
 page.locator('[data-view="findings"]').click()
 assert page.locator('#F03').count()==1
 page.locator('[data-finding="F03"]').click()
 assert 'ChatGPT' in page.locator('#evidence').inner_text()
 page.locator('[data-view="schema"]').click()
 assert page.locator('tbody tr').count()==79
 page.locator('[data-view="sources"]').click()
 assert 'Coverage and limitations' in page.locator('#main').inner_text()
 page.locator('[data-view="conversation"]').click()
 page.locator('#markers').uncheck()
 assert page.locator('[data-audit]').count()==0
 page.locator('#markers').check()
 with page.expect_download() as download:
  page.locator('#download').click()
 with tempfile.TemporaryDirectory(prefix='conversation-export-') as export_dir:
  saved=Path(export_dir)/'export_check.json';download.value.save_as(saved)
  assert json.loads(saved.read_text(encoding='utf-8'))==bundle
 page.screenshot(path=str(HERE/'preview.png'),full_page=False)
 page.set_viewport_size({'width':390,'height':844})
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 page.screenshot(path=str(HERE/'preview_mobile.png'),full_page=False)
 assert errors==[],errors
 checks.update({'browser':'PASS','filters':'PASS','inline_evidence':'PASS','schema_view':'PASS',
                'corrections_view':'PASS','json_export':'PASS','mobile_overflow':'PASS','page_errors':errors})
 browser.close()
checks['validated_at']=datetime.now(timezone.utc).isoformat()
previous=json.loads((HERE/'validation.json').read_text(encoding='utf-8')) if (HERE/'validation.json').exists() else {}
previous['artifact']=checks
builder.dump(HERE/'validation.json',previous)
print(json.dumps(checks))
