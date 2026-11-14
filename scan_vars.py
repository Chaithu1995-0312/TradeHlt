import re, json

vocab = json.load(open('d:/Tradelatest/fm_vocab.json'))
unambiguous = vocab['unambiguous']

html = open('d:/Tradelatest/HtmlArtifacts/system_flow_atlas.html', encoding='utf-8', errors='replace').read()

# Curated list of clearly-FM variable names (contain underscore, technical terms)
# Exclude common English words that happen to be in FM list
english_common = {'its','long','short','state','model','never','this','false','end','start','free','pair','pairs',
                  'keyed','frame','ledger','production','grouping','authoritative','certification','non',
                  'unreachable','owned','legacy','fixed','now','registered','published','math','delay',
                  'expires','armed','arms','neither','wins','loss','gain','fall','hour','half','model',
                  'color','evening','star','trend','sideways','exist','known','joins','find_active_breaker',
                  'find_active_fvg','find_active_mitigation_block','find_active_order_block','retested',
                  'unfilled','unmitigated','unclipped','finite','nonzero','absent','argument','card',
                  'function','its','beyond','its','threshold','timestamp','ontology','ordered'}

# Meaningful FM vars: contain underscore (clearly variable names) and not common English
meaningful = {w: fid for w, fid in unambiguous.items() if ('_' in w and w not in english_common) or w in {
    'disp_strength','swing_high','swing_low','atr_abs','atr_absolute','atr_relative','atr_period',
    'atr_14','atr_14_raw','macd_fast','macd_slow','macd_hist_raw','rsi_overbought','rsi_oversold',
    'volume_ratio','total_wick','upper_wick','lower_wick','candle_range','body_ratio','doji_body_max',
    'doji_wick_asymmetry_max','engulfing_bull','engulfing_bear','morning_star_mid_max',
    'compression_ratio_cap','volatility_percentile_window','volatility_tercile_high','volatility_tercile_low',
    'session_windows_utc','current_candle_index','retest_candle_index','eqh_level','eql_level',
    'prev_day_high','prev_day_low','trend_bias','momentum_score','liquidity_distance',
    'liquidity_decay_coeff','liquidity_nan_sentinel','retest_depth','retest_flag_e01',
    'disp_strength_clip_high','disp_strength_clip_low','displacement_strong_body_mult',
    'order_block_zone_edge','fvg_zone_edge','breaker_zone_edge','mitigation_zone_edge',
    'bearish_rejection_body_top','bullish_rejection_body_bottom','ema_fast_span','ema_slow_span',
}}

print('MEANINGFUL FM VARS:', len(meaningful))
for w in sorted(meaningful):
    print('  %s -> %s' % (w, meaningful[w]))

cat_start = html.find('All 35 existing HTML files')
print('\nCATALOG START:', cat_start)

# Find all occurrences of meaningful vars in the whole document
print('\n--- OCCURRENCES OF MEANINGFUL FM VARS (position, var, fm) ---')
occurrences = []
for var, fid in meaningful.items():
    for m in re.finditer(r'\b' + re.escape(var) + r'\b', html):
        pos = m.start()
        occurrences.append((pos, var, fid))

occurrences.sort()
for pos, var, fid in occurrences:
    near_cat = ' <-- NEAR CATALOG' if abs(pos - cat_start) < 80000 else ''
    print('%d %s -> %s%s' % (pos, var, fid, near_cat))

print('\nTotal occurrences:', len(occurrences))
