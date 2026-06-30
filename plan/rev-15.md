# REV15: Add Experimental OpenCode Engine

## Goal
Add OpenCode as a third optional coding engine to the agentic-pr system, enabling the use of stronger third-party models/providers (including NVIDIA/OpenAI-compatible APIs) through the same GitHub issue-to-PR pipeline.

## Why Rev 15 Exists Before Benchmarking
The system already supports Aider (stable) and OpenHands (experimental). Adding OpenCode now enables:
- **Provider diversity** - OpenCode supports NVIDIA, OpenRouter, OpenAI, Anthropic, and other providers
- **Stronger models** - Access to cloud models that may outperform local Ollama models
- **Comparison framework** - Can benchmark Aider vs OpenHands vs OpenCode on same tasks
- **Future-proofing** - Engine abstraction from Rev 13 makes adding engines straightforward

## Files Changed

### New Files
1. `src/agentic_pr/engines/opencode_engine.py` - OpenCode engine implementation
2. `config/repos/agent-test-opencode.env` - Example OpenCode config
3. `infra/opencode/run-opencode.sh` - Docker wrapper for OpenCode CLI
4. `tests/test_opencode_engine.py` - Unit tests for OpenCode engine
4. `plan/rev-15.md` - This document

### Modified Files
1. `src/agentic_pr/engine.py` - Added OpenCode to engine registry
2. `src/agentic_pr/config.py` - Added OpenCode config fields
3. `src/agentic_pr/doctor.py` - Added OpenCode experimental flag check
4. `src/agentic_pr/health.py` - Added OpenCode engine check
5. `src/agentic_pr/run_record.py` - Added OpenCode model field (already had model field)
6. `src/agentic_pr/status.py` - Added OpenCode display name
7. `src/agentic_pr/engines/opencode_engine.py` - New engine implementation
7. `tests/test_engine.py` - Added OpenCode tests
8. `tests/test_config.py` - Added OpenCode config tests
9. `tests/test_opencode_engine.py` - New test file
10. `infra/openhands/README.md` - Added OpenCode documentation section
11. `config/repos/agent-test-opencode.env` - New example config
12. `infra/opencode/run-opencode.sh` - New wrapper script

## Config Values Added

```python
# In AgentConfig (config.py)
opencode_command: str = "opencode"
opencode_timeout_seconds: int = 3600
opencode_extra_args: tuple[str, ...] = ()
opencode_experimental: bool = False
opencode_model: str = ""
opencode_agent: str = "build"
opencode_require_api_key: bool = False
opencode_api_key_env: str = "NVIDIA_API_KEY"
```

## Manual Testing Commands

```bash
# 1. Check doctor with OpenCode config
make -f Makefile.openhands doctor CONFIG=config/repos/agent-test-opencode.env

# 2. Run once with OpenCode
make -f Makefile.openhands run-once CONFIG=config/repos/agent-test-opencode.env

# 3. Check doctor for Aider (should still work)
make -f Makefile.openhands doctor CONFIG=config/repos/agent-test.env

# 4. Check doctor for OpenHands (should still work)
make -f Makefile.openhands doctor CONFIG=config/repos/agent-test-openhands.env

# 5. Run tests
PYTHONPATH=src pytest tests/test_engine.py tests/test_config.py tests/test_opencode_engine.py -v
```

## Rollback Notes
If issues arise:
1. Revert `SUPPORTED_ENGINES = ["aider", "openhands"]` in `engine.py`
2. Remove OpenCode config fields from `config.py`
3. Remove `opencode_engine.py` and `test_opencode_engine.py`
4. Remove `agent-test-opencode.env`
5. Remove `infra/opencode/`
6. Remove OpenCode-related code from `doctor.py`, `health.py`, `status.py`

## Known Limitations
1. **OpenCode CLI may not be installed** - Doctor check handles this gracefully
2. **CLI flags vary by version** - Engine probes `--help` defensively
3. **Provider setup required** - User must configure OpenCode providers separately
4. **API keys not stored** - Must be exported in shell (NVIDIA_API_KEY, etc.)
5. **No launchd service** - OpenCode only runs via `make run-once`
6. **Model format** - Must use provider/model format (e.g., `nvidia/qwen3-coder:30b`)

## Acceptance Criteria

### A. Regression Tests
```bash
make test
make doctor CONFIG=config/repos/agent-test.env
make doctor CONFIG=config/repos/agent-test-openhands.env
```
**Expected:**
- Aider still works
- OpenHands still works (or fails only for its own config)
- OpenCode changes did not break existing engines

### B. OpenCode Doctor
```bash
make -f Makefile.openhands doctor CONFIG=config/repos/agent-test-opencode.env
make -f Makefile.openhands health CONFIG=config/repos/agent-test-opencode.env
```
**Expected:**
- If opencode is installed, doctor/health show engine ok
- If opencode is missing, doctor/health clearly say command missing
- No secrets are printed

### C. OpenCode Issue-to-PR Test (if opencode installed/configured)
1. Stop stable service: `make stop-service || true`
2. Create GitHub issue with label `agent-run`:
   - Title: `Agent test OpenCode: add average function`
   - Body: `Edit calc.py to add an average(values) function. It should return sum(values) / len(values). If values is empty, raise ValueError. Keep the change minimal and add tests if tests exist.`
3. Run: `make -f Makefile.openhands run-once CONFIG=config/repos/agent-test-opencode.env`

**Expected:**
- OpenCode engine runs
- Target repo branch is edited
- Safety checks run
- PR is created if changes pass
- Run record includes `engine=opencode`
- Model field appears if `OPENCODE_MODEL` is configured
- No API key is printed

## Completion Checklist
- [x] OpenCode engine implementation
- [x] Engine registry updated
- [x] Config fields added
- [x] Example config created
- [x] Wrapper script created
- [x] Doctor/health updated
- [x] Run record/status updated
- [x] Tests added and passing
- [x] README updated
- [ ] Plan document created
- [ ] Commit with message: `REV15: add experimental OpenCode engine`