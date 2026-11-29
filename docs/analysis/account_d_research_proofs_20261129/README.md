# Account D research proofs (scratch scripts archived 2026-11-29)

Owner 2026-11-29: "move the scratch scripts into the repo so the proofs survive: yes".

These are the read-only research scripts behind the studies in the Account D Research Ledger (`HtmlArtifacts/rules_216_275_validation_20261127.html`, claude.ai artifact Abhgp5NTzxwVoXVKeE576U) for #180, #181, #196-#275, the post-entry path, the account D funnel, accounts D/E/F, the cost check and the cost version parity. They ran 2026-11-27..28 from the session scratchpad; they are copied byte for byte (sha256 below) with the text outputs (`.log`, `.csv`, `_stdout.txt`) they wrote.

## How to re-run

- Run from the repo root with `venv/Scripts/python.exe docs/analysis/account_d_research_proofs_20261129/<script>.py`; every script reads and writes next to itself (`HERE = Path(__file__).parent`) and imports from `src/`.
- Inputs are the 7 V4 `stack_search` frames runs under `results/` (gitignored) and the corpus `data/mt5/XAUUSD_M15_spread_20261126/XAUUSD_M15.csv` (sha256 `af115c90…`). Training windows only; the holdout is never read.
- Intermediate pools were parquet / pickle files and are **not** copied (data stays out of git). Re-create them by running the pool script first: `dir_fm054_payout_pools.py` → `rules216_235_checks.py`; `ideas196_215_pool.py` → `ideas196_215_score.py`; `ideas236_pool.py` → `ideas236_*`; `ideas256_pool.py` → `ideas256_*`, `account_d_funnel.py`, `cost_check.py`, `account_*_payout*.py`. Not copied: `cost_check.parquet`, `cost_version_rows.parquet`, `ideas196_215_pool.parquet`, `ideas236_m15.pkl`, `ideas236_pool.parquet`, `ideas256_everybar.parquet`, `ideas256_pool.parquet`, `ideas256_pool_v1_novol.parquet`, `s1_post_entry_all.parquet`, `s1_post_entry_w0.parquet`, `s1b_worlds.json`, `state_zones_rows.parquet`.
- Scripts were written against the working tree of 2026-11-27..28 (HEAD 155a9372 … 2b87986f plus uncommitted research code); a re-run on later code may differ, and that difference is itself a finding to report.

## Files by study

### Post-entry path (PEP, S1/S1b, breach decode)

- `breach_decode.py` · sha256 `fa70e537f30188200d715b442eb2c481d1782122c271f925e81975b53b6c0b0d`
- `decode_2r.py` · sha256 `916b26d714eda27ffd2e7af6ec658b35931cc062c44ead3f476d653639ee6d75`
- `s1_path.py` · sha256 `33bce4e41f5f08a692b4e640a9501a78c44f475917a98e1b29b8a95ef9785613`
- `s1_path_w1.csv` · sha256 `e365c2fbed2bc434524557eb76aa4c15c75e92c530ce03922c0ba6f852841375`
- `s1_path_w7.csv` · sha256 `ae9c85425dc2a1b7ea0b67295d78cc00f6928e2ce902c1969da492ae5bd0e19b`
- `s1_post_entry.py` · sha256 `a219f3498b7e186e5e27014fab01a8d968638d2137b56764456bacf7d8ca5805`
- `s1_post_entry_all.log` · sha256 `c3a8eaaaf39ce304c642fe8879752138d820820831a18ecd20185626b33acd57`
- `s1_post_entry_w0.log` · sha256 `f0e2ae5c4c552f7c043d2610aa24fbb18578e3443c872568a8032e632a89e949`
- `s1_value.py` · sha256 `d55921232fb8d631cb567fa6b68f73fe1cc9db6ad0877cd432aab155d8e63367`
- `s1b_worlds.py` · sha256 `18f73acb4fb6b2e7b0af010e547b55b7287c265ca1117b07cd6d54e7ebc76878`
- `winner_funnel.log` · sha256 `0af330f6a663f936a09ca03bb167edf85713ea078083ac1acc8574322928d7ae`
- `winner_funnel.py` · sha256 `19c2dbfdaba5568c6f3e1cf86f5876b496394c8c09e265fa655d5ceff1b5b425`

### Account sizing checks (long / pass-ten)

- `long_meaning.py` · sha256 `aa06622f654164a1b6a0fc565e98c0ff75c9d15dc5f65a3474084c3331883fe2`
- `long_ten.py` · sha256 `475be052d442268124739d69c9a90acadd5957751a4fdcc082ceb34926714ee3`
- `ohlcv_ten.py` · sha256 `345186b6c0de86bdb33df45ac7d726aa76b05c5aa4297c5a8cd89b8c6b0fdb5b`
- `pass_ten.py` · sha256 `066b89a5d86f2c8d37ab2716435464e9bb46e05991d8812ca828f75c88d1a6fc`
- `vol_check.py` · sha256 `88d3fdd99b35a733e9b5fe302bad421342d1bcefd7ff8f66a63ec65a7a8d1303`

### #180 long/short + FM-054 gate

- `dir_fm054_null.py` · sha256 `7709a9402cef608e9cb6c6356986e05cb79df6d6bb7b18148aae676416a20833`
- `dir_fm054_paynull.log` · sha256 `ee9e8e9e4f10524629e1734408e9fd8bbb762884ef76a2e4a1040606c91bc9ea`
- `dir_fm054_paynull.py` · sha256 `bd70e0b957516b5d3af9b72ab078d32f49eee8f4d81e8a3fa9b207cee891e474`
- `dir_fm054_payout.csv` · sha256 `719752ff435b46836bffaf7fb6e9668b4777b71991241071634cd34b1dba41bb`
- `dir_fm054_payout.log` · sha256 `4379be67ec6327507a8a991209b48316c5b6d687fb3dc3fd81515e268b389c5d`
- `dir_fm054_payout.py` · sha256 `098fd28dd8a3669e1789e9ec3922fb16152d464c88d4529fb848ee116b39e251`
- `dir_fm054_payout_pools.py` · sha256 `e17d00af4a864ed459b4efa04c65a9a8e6227ee261ea77bcd1b51e7b7450b5ec`
- `dir_fm054_rot.py` · sha256 `53ed851da9c5c472eaad40279b87ea03f4a8279a4c0374b89bb5c759d6c024df`

### #181 exits, #201 ladder

- `idea181_exits.csv` · sha256 `9cc9bed679128c509fb40967cba843e9d95487ca5b0f490484c8ad7b6f6a812a`
- `idea181_exits.log` · sha256 `f21d71afca5d55e2af81e6df84a8ffbc459f7bb87aa6f10430b5c4b272ec84b5`
- `idea181_exits.py` · sha256 `ca25e3f09df26832d6829957b80e3d84cf75301ae471422aefc18421ff14c84f`
- `idea201_ladder.csv` · sha256 `64f1aec72a48b29096a887038d3b9293e498740103c1c15a249483b03d55b34c`
- `idea201_ladder.log` · sha256 `e8b52702f7d8d7256d943c908247389a468485de62d6757deaacef60c8b55317`
- `idea201_ladder.py` · sha256 `8beaf429b4e412aecfa1a94ce48ce0b131e0ce886472cc2f8fabff53bdd10ef4`

### #200 cost inside the stop

- `cost_fix_effect.log` · sha256 `63978ce45a7f58429145f974262758ee4242bbc3d5cab8fefb60bf05bed03381`
- `cost_fix_effect.py` · sha256 `8a11ae620ba0f89f2d97804ad200be1f8a92d428ba6954e5bd5291d5f18d2f47`

### #196-#215

- `ideas196_215_pool.log` · sha256 `30fe7b36d659686f0a91619596f7c3fabb919089cf4dcaeaf5558fd42778c833`
- `ideas196_215_pool.py` · sha256 `504fa62547e523b933370b7b07938abb231f8bda0462e32bf71e4a59089818a7`
- `ideas196_215_score.csv` · sha256 `10ba48728c61cf1b60c8528d76688bb0380e41e5d9c1d79215b851ef7b20fb3e`
- `ideas196_215_score.log` · sha256 `ca95a45b356565a50f599a95b038d25201f51e4bd0ce15c01192a5367cb2c1ab`
- `ideas196_215_score.py` · sha256 `7e455822724e8c379d98b4bba7ccf8001671ae1e2517cde6461a324aefded870`

### #216-#235

- `rules216_235_checks.csv` · sha256 `8d969d2855c3ebb756e4065538d93f0880b4a5b3a49483d04778acf415095d83`
- `rules216_235_checks.log` · sha256 `da689d985ae98f3debe8fc96e072654f5eaf5eca6c63bacf78f9ae81e9e488fa`
- `rules216_235_checks.py` · sha256 `dba1ecf82631ffae929ca50979d4a39894aa3feddf9be5eaa73aa06fe884a588`

### #236-#255

- `ideas236_curve.csv` · sha256 `a8adc407d77fc0c538cccc317d21ffe5a5b8dc8ef5326a2e0220f27c27b73fbd`
- `ideas236_curve.log` · sha256 `c54ac98b9dec75ffb24dfee2b997673c6cb1c6ead3f202e493ac342b5ba4990a`
- `ideas236_desc.py` · sha256 `39fe841ab363dadbe844140145f337cce352bd73a14a6a4941a128e5bdd55bc4`
- `ideas236_later.csv` · sha256 `07ad3e98d7967b3cf0c93fbd2d7aea07d15a2ee203f72b20a230de78e060b936`
- `ideas236_later.log` · sha256 `7f134e353a426cc722aca97608038b88fe8015273c30885b84f47053ac59e4cd`
- `ideas236_pool.py` · sha256 `d33fc1a178df590737e19ec90e77761debca77b875e7618703d542213fafc525`
- `ideas236_score.py` · sha256 `d8d4ceb0a1608f0373b888c85ae2a2a186e4b2c7b933dca66655296880f1ab01`
- `ideas236_side.log` · sha256 `3158ee8a5f0098d74e73dd398d2ac71f33af18e81af0b3f717c35df98021498f`
- `ideas236_side.py` · sha256 `12161a5a3ae0ef63c98a886972cf1666123cccea3da3d61f7a8da5b65d708e8c`
- `ideas236_stop.csv` · sha256 `aebe442cf8a58046f427c4bbacbafc6c4caf10b3cf309be8149c99b6a5e29b4d`
- `ideas236_stop.log` · sha256 `bc646e62ec4520de12329a1aaf701e14d734722174ec24df5af63b60ad603515`
- `ideas236_stopne.csv` · sha256 `638a5b47e9c2bf91c2a73707a7ca7c61d7a3ef85122d40139ac802f55226e90b`
- `ideas236_tie.csv` · sha256 `9cfac69689e8b3041b5c072c24ed0ed8d8769f9d24cd338ff6bec2c83bd79813`
- `ideas236_tie.log` · sha256 `89cb03fa56c1e0ea9a22b4f1f66b126db753cc4f6671db7ae3461d020106a727`

### #256-#275

- `ideas256_pool.log` · sha256 `05093c3e887b8ebbe311944fb290c00fd6441b06339c9ab9ee29fd91ba0d89c0`
- `ideas256_pool.py` · sha256 `2ddceb84e9ed346d2fbf679245cd8b8416085ed27eb9c88b615984941f8deabc`
- `ideas256_score.csv` · sha256 `ca7868ea792284f6095c8593f2787542d0c72e64492868e3b5da66dd8c62ec73`
- `ideas256_score.log` · sha256 `1a360b6a9b819fcb82fc6aa61598f983ea88b4779db7f42f3e277812b6208e5a`
- `ideas256_score.py` · sha256 `a0e9594c71c6f38ddc60d29fd7f67fde4c99800b9333e15b552a858382466b96`
- `ideas256_score_buffer0.log` · sha256 `3f5d8b05ac9e488db51fa4ff01c1ef03a4f36016f800b7a3b90cdb6c6153a113`
- `ideas256_side.csv` · sha256 `4a0d7e017c7236ca34632318748767ba42c47cac66b7f9172e55935a3ebce582`
- `ideas256_side.log` · sha256 `670e776de7a629cf65a4050eade4a9faab6beddf787d72ca74ac72837ab13a72`
- `ideas256_side.py` · sha256 `50c15c80fee2e40fd72cf347887592aa97c02b37e409512db993a1963777afcb`
- `ideas256_tie.csv` · sha256 `440cdfa8933df9b7acc426e3d416fec3ea25abb8e36172e6cdd1fcd519edf0ee`
- `ideas256_tie.py` · sha256 `88cade3aae3391c6b08e6d4f0d7f31b51695a9bec54c5dfa5964e81e90301e23`
- `ideas256_timeout.log` · sha256 `6dbaf49fcf4f3235497b8d56893256d71cd70c71a7f76c50d37ff9ae54b8e98b`
- `ideas256_timeout.py` · sha256 `ab6e6898e9deaea5bb5afb0ed41f8500f4d7b04e8787def76b4c552786a43f9c`
- `ideas256_timeout_buffer0.log` · sha256 `3d4d774a60925fb587110ca4758885f5fe927478ef8af3c9766cb8f61b6737ca`
- `ideas256_twin.csv` · sha256 `c993650013f738f6c0594ea4cac10d88bb1dfb6bc09716c5be24dc1751aa8af3`
- `ideas256_twin.log` · sha256 `19e4573f796e963e6d456f1b0f98fe6ae0a76d8216f1481107984da290883a88`
- `ideas256_twin.py` · sha256 `1dc37a2835bb02de1b242f3daa7ee30b31538c433b6e4c0f4974ecb0c2648ea7`

### Account D funnel, accounts D/E/F

- `account_d_funnel.csv` · sha256 `e567cc9f26d54d6b7a02727b4f4b5fce690c620a2fcb52d3ab50024a95a3ddae`
- `account_d_funnel.log` · sha256 `d5012345873ef13bf78a4fe8232047af0309a5a7fff609ac308dcf3f7e7a03ca`
- `account_d_funnel.py` · sha256 `47837fb1c10595a821feb5255bd7b037e0eb5f6851b106fe32c450814b7f4e16`
- `account_def_payout.csv` · sha256 `71cba40b08bf395cc19ad2306e8f3770a21837b086b592b2ea2f3620b9f3b2e8`
- `account_def_payout.log` · sha256 `a17bf0a0938cdf80ae89b35a7954aaebb6b9963c8063859c277aca0c9a9a86c5`
- `account_def_payout.py` · sha256 `1ba22665cb29807833b7790730c9b269da05fc29173652ebc02d233069cf4d55`
- `account_e_payout.csv` · sha256 `f39c22f51ae95f96c3dd0876e1e34bf7f6fb07e01c10b14477d30b58d0ec2e6a`
- `account_e_payout.log` · sha256 `0ec59f7e141f1f5a5ea0187864621e8a2d38eece98a03dd987656b1849d62ba4`
- `account_e_payout.py` · sha256 `bb1187a7a114d71aaa743484dfb8f1166375479060dab626330b20d370d4fe90`
- `account_e_payout_stop54.csv` · sha256 `e0eda8648ae885c9f4b223a743baafd9d3f4f7659e658a5f09338eadd4e2206e`
- `account_e_payout_stop54.log` · sha256 `edf41d6e352bba1fae1d6a20681f0ec68bcf01a0862a408674823315d2b814ef`
- `account_e_payout_stop54.py` · sha256 `ddf7ba9ee2cf4c1593ba7762a4aa44337eb6f63902276867f23f849ea251a499`

### Cost per trade, cost version parity

- `cost_check.csv` · sha256 `a0d4ce379cce54f0e04027550d18e0584e5cdd044c7a3e9e5fb1232b1178d959`
- `cost_check.log` · sha256 `3755ff8cd45db4fae85200a6797060da7e493c21728d682070a17271108aacfd`
- `cost_check.py` · sha256 `6898cde366e3ff88526c0e0c31c8e76fa60b043a3109a43e59c0d2f2cef1160b`
- `cost_check_stdout.txt` · sha256 `53d11a8867c0e2ffd80257b04ed8ec3035373d6ae57e6320d5ac5d4b23877608`
- `cost_version_parity.log` · sha256 `f8d3c8bb19818ce1116af30d44a6c3d3c4f671ad3ae53c490309f72a4b5efbb4`
- `cost_version_parity.py` · sha256 `6afb1c80f3a053d550773d6aa0e478feeecc81d5b7c88fcfc3f3da2ea8b9fad0`
- `cost_version_parity_stdout.txt` · sha256 `ad338428cf76f45000f9d2fd0379dae4c3936cf0343b8602a54e00f06a5801bf`

### CRT state -> outcome

- `state_zones.log` · sha256 `88a538989567642a46b57644ae5ee175360f3e9870edc96f9872e28882096b4b`
- `state_zones.py` · sha256 `ef75b6add42e371a497f61c2b15a07a7d55245884658108b95312976db7f1fe6`

### Re-runs of the stack scripts (logs only)

- `grid_rerun.log` · sha256 `dbf026aa425649ede53e4dd9955d05cdf3754773895fd38f3dc4f58b064675be`
- `staged_rerun.log` · sha256 `5bb401d53b1348224a95aeb1f80d1c94ff841badee46c1920dd0558642384848`
- `tree_rerun.log` · sha256 `b47e2e76504fdb9dc9300625571859bbd878b7a7097345ff87db99f1f663c063`

### Other outputs

- `s1_all_stdout.txt` · sha256 `e3550a72cc94f48a17b1428500433afbdec4cb75dce769c4c9892eae67ad24ad`
- `s1b_2000.log` · sha256 `74c1e6ddc2cab635e9ba788d891fd258d7d917f435985da380c4c5cace8e7d49`

No authority: research evidence only; no config or finding is changed by these files.
