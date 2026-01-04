# Tasks: Add Stealth Randomization

## Phase 1: Foundation (1-2 hours)

- [x] **Create stealth utilities module** (`src/stealth.py`)
  - Implement `get_random_interval(base_minutes, jitter_percent)` with uniform distribution
  - Implement `get_random_delay(min_seconds, max_seconds)` with uniform distribution
  - Implement `should_random_browse(probability)` returning boolean
  - Add docstrings with parameter descriptions and examples
  - Write unit tests for boundary conditions and distribution

- [x] **Add StealthConfig to configuration** (`src/config.py`)
  - Define StealthConfig class with all fields and validation constraints
  - Add env_prefix="STEALTH_" and extra="ignore"
  - Integrate into main AppConfig as optional field
  - Update `.env.example` with stealth configuration examples
  - Test config loading with various valid/invalid values

- [x] **Update .gitignore**
  - Ensure `.env` excluded (already done)
  - Verify debug files excluded (already done)

## Phase 2: Scheduler Adaptation (1 hour)

- [x] **Modify scheduler for dynamic intervals** (`src/scheduler.py`)
  - Accept optional `stealth_config` parameter in `__init__`
  - Replace IntervalTrigger with date-based job scheduling
  - Implement `_schedule_next_run()` method calculating random interval
  - Update `_job_wrapper()` to call `_schedule_next_run()` after completion
  - Add logging for next scheduled run time and interval
  - Handle graceful fallback when stealth disabled
  - Test scheduler runs jobs with varying intervals

- [x] **Update main.py to pass stealth config**
  - Pass `config.stealth` to SchedulerService constructor
  - Verify backward compatibility when stealth section missing

## Phase 3: Monitor Enhancements (1-2 hours)

- [x] **Add product shuffling** (`src/monitor.py`)
  - Accept optional `stealth_config` in `__init__`
  - Shuffle products list at start of `check_all_products()` if enabled
  - Add debug logging when shuffling occurs
  - Ensure state tracking unaffected by shuffle order

- [x] **Add inter-product delays** (`src/monitor.py`)
  - Calculate random delay after each product check (except last)
  - Use `time.sleep()` with randomized seconds
  - Log delay duration at debug level
  - Skip delays if stealth disabled

- [x] **Implement optional random browsing** (`src/monitor.py`)
  - Add `_random_browse()` method (can be stub initially)
  - Call after main product checks if probability check passes
  - Log when random browsing occurs
  - Ensure doesn't affect monitoring metrics or state

- [x] **Update main.py to pass stealth config to monitor**
  - Pass `config.stealth` to MonitoringService constructor

## Phase 4: Browser Client Updates (30 min)

- [x] **Add variable page wait support** (`src/shopee_browser.py`)
  - Add optional `page_load_wait_seconds` parameter to `get_product_details()`
  - Default to 8.0 seconds if not provided (backward compatible)
  - Use provided value for `wait_for_timeout()` call
  - Add debug logging showing actual wait time used

- [x] **Update monitor to pass randomized wait times**
  - Calculate random page wait using stealth config before each product check
  - Pass to `browser_client.get_product_details()`
  - Use fixed 8.0 if stealth disabled

## Phase 5: Documentation (30 min)

- [x] **Update README.md**
  - Add "Stealth Randomization" section explaining feature
  - Document all stealth environment variables with descriptions
  - Provide configuration examples (conservative, moderate, aggressive)
  - Explain trade-offs between speed and detection risk

- [x] **Update DEPLOYMENT.md**
  - Add stealth configuration to deployment checklist
  - Recommend starting with conservative defaults
  - Explain gradual tuning approach

- [x] **Update OPTIMIZATION.md**
  - Note that randomization increases average cycle time
  - Explain how to monitor actual intervals from logs
  - Provide guidance on tuning based on risk tolerance

## Phase 6: Testing & Validation (2 hours)

- [x] **Write unit tests**
  - `tests/test_stealth.py`: Test all utility functions with fixed seeds
  - `tests/test_config.py`: Validate StealthConfig constraints
  - `tests/test_scheduler.py`: Verify dynamic scheduling logic
  - `tests/test_monitor.py`: Ensure shuffling doesn't break monitoring

- [x] **Integration testing**
  - Run bot locally with stealth enabled for 1 hour
  - Verify logs show varying intervals
  - Confirm all products checked despite shuffling
  - Check notifications fire correctly
  - Test with stealth disabled (backward compatibility)

- [x] **Manual validation**
  - Enable debug logging
  - Monitor for pattern: "Next check scheduled in X minutes"
  - Verify X varies within expected range
  - Run for 24 hours, check no blocking/alerts from Shopee
  - Confirm success rate unchanged from baseline

## Phase 7: Deployment Preparation (30 min)

- [x] **Sync to remote machine**
  - `rsync` updated code to target server
  - Update `.env` with stealth configuration
  - Test on remote before production deployment

- [x] **Create rollback plan**
  - Document how to disable stealth (`STEALTH_ENABLED=false`)
  - Keep backup of current `.env` configuration
  - Note process to revert code if issues occur

- [x] **Monitor initial deployment**
  - Watch logs for 1 hour after deployment
  - Verify intervals randomizing as expected
  - Check product monitoring success rate
  - Monitor for any Shopee security alerts

## Dependencies

- Existing modules: config, scheduler, monitor, shopee_browser
- No new external Python packages required
- Requires Python 3.11+ (already satisfied)

## Validation Criteria

- [x] All unit tests pass
- [x] Integration test runs successfully for 1 hour
- [x] Logs show varying intervals within configured ranges
- [x] Product check success rate ≥ 95% (same as current)
- [x] Notifications still fire correctly when products available
- [x] No Shopee security alerts during 24-hour test period
- [x] Backward compatible (works with `STEALTH_ENABLED=false`)

## Rollback Procedure

If issues detected:
1. Set `STEALTH_ENABLED=false` in `.env`
2. Restart bot
3. Monitor for 1 hour to confirm stable
4. Investigate root cause before re-enabling

## Estimated Timeline

- Phase 1-2: 2-3 hours (foundation + scheduler)
- Phase 3-4: 2-2.5 hours (monitor + browser)
- Phase 5: 30 minutes (documentation)
- Phase 6: 2 hours (testing)
- Phase 7: 30 minutes (deployment prep)

**Total: 7-8.5 hours**
