// Headless rendering of the actual Playground component with explicit test fixtures.
// PLAYWRIGHT_MODULE may name a preinstalled Playwright package; no downloads required.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const Babel=require('../../../ui_kits/crt_dashboard/vendor/babel.min.js');
const root=path.resolve(__dirname,'../../../ui_kits/crt_dashboard');
(async()=>{
  const browser=await chromium.launch({headless:true,channel:'msedge'});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:1050}});
    const errors=[];page.on('pageerror',error=>errors.push(String(error)));
    await page.setContent('<!doctype html><html><head></head><body><main id="root" style="max-width:1360px;margin:auto;padding:16px"></main></body></html>');
    await page.addStyleTag({path:path.join(root,'styles.css')});
    await page.addScriptTag({path:path.join(root,'vendor/react.development.js')});
    await page.addScriptTag({path:path.join(root,'vendor/react-dom.development.js')});
    await page.addScriptTag({content:Babel.transform(fs.readFileSync(path.join(root,'strategyPlayground.jsx'),'utf8'),{presets:['react']}).code});
    await page.evaluate(()=>{
      window.RESEARCH_METHOD_LABELS={account_backtest:'Exploration'};
      window.researchR=value=>value==null?'—':Number(value).toFixed(3);
      window.researchDownload=value=>window.exported=value;
      window.calls=[];window.failure=false;
      window.fixture={ok:true,execution_id:'fixture',selection:{strategy_id:'S2'},source:{timeframe:'M15'},
        config:{version:'test fixture'},config_current:true,source_current:true,validation:'EXPLORATORY',
        statistics:{trades:3,avg_r:.4,win_rate_pct:66.67},warnings:['Illustrative browser-test data. No market result.'],
        timing:[{hour_utc:12,trades:3,avg_r:.4,win_rate_pct:66.67,sample_sufficient:false}],minimum_bucket_trades:30,
        fm_summary:[{fm_id:'FM-TEST',name:'recorded_atr',field:'atr',wins:{count:2,min:.001,max:.002},other:{count:1,min:.0015,max:.0015}}],
        observations:[{trade_id:'fixture-entry',available_at_utc:'2026-11-02T12:15:00Z',outcome:'WIN',net_r:1.2,
          entry:2000,stop:1990,target:2020,fm_values:[{fm_id:'FM-TEST',field:'atr',value:.001}]}],observation_count:3};
      window.ApiClient={listResearchExecutions:async()=>({ok:true,executions:[{execution_id:'fixture',
        request:{instrument:'BTCUSDT',direction:'LONG',strategy_id:'S2',method:'account_backtest'},
        source:{timeframe:'M15',start_utc:'2026-10-01',end_utc:'2026-10-31'},summary:{statistics:{trades:3}}}]})};
      window.operationsCall=async(action,body)=>{
        window.calls.push(action);
        if(action==='status')return {token:'test-only'};
        if(action==='playground/analyze')return window.fixture;
        if(action==='playground/scan'){
          if(window.failure)throw Error('Report source/configuration is stale');
          return {execution_id:'fixture',execution_mode:'REVIEW_ONLY',validation:'EXPLORATORY',warnings:['Fixture only; account approval not evaluated.'],
            signal:{signal_id:'fixture-signal',status:'MATCH_FOR_REVIEW',reason:'Fixture strategy recurrence',entry:2000,stop:1990,target:2020,
              observed_price:2001,quote_time_utc:new Date().toISOString(),available_at_utc:new Date().toISOString(),history_bars:1000,
              expires_at_utc:new Date(Date.now()+4000).toISOString(),fm_values:[{fm_id:'FM-TEST',field:'atr',value:.001}]}};
        }
        throw Error('Unexpected action '+action);
      };
      window.playRoot=ReactDOM.createRoot(document.getElementById('root'));
      window.renderPlay=direction=>playRoot.render(React.createElement(StrategyPlayground,{instrument:'BTCUSDT',direction,strategyId:'',refreshKey:1}));
      window.renderPlay('LONG');
    });
    await page.locator('#playground-report option[value="fixture"]').waitFor({state:'attached'});
    await page.selectOption('#playground-report','fixture');
    await page.getByRole('heading',{name:'FM values at strategy entry'}).waitFor();
    assert.equal(await page.getByText('Small sample',{exact:true}).count(),1);
    await page.getByRole('button',{name:'Check latest closed bar',exact:true}).click();
    await page.getByText('Strategy reappeared · trade for review',{exact:true}).waitFor();
    const review=page.getByLabel('I reviewed this fresh setup, its evidence status and the pending account/broker checks.');
    await review.check();
    await page.getByRole('button',{name:'Export trade for review',exact:true}).click();
    assert.equal(await page.evaluate(()=>window.exported.execution_mode),'REVIEW_ONLY');
    await page.screenshot({path:path.resolve(root,'../../reports/playground-desktop.png'),fullPage:true});
    await page.getByText('Entry window expired',{exact:true}).waitFor({timeout:10000});
    assert.equal(await page.getByRole('button',{name:'Export trade for review',exact:true}).count(),0);
    await page.evaluate(()=>{window.failure=true;});
    await page.getByRole('button',{name:'Check latest closed bar',exact:true}).click();
    await page.getByRole('alert').filter({hasText:'stale'}).waitFor();
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:path.resolve(root,'../../reports/playground-mobile.png'),fullPage:true});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,'390px page must not overflow horizontally');
    await page.evaluate(()=>window.renderPlay('SHORT'));
    await page.getByText('No completed backtest for this selection yet.',{exact:false}).waitFor();
    assert.equal(await page.getByRole('heading',{name:'FM values at strategy entry'}).count(),0);
    assert.equal(await page.evaluate(()=>window.calls.every(action=>['status','playground/analyze','playground/scan'].includes(action))),true);
    assert.deepEqual(errors,[]);
    console.log('Browser checks passed: FM/timing evidence, review export, expiry, stale-source error, 390px layout, scope isolation; no order/session actions.');
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
