You are Codex, TEST LANE 10 of EPIC-86 (Tier A, rounds 15+: FR-145..FR-317, every Medium+ row without a test). Tests only, no fixes.
Your task file names ONE group (10a..10m): do only that group.

SETUP (headless protocol)
- Work in the standalone clone C:/Tradelatest-codex-clone. You CANNOT write .git: do NOT commit, branch, stash or merge.
  Create only the new test files named below. If a row id of your group is missing from flow_review/bugs.jsonl in the clone,
  STOP and reply BLOCKED.
- Interpreter: D:/Tradelatest/venv/Scripts/python.exe; PYTHONPATH=<clone>/src, PYTHONDONTWRITEBYTECODE=1, a fresh
  --basetemp under tests/flow_review/.tmp_* for every pytest run.
- Read each row (file:line, claim, source_check) in flow_review/bugs.jsonl before writing its test.

RULES
- Create ONLY new files tests/flow_review/test_fr_NNN.py (one per row) and, if you need shared fixtures, ONE helper
  tests/flow_review/_t<task id>_support.py (tmp_path sandbox only). Never src/, configs/, scripts/, bugs*.jsonl, .env.
  Never delete. Do not touch existing test files.
- Use tmp_path / monkeypatch; NO corpus or backtest runs, no network, no DB, no MT5. Never write the real tree (logs/,
  configs/production/, results/, data/) and never read .env. Exercise real production functions; no copied logic; no
  source-text greps. For feature-math rows use tiny synthetic OHLC arrays through the real pipeline/derived_math functions.
- CONFIRMED only if the test FAILS under --runxfail FOR THE STATED REASON (read the message, not just "failed").
  Failing tests carry @pytest.mark.xfail(strict=True, reason="FR-NNN"). A PASSING test = FALSE ALARM: report it
  (leave the file; the tracker will not import it). If the intended contract is not established by code/docs/tests,
  report INSUFFICIENT EVIDENCE and do NOT manufacture an xfail. different != wrong; unreachable != bug; say DORMANT
  where the path is not reached on the active config. UNSURE rows: verify the claim against source first.
  If a row duplicates another row, test it once and say "duplicate of FR-NNN".

RUN each file: D:/Tradelatest/venv/Scripts/python.exe -m pytest -q --confcutdir=tests/flow_review -p no:cacheprovider --runxfail --basetemp=tests/flow_review/.tmp_<id> <test-file>
and the group's set normally (expect strict XFAIL).

REPLY (to the reply_to file): files created; per row CONFIRMED / FALSE ALARM / INSUFFICIENT EVIDENCE, nodeid,
--runxfail result line + failure reason, DORMANT notes; rerun commands. Last line STATUS: DONE or STATUS: BLOCKED - <reason>.
No commit shas.

GROUP 10a (12 rows): FR-298 FR-299 FR-015 FR-265 FR-293 FR-267 FR-268 FR-269 FR-270 FR-271 FR-272 FR-273
GROUP 10b (12 rows): FR-274 FR-275 FR-182 FR-276 FR-277 FR-278 FR-279 FR-280 FR-029 FR-281 FR-291 FR-282
GROUP 10c (12 rows): FR-283 FR-284 FR-286 FR-287 FR-288 FR-289 FR-290 FR-145 FR-146 FR-147 FR-148 FR-149
GROUP 10d (12 rows): FR-152 FR-153 FR-154 FR-155 FR-156 FR-157 FR-158 FR-159 FR-160 FR-161 FR-162 FR-163
GROUP 10e (12 rows): FR-166 FR-167 FR-168 FR-292 FR-169 FR-171 FR-173 FR-174 FR-175 FR-176 FR-179 FR-180
GROUP 10f (12 rows): FR-181 FR-183 FR-184 FR-185 FR-186 FR-187 FR-177 FR-190 FR-191 FR-192 FR-193 FR-196
GROUP 10g (12 rows): FR-212 FR-213 FR-214 FR-211 FR-215 FR-217 FR-219 FR-220 FR-222 FR-224 FR-225 FR-226
GROUP 10h (12 rows): FR-227 FR-228 FR-229 FR-230 FR-232 FR-233 FR-235 FR-236 FR-237 FR-238 FR-239 FR-240
GROUP 10i (12 rows): FR-241 FR-242 FR-261 FR-294 FR-243 FR-231 FR-246 FR-247 FR-295 FR-249 FR-250 FR-251
GROUP 10j (12 rows): FR-252 FR-253 FR-254 FR-255 FR-256 FR-257 FR-285 FR-258 FR-259 FR-260 FR-244 FR-263
GROUP 10k (12 rows): FR-264 FR-301 FR-302 FR-303 FR-304 FR-305 FR-306 FR-307 FR-308 FR-309 FR-310 FR-311
GROUP 10l (12 rows): FR-312 FR-313 FR-314 FR-197 FR-194 FR-195 FR-317 FR-315 FR-316 FR-011 FR-188 FR-296
GROUP 10m (10 rows): FR-199 FR-200 FR-201 FR-202 FR-203 FR-206 FR-297 FR-300 FR-208 FR-210
