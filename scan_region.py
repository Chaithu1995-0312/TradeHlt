import re, json

vocab = json.load(open('d:/Tradelatest/fm_vocab.json'))
unambiguous = vocab['unambiguous']

html = open('d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html', encoding='utf-8', errors='replace').read()

# Catalog region
cat_start = html.find('All 35 existing HTML files')
# Find end of the grid: look for the closing after the last card / next major section
# The grid seems to be a div; find where cards stop
# Search for a reasonable end: next h1 after catalog, or 40000 chars
cat_end = cat_start + 40000
region = html[cat_start:cat_end]

# Strip tags to text for searching, but track we want to insert in original
text = re.sub(r'<[^>]+>', ' ', region)
text = re.sub(r'&amp;', '&', text)
text = re.sub(r'\s+', ' ', text)

print('REGION LEN:', len(region))
print('REGION TEXT (first 3000):')
print(text[:3000])
print('...')

# Search for unambiguous var names as whole words in region
found = {}
for var in sorted(unambiguous):
    # whole word match, case-sensitive
    for m in re.finditer(r'\b' + re.escape(var) + r'\b', text):
        found.setdefault(var, []).append(m.start())

print('\n--- UNAMBIGUOUS FM VARS FOUND IN CATALOG REGION ---')
count = 0
for var in sorted(found):
    print('%s -> %s  (occurrences: %d)' % (var, unambiguous[var], len(found[var])))
    count += 1
print('Total distinct vars found:', count)
