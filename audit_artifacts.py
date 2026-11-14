import re, os, json

html = open('d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html', encoding='utf-8', errors='replace').read()

# Find the artifacts catalog section
idx = html.find('All 35 existing HTML files')
print('Catalog start index:', idx)

# Extract all card blocks: each card has eyebrow (category), h3 (name), path div, jump link
card_pattern = re.compile(
    r'<div class="card card-link">\s*<div class="eyebrow">(.*?)</div>\s*<h3[^>]*>(.*?)</h3>\s*<div class="path">(.*?)</div>\s*<p class="small">(.*?)</p>\s*<a class="jump" href="(.*?)"[^>]*>Open original artifact'
)
cards = card_pattern.findall(html[idx:idx+20000])
print('CARDS EXTRACTED:', len(cards))

existing_html = set(os.listdir('d:/Tradelatest/HtmlArtifacts'))
da = 'd:/Tradelatest/docs/artifacts'
docs_artifacts = set(os.listdir(da)) if os.path.isdir(da) else set()

print('\n--- AUDIT RESULTS ---')
audit = []
for cat, name, path, desc, link in cards:
    name = re.sub(r'\s+', ' ', name.strip())
    cat = re.sub(r'\s+', ' ', cat.strip())
    path = re.sub(r'\s+', ' ', path.strip())
    desc = re.sub(r'\s+', ' ', desc.strip())
    fname = path.split('/')[-1]
    exists = (fname in existing_html) or (fname in docs_artifacts)
    status = 'EXISTS' if exists else 'MISSING'
    audit.append({'category': cat, 'name': name, 'path': path, 'desc': desc, 'link': link, 'exists': exists})
    print('[%s] %s | %s | %s | %s' % (status, cat, name, path, desc[:60]))

print('\n--- FILES IN HtmlArtifacts/ ---')
for f in sorted(existing_html):
    print(' ', f)

print('\n--- FILES IN docs/artifacts/ ---')
for f in sorted(docs_artifacts):
    print(' ', f)

with open('d:/Tradelatest/artifact_audit.json', 'w') as f:
    json.dump(audit, f, indent=2)
print('\nSaved d:/Tradelatest/artifact_audit.json')
