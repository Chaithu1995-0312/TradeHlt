import re, collections, json

html = open('d:/Tradelatest/HtmlArtifacts/fm_id_values.html', encoding='utf-8', errors='replace').read()
rows = re.findall(r'<tr><td>(FM-\d+)</td><td>(.*?)</td></tr>', html, re.S)
fm_entries = []
for fid, val in rows:
    v = re.sub(r'<[^>]+>', ' ', val)
    v = re.sub(r'&lt;', '<', v); v = re.sub(r'&gt;', '>', v); v = re.sub(r'&amp;', '&', v)
    v = re.sub(r'\s+', ' ', v).strip()
    fm_entries.append((fid, v))

print('TOTAL FM ENTRIES:', len(fm_entries))

fm_word_to_ids = collections.defaultdict(list)
for fid, formula in fm_entries:
    for w in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', formula):
        fm_word_to_ids[w].append(fid)

generic = {'open','high','low','close','volume','body','wick','range','atr','ema','macd','rsi','close_delta',
           'true_range','retest','order_block','fvg','breaker','mitigation','pdh','pdl','eqh','eql','rejection',
           'swing','liquidity','disp','candle','target','entry','stop','nan','True','False','None'}

unambiguous = {}
for w, ids in fm_word_to_ids.items():
    if len(ids) == 1 and len(w) > 2 and w not in generic and ('_' in w or w.islower()):
        unambiguous[w] = ids[0]

print('UNAMBIGUOUS MULTI-WORD VARS:', len(unambiguous))
for w in sorted(unambiguous):
    print('  %s -> %s' % (w, unambiguous[w]))

ambiguous = {w: ids for w, ids in fm_word_to_ids.items() if len(ids) > 1 and len(w) > 2 and w not in generic}
print('\nAMBIGUOUS (multi-id):', len(ambiguous))
for w in sorted(ambiguous)[:40]:
    print('  %s -> %s' % (w, ambiguous[w]))

vocab = {
    'unambiguous': unambiguous,
    'ambiguous': {w: ids for w, ids in ambiguous.items()},
    'all_fm_ids': [fid for fid, _ in fm_entries],
    'entries': fm_entries,
}
with open('d:/Tradelatest/fm_vocab.json', 'w') as f:
    json.dump(vocab, f, indent=2)
print('\nSaved d:/Tradelatest/fm_vocab.json')
