/**
 * migration_workflow.js — Phase 6 End-to-End Migration Workflow Orchestrator
 *
 * Coordinates live execution timeline, stats dashboard, virtual terminal logs,
 * configuration forms, and history reports under a unified guided pipeline.
 */

const MigrationWorkflow = (() => {
  let _pollingInterval = null;
  let _activeSessionId = null;
  let _historyRecords = [];
  let _aiSettings = null;
  let _terminalOpened = false;

  const TIMELINE_STEPS = [
    "Project Loaded",
    "Detecting Source Language",
    "Detecting Framework",
    "Analyzing Architecture",
    "Identifying Components",
    "Analyzing Dependencies",
    "Building Migration Plan",
    "Loading AI Provider",
    "Generating Controllers",
    "Generating Services",
    "Generating Repositories",
    "Generating Models",
    "Generating Configuration",
    "Generating Build Files",
    "Validating Generated Code",
    "Generating Validation Report",
    "Waiting for User Approval",
    "Applying Approved Files",
    "Refreshing Project",
    "Migration Completed Successfully"
  ];

  // ---------------------------------------------------------------------------
  // Module Init
  // ---------------------------------------------------------------------------

  async function init() {
    console.log('[MigrationWorkflow] Initializing Phase 6 Orchestrator UI...');
    _bindEvents();
    _initTimeline();
    await _loadAISettings();
    _startPolling();
  }

  function _bindEvents() {
    // Override Start button
    const startBtn = document.getElementById('btn-migration-start');
    if (startBtn) {
      // Remove any existing event listeners by cloning the button
      const newStartBtn = startBtn.cloneNode(true);
      startBtn.parentNode.replaceChild(newStartBtn, startBtn);
      newStartBtn.addEventListener('click', _startMigrationWorkflow);
    }

    // Override Reset button
    const resetBtn = document.getElementById('btn-migration-reset');
    if (resetBtn) {
      const newResetBtn = resetBtn.cloneNode(true);
      resetBtn.parentNode.replaceChild(newResetBtn, resetBtn);
      newResetBtn.addEventListener('click', _resetWorkflow);
    }

    // Orchestrator Actions
    document.getElementById('btn-wf-pause')?.addEventListener('click', _pauseWorkflow);
    document.getElementById('btn-wf-resume')?.addEventListener('click', _resumeWorkflow);
    document.getElementById('btn-wf-cancel')?.addEventListener('click', _cancelWorkflow);

    // AI Configuration Save
    document.getElementById('btn-save-ai-config')?.addEventListener('click', _saveAISettings);

    // Dynamic model listings on provider change
    document.getElementById('ai-provider-select')?.addEventListener('change', _onProviderChange);
  }

  // ---------------------------------------------------------------------------
  // Core Workflow Control
  // ---------------------------------------------------------------------------

  async function _startMigrationWorkflow() {
    try {
      const scope = document.querySelector('input[name="migration-scope"]:checked')?.value || 'project';
      const targetPath = document.getElementById('migration-target-path')?.value || '';
      const sourceLang = document.getElementById('migration-source-lang')?.value || 'auto';
      const targetLang = document.getElementById('migration-target-lang')?.value || 'java';
      
      const strategies = [];
      document.querySelectorAll('input[name="migration-strategy"]:checked').forEach(cb => {
        strategies.push(cb.value);
      });

      Toast.show('Starting guided code migration pipeline...', 'info');

      // Trigger start
      await API.migration.workflow.start(scope, targetPath, sourceLang, targetLang, strategies);
      _terminalOpened = false;

      // Lock UI controls
      _setInputsDisabled(true);
      _startPolling();
    } catch (err) {
      Toast.show(`Failed to start migration: ${err.message}`, 'error');
    }
  }

  async function _pauseWorkflow() {
    try {
      await API.migration.workflow.pause();
      Toast.show('Pausing migration workflow...', 'warning');
    } catch (err) {
      Toast.show(err.message, 'error');
    }
  }

  async function _resumeWorkflow() {
    try {
      await API.migration.workflow.resume();
      Toast.show('Resuming migration workflow...', 'success');
    } catch (err) {
      Toast.show(err.message, 'error');
    }
  }

  async function _cancelWorkflow() {
    const ok = await Helpers.confirmModal({
      title: 'Cancel Migration',
      message: 'Are you sure you want to cancel the active migration workflow? Any staged files will be abandoned.',
      confirmText: 'Cancel Workflow',
    });
    if (!ok) return;

    try {
      await API.migration.workflow.cancel();
      Toast.show('Migration cancelled.', 'info');
    } catch (err) {
      Toast.show(err.message, 'error');
    }
  }

  async function _resetWorkflow() {
    try {
      await API.migration.workflow.cancel();
      _stopPolling();
      _initTimeline();
      _resetDashboard();
      _setInputsDisabled(false);
      _terminalOpened = false;

      if (typeof MigrationAgent !== 'undefined') MigrationAgent.reset();
      if (typeof MigrationValidation !== 'undefined') MigrationValidation.reset();
      if (typeof MigrationApply !== 'undefined') {
        const changesSec = document.getElementById('migration-apply-section');
        if (changesSec) changesSec.style.display = 'none';
      }
      Toast.show('Workflow layout reset.', 'info');
    } catch (err) {
      console.error(err);
    }
  }

  // ---------------------------------------------------------------------------
  // Polling & Render State
  // ---------------------------------------------------------------------------

  function _startPolling() {
    _stopPolling();
    _pollingInterval = setInterval(_pollStatus, 1000);
    _pollStatus();
  }

  function _stopPolling() {
    if (_pollingInterval) {
      clearInterval(_pollingInterval);
      _pollingInterval = null;
    }
  }

  async function _pollStatus() {
    try {
      const data = await API.migration.workflow.status();
      _updateUI(data);

      if (data.status === 'completed' || data.status === 'failed') {
        _stopPolling();
        _setInputsDisabled(false);
      }
    } catch (err) {
      console.warn('[MigrationWorkflow] Polling status failed:', err);
    }
  }

  function _updateUI(data) {
    const status = data.status;

    // Progress Bar
    const progressFill = document.getElementById('migration-progress-bar');
    if (progressFill) {
      progressFill.style.width = `${data.progress}%`;
    }

    // Timeline steps list
    _renderTimeline(data.steps, data.current_step);

    // Dashboard values
    _setVal('wf-stat-status', status.toUpperCase());
    _setVal('wf-stat-step', data.current_step || '-');
    _setVal('wf-stat-time', `${(data.elapsed_time_ms / 1000).toFixed(1)}s`);
    _setVal('wf-stat-provider', data.provider_used.toUpperCase());
    _setVal('wf-stat-model', data.model_used || '-');
    _setVal('wf-stat-source', data.source_lang.toUpperCase());
    _setVal('wf-stat-target', data.target_lang.toUpperCase());
    _setVal('wf-stat-risk', data.risk_level);
    _setVal('wf-count-processed', data.files_processed);
    _setVal('wf-count-generated', data.files_generated);
    _setVal('wf-count-validated', data.files_validated);
    _setVal('wf-count-applied', data.files_applied);
    _setVal('wf-count-warnings', data.warnings);
    _setVal('wf-count-errors', data.errors);
    _setVal('wf-stat-complexity', data.files_processed > 15 ? 'High' : (data.files_processed > 5 ? 'Medium' : 'Low'));

    // Status Styling
    const statusEl = document.getElementById('wf-stat-status');
    if (statusEl) {
      statusEl.className = 'migration-stat-value';
      if (status === 'running') statusEl.classList.add('accent');
      else if (status === 'paused') statusEl.classList.add('warning');
      else if (status === 'waiting_for_approval') statusEl.classList.add('warning');
      else if (status === 'completed') statusEl.classList.add('success');
      else if (status === 'failed') statusEl.classList.add('error');
    }

    // Risk Styling
    const riskEl = document.getElementById('wf-stat-risk');
    if (riskEl) {
      riskEl.className = 'migration-stat-value';
      if (data.risk_level === 'High Risk' || data.risk_level === 'Critical') riskEl.classList.add('error');
      else if (data.risk_level === 'Warning' || data.risk_level === 'Medium') riskEl.classList.add('warning');
      else riskEl.classList.add('success');
    }

    // Error Overlay box
    const errorBox = document.getElementById('wf-error-box');
    if (status === 'failed' && data.error) {
      if (errorBox) {
        errorBox.style.display = 'block';
        document.getElementById('wf-error-message').textContent = data.error;
        document.getElementById('wf-error-suggestion').textContent = data.recovery_suggestion || 'Review compilation files or credentials.';
      }
    } else {
      if (errorBox) errorBox.style.display = 'none';
    }

    // Toggle Action buttons
    const btnPause = document.getElementById('btn-wf-pause');
    const btnResume = document.getElementById('btn-wf-resume');
    const btnCancel = document.getElementById('btn-wf-cancel');

    if (status === 'running') {
      if (btnPause) { btnPause.style.display = 'flex'; btnPause.disabled = false; }
      if (btnResume) btnResume.style.display = 'none';
      if (btnCancel) btnCancel.disabled = false;
    } else if (status === 'paused') {
      if (btnPause) btnPause.style.display = 'none';
      if (btnResume) { btnResume.style.display = 'flex'; btnResume.disabled = false; }
      if (btnCancel) btnCancel.disabled = false;
    } else {
      if (btnPause) { btnPause.style.display = 'flex'; btnPause.disabled = true; }
      if (btnResume) btnResume.style.display = 'none';
      if (btnCancel) btnCancel.disabled = true;
    }

    // Terminal log integration
    if (data.terminal_session_id && !_terminalOpened && typeof TerminalManager !== 'undefined') {
      _terminalOpened = true;
      TerminalManager.openCustomTerminal(data.terminal_session_id, 'Code Migration');
    }

    // Trigger child views once stages complete
    if (status === 'waiting_for_approval') {
      // Trigger display of Generated files tree
      const genSection = document.getElementById('migration-gen-section');
      if (genSection && genSection.style.display === 'none') {
        genSection.style.display = 'block';
        if (typeof MigrationAgent !== 'undefined') MigrationAgent.loadGeneratedFiles();
      }

      // Trigger display of validation report table
      const valSection = document.getElementById('migration-validation-section');
      if (valSection && valSection.style.display === 'none') {
        valSection.style.display = 'block';
        if (typeof MigrationValidation !== 'undefined') MigrationValidation.loadReport();
      }

      // Trigger display of apply section
      const applySection = document.getElementById('migration-apply-section');
      if (applySection && applySection.style.display === 'none') {
        applySection.style.display = 'block';
        if (typeof MigrationApply !== 'undefined') MigrationApply.onValidationComplete();
      }
    }

    if (status === 'completed') {
      // Ensure apply section details load successfully
      const applySection = document.getElementById('migration-apply-section');
      if (applySection && applySection.style.display === 'none') {
        applySection.style.display = 'block';
      }
      if (typeof MigrationApply !== 'undefined') {
        MigrationApply.loadHistory();
      }
    }
  }

  function _renderTimeline(steps, currentStepName) {
    const list = document.getElementById('migration-steps-log');
    if (!list) return;

    list.innerHTML = '';
    steps.forEach(s => {
      const row = document.createElement('div');
      row.className = 'migration-step-row';
      if (s.step === currentStepName) {
        row.classList.add('active');
      }

      let dotClass = 'waiting';
      let dotContent = '';
      
      if (s.status === 'completed') {
        dotClass = 'completed';
        dotContent = '✓';
      } else if (s.status === 'running') {
        dotClass = 'running';
        // spinner
        dotContent = '<span class="timeline-spinner"></span>';
      } else if (s.status === 'failed') {
        dotClass = 'failed';
        dotContent = '✗';
      }

      const durationText = s.duration_ms ? ` (${(s.duration_ms / 1000).toFixed(1)}s)` : '';
      const timeText = s.timestamp ? `<span class="step-time">${s.timestamp}</span>` : '';

      row.innerHTML = `
        <span class="migration-step-dot ${dotClass}">${dotContent}</span>
        <span class="migration-step-text">${s.step}${durationText}</span>
        ${timeText}
      `;
      list.appendChild(row);
    });
  }

  function _initTimeline() {
    const list = document.getElementById('migration-steps-log');
    if (!list) return;
    list.innerHTML = '';
    TIMELINE_STEPS.forEach(step => {
      const row = document.createElement('div');
      row.className = 'migration-step-row';
      row.innerHTML = `
        <span class="migration-step-dot waiting"></span>
        <span class="migration-step-text">${step}</span>
      `;
      list.appendChild(row);
    });
  }

  function _resetDashboard() {
    _setVal('wf-stat-status', 'IDLE');
    _setVal('wf-stat-step', '-');
    _setVal('wf-stat-time', '0.0s');
    _setVal('wf-stat-provider', '-');
    _setVal('wf-stat-model', '-');
    _setVal('wf-stat-source', '-');
    _setVal('wf-stat-target', '-');
    _setVal('wf-stat-risk', '-');
    _setVal('wf-count-processed', '0');
    _setVal('wf-count-generated', '0');
    _setVal('wf-count-validated', '0');
    _setVal('wf-count-applied', '0');
    _setVal('wf-count-warnings', '0');
    _setVal('wf-count-errors', '0');
    _setVal('wf-stat-complexity', '-');
    
    const errBox = document.getElementById('wf-error-box');
    if (errBox) errBox.style.display = 'none';

    const bar = document.getElementById('migration-progress-bar');
    if (bar) bar.style.width = '0%';
  }

  function _setVal(id, v) {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  }

  function _setInputsDisabled(disabled) {
    // Left Configuration options
    document.querySelectorAll('input[name="migration-scope"]').forEach(r => r.disabled = disabled);
    const targetPath = document.getElementById('migration-target-path');
    if (targetPath) targetPath.disabled = disabled;
    const sourceLang = document.getElementById('migration-source-lang');
    if (sourceLang) sourceLang.disabled = disabled;
    const targetLang = document.getElementById('migration-target-lang');
    if (targetLang) targetLang.disabled = disabled;
    document.querySelectorAll('input[name="migration-strategy"]').forEach(c => c.disabled = disabled);

    // Start buttons
    const startBtn = document.getElementById('btn-migration-start');
    if (startBtn) startBtn.disabled = disabled;

    // AI Settings options
    document.getElementById('ai-provider-select').disabled = disabled;
    document.getElementById('ai-model-select').disabled = disabled;
    document.getElementById('ai-temperature-input').disabled = disabled;
    document.getElementById('ai-timeout-input').disabled = disabled;
    document.getElementById('ai-context-size-input').disabled = disabled;
    const saveBtn = document.getElementById('btn-save-ai-config');
    if (saveBtn) saveBtn.disabled = disabled;
  }

  // ---------------------------------------------------------------------------
  // AI Settings Management
  // ---------------------------------------------------------------------------

  async function _loadAISettings() {
    try {
      const summary = await API.agent.settings();
      _aiSettings = summary;

      // Populate Provider select
      const providerSel = document.getElementById('ai-provider-select');
      if (providerSel) {
        providerSel.innerHTML = '';
        Object.keys(summary.providers).forEach(provKey => {
          const opt = document.createElement('option');
          opt.value = provKey;
          opt.textContent = provKey.charAt(0).toUpperCase() + provKey.slice(1);
          providerSel.appendChild(opt);
        });
        providerSel.value = summary.current_provider;
      }

      // Populate Model select based on active provider
      _populateModels(summary.current_provider);

      // Temperature, Timeout, Context
      const activeCfg = summary.providers[summary.current_provider] || {};
      const tempInput = document.getElementById('ai-temperature-input');
      if (tempInput) tempInput.value = activeCfg.temperature !== undefined ? activeCfg.temperature : 0.2;

      const timeoutInput = document.getElementById('ai-timeout-input');
      if (timeoutInput) timeoutInput.value = activeCfg.timeout !== undefined ? activeCfg.timeout : 120;

      const contextInput = document.getElementById('ai-context-size-input');
      if (contextInput) {
        contextInput.value = activeCfg.context_size || '4096';
      }
    } catch (err) {
      console.warn('[MigrationWorkflow] Failed to load AI settings:', err);
    }
  }

  function _populateModels(providerKey) {
    const modelSel = document.getElementById('ai-model-select');
    if (!modelSel || !_aiSettings) return;

    modelSel.innerHTML = '';
    const activeCfg = _aiSettings.providers[providerKey] || {};

    if (providerKey === 'ollama') {
      const ollamaModels = _aiSettings.diagnostics?.ollama_models || [];
      if (ollamaModels.length > 0) {
        ollamaModels.forEach(m => {
          const opt = document.createElement('option');
          opt.value = m;
          opt.textContent = m;
          modelSel.appendChild(opt);
        });
      } else {
        const opt = document.createElement('option');
        opt.value = activeCfg.model || 'qwen2.5-coder:7b';
        opt.textContent = `${activeCfg.model || 'qwen2.5-coder:7b'} (Not detected)`;
        modelSel.appendChild(opt);
      }
    } else {
      // Non-Ollama models (hardcoded options from provider defaults)
      const modelMap = {
        gemini: ['gemini-2.5-flash', 'gemini-1.5-pro', 'gemini-2.0-flash-exp'],
        openai: ['gpt-4o-mini', 'gpt-4o', 'gpt-4-turbo'],
        groq: ['llama-3.3-70b-versatile', 'mixtral-8x7b-32768'],
        openrouter: ['openai/gpt-4o-mini', 'anthropic/claude-3-haiku']
      };
      const list = modelMap[providerKey] || [activeCfg.model || 'default'];
      list.forEach(m => {
        const opt = document.createElement('option');
        opt.value = m;
        opt.textContent = m;
        modelSel.appendChild(opt);
      });
    }

    modelSel.value = activeCfg.model || modelSel.options[0]?.value || '';
  }

  function _onProviderChange() {
    const provKey = document.getElementById('ai-provider-select').value;
    _populateModels(provKey);

    // Match temperature/timeout inputs to newly selected provider configuration
    if (_aiSettings && _aiSettings.providers[provKey]) {
      const cfg = _aiSettings.providers[provKey];
      const tempInput = document.getElementById('ai-temperature-input');
      if (tempInput) tempInput.value = cfg.temperature !== undefined ? cfg.temperature : 0.2;

      const timeoutInput = document.getElementById('ai-timeout-input');
      if (timeoutInput) timeoutInput.value = cfg.timeout !== undefined ? cfg.timeout : 120;
    }
  }

  async function _saveAISettings() {
    const saveBtn = document.getElementById('btn-save-ai-config');
    if (saveBtn) { saveBtn.disabled = true; saveBtn.textContent = 'Saving...'; }

    try {
      const provider = document.getElementById('ai-provider-select').value;
      const model = document.getElementById('ai-model-select').value;
      const temperature = parseFloat(document.getElementById('ai-temperature-input').value);
      const timeout = parseInt(document.getElementById('ai-timeout-input').value);
      const contextSize = parseInt(document.getElementById('ai-context-size-input').value);

      const payload = {
        current_provider: provider,
        providers: {
          [provider]: {
            model: model,
            temperature: temperature,
            timeout: timeout,
            context_size: contextSize
          }
        }
      };

      const res = await API.agent.updateSettings(payload);
      _aiSettings = res.settings;
      Toast.show('AI Settings updated successfully ✓', 'success');
    } catch (err) {
      Toast.show(`Failed to save settings: ${err.message}`, 'error');
    } finally {
      if (saveBtn) { saveBtn.disabled = false; saveBtn.textContent = 'Save AI Settings'; }
    }
  }

  return { init };
})();

// Auto-register on load if Migration module is instantiated
document.addEventListener('DOMContentLoaded', () => {
  EventBus.on('project:opened', () => {
    MigrationWorkflow.init();
  });
  
  // Custom timeline CSS animations
  const style = document.createElement('style');
  style.innerHTML = `
    .timeline-spinner {
      display: inline-block;
      width: 10px;
      height: 10px;
      border: 2px solid rgba(139, 92, 246, 0.3);
      border-radius: 50%;
      border-top-color: var(--color-accent-hover);
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }
    .migration-step-dot.completed {
      background: var(--color-success);
      color: var(--color-surface-1);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 8px;
      font-weight: bold;
    }
    .migration-step-dot.failed {
      background: var(--color-error);
      color: var(--color-surface-1);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 8px;
      font-weight: bold;
    }
    .migration-step-dot.running {
      background: transparent;
      display: flex;
      align-items: center;
      justify-content: center;
      border: none;
    }
    .step-time {
      margin-left: auto;
      font-size: 10px;
      color: var(--color-text-secondary);
    }
  `;
  document.head.appendChild(style);
});
