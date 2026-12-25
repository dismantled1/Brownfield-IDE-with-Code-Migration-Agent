"""
Migration Workflow Service — Coordinates all Migration Agent phases end-to-end.
Manages workflow state, tracks timeline progress, handles pause/resume/cancellation,
interfaces with virtual terminal logging, and maintains execution history.
"""

from __future__ import annotations

import os
import json
import time
import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

from backend.models.schemas import (
    MigrationAnalysisRequest,
    MigrationGenerateRequest,
    ApplyRequest,
    MigrationRecord,
    FinalReport,
)
from backend.services.migration_service import migration_service
from backend.services.migration_agent_service import migration_agent_service
from backend.services.migration_validation_service import migration_validation_service
from backend.services.migration_apply_service import migration_apply_service
from backend.services.terminal_service import terminal_manager, MigrationLogTerminalSession
from backend.services.llm.config import config_manager

logger = logging.getLogger(__name__)

_BASE = Path.home() / ".brownfield-ide"
_WORKFLOW_HISTORY_FILE = _BASE / "migration_workflow_history.json"

TIMELINE_STEPS = [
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
    "Migration Completed Successfully",
]


class MigrationWorkflowService:
    """Orchestrates code migration end-to-end."""

    def __init__(self) -> None:
        self.status = "idle"  # idle, running, paused, waiting_for_approval, applying, completed, failed
        self.current_step = "Project Loaded"
        self.progress = 0.0
        self.error_message = ""
        self.recovery_suggestion = ""
        self.start_time: float = 0.0
        self.elapsed_time_ms: float = 0.0
        self.workflow_id: Optional[str] = None
        self.project_root: Optional[str] = None

        # Step tracking: step_name -> {status, start_time, duration_ms}
        self.step_states: Dict[str, Dict[str, Any]] = {}
        self._init_steps()

        # Configs used during run
        self.provider_used: str = "offline"
        self.model_used: str = ""
        self.source_lang: str = "auto"
        self.target_lang: str = "java"
        self.scope: str = "project"
        
        self.warnings_count = 0
        self.errors_count = 0
        self.files_processed = 0
        self.files_generated = 0
        self.files_validated = 0
        self.files_applied = 0
        self.risk_level = "Low"

        self.terminal_session_id: Optional[str] = None
        self._active_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._history: List[Dict[str, Any]] = []
        self._load_history()

    def _init_steps(self) -> None:
        self.step_states = {
            step: {
                "step": step,
                "status": "waiting",  # waiting, running, completed, failed
                "timestamp": "",
                "duration_ms": 0.0,
            }
            for step in TIMELINE_STEPS
        }

    # ------------------------------------------------------------------
    # Lifecycle Control
    # ------------------------------------------------------------------

    def start_workflow(self, project_root: str, analysis_req: MigrationAnalysisRequest) -> None:
        """Trigger background workflow task."""
        if self._active_task and not self._active_task.done():
            self._active_task.cancel()
        self._active_task = asyncio.create_task(self.run_workflow(project_root, analysis_req))

    def cancel_workflow(self) -> None:
        """Abort active workflow execution."""
        if self._active_task and not self._active_task.done():
            self._active_task.cancel()
        self.status = "failed"
        self.error_message = "Migration cancelled by user."
        self.recovery_suggestion = "You can modify configuration options and start a new migration."
        self._update_current_step_status("failed")
        self._log_terminal("\r\n\x1b[31m[CANCELLED] Migration aborted by user.\x1b[0m")
        if self.terminal_session_id:
            terminal_manager.kill_session(self.terminal_session_id)
            self.terminal_session_id = None

    def pause_workflow(self) -> None:
        """Pause active workflow."""
        if self.status == "running":
            self.status = "paused"
            self._log_terminal("\x1b[33m[PAUSED] Workflow execution suspended.\x1b[0m")

    def resume_workflow(self) -> None:
        """Resume execution of paused workflow."""
        if self.status == "paused":
            self.status = "running"
            self._log_terminal("\x1b[32m[RESUMED] Workflow execution resumed.\x1b[0m")

    async def _pause_gate(self) -> None:
        """Blocks execution if workflow is paused."""
        while self.status == "paused":
            await asyncio.sleep(0.2)

    # ------------------------------------------------------------------
    # Background Pipeline
    # ------------------------------------------------------------------

    async def run_workflow(self, project_root: str, req: MigrationAnalysisRequest) -> None:
        async with self._lock:
            try:
                self.status = "running"
                self.progress = 0.0
                self.error_message = ""
                self.recovery_suggestion = ""
                self.start_time = time.time()
                self.elapsed_time_ms = 0.0
                self.workflow_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
                self.project_root = project_root
                self._init_steps()

                # Snapshot settings
                prov = config_manager.current_provider
                self.provider_used = prov
                self.model_used = config_manager.get_model(prov)
                self.source_lang = req.source_lang or "auto"
                self.target_lang = req.target_lang or "java"
                self.scope = req.scope

                self.warnings_count = 0
                self.errors_count = 0
                self.files_processed = 0
                self.files_generated = 0
                self.files_validated = 0
                self.files_applied = 0
                self.risk_level = "Low"

                # Setup virtual log terminal
                self.terminal_session_id = f"migration-log-{self.workflow_id}"
                term = MigrationLogTerminalSession(self.terminal_session_id, project_root)
                terminal_manager.register_session(term)
                term.start()

                self._log_terminal(f"Selected Provider: \x1b[1;36m{self.provider_used.upper()}\x1b[0m | Model: \x1b[90m{self.model_used}\x1b[0m")
                self._log_terminal(f"Source Language: \x1b[1m{self.source_lang.upper()}\x1b[0m -> Target Language: \x1b[1;32m{self.target_lang.upper()}\x1b[0m")
                self._log_terminal(f"Migration Scope: \x1b[36m{self.scope}\x1b[0m\r\n")

                # ============================================================
                # Phase 2: DETERMINISTIC SCAN & ANALYSIS
                # ============================================================
                self._log_terminal("\x1b[1;35m>>> Starting Phase 2: Static Analysis...\x1b[0m")
                self._log_terminal("Scanning project files...")
                
                # We trigger background analysis task
                migration_service.trigger_analysis(project_root, req)
                
                # Poll analysis status and map steps 1 to 7
                await self._poll_sub_service(
                    service=migration_service,
                    step_mapping={
                        "Project Loaded": "Project Loaded",
                        "Detecting Source Language": "Detecting Source Language",
                        "Detecting Framework": "Detecting Framework",
                        "Detecting Three-Tier Architecture": "Analyzing Architecture",
                        "Analyzing Project Structure": "Analyzing Architecture",
                        "Identifying Modules": "Identifying Components",
                        "Analyzing Dependencies": "Analyzing Dependencies",
                        "Building Migration Plan": "Building Migration Plan",
                    },
                    progress_start=0.0,
                    progress_end=35.0
                )
                
                # Check for analysis results
                plan = migration_service.active_plan
                if not plan or migration_service.status == "failed":
                    err_msg = migration_service.error_message or "Analysis step failed."
                    self.recovery_suggestion = "Ensure project files are accessible and contain no parsing errors."
                    raise WorkflowError(err_msg)

                self.files_processed = plan.total_files_count
                self._log_terminal(f"\x1b[32m✓ Analysis Complete. Found {plan.included_files_count} file(s) in scope.\x1b[0m\r\n")

                # ============================================================
                # Phase 3: AI CODE MIGRATION GENERATION
                # ============================================================
                await self._pause_gate()
                self._log_terminal("\x1b[1;35m>>> Starting Phase 3: Code Generation...\x1b[0m")
                self._log_terminal("Initializing AI translation environment...")

                gen_req = MigrationGenerateRequest(
                    scope=req.scope,
                    target_path=req.target_path,
                    source_lang=req.source_lang,
                    target_lang=req.target_lang,
                    strategies=req.strategies or [],
                    max_files=40
                )
                migration_agent_service.trigger_generation(project_root, gen_req)

                # Poll generation and map steps 8 to 14
                await self._poll_sub_service(
                    service=migration_agent_service,
                    step_mapping={
                        "Preparing AI Context": "Loading AI Provider",
                        "Loading Migration Plan": "Loading AI Provider",
                        "Loading Provider": "Loading AI Provider",
                        "Generating Controllers": "Generating Controllers",
                        "Generating Services": "Generating Services",
                        "Generating Repositories": "Generating Repositories",
                        "Generating Models": "Generating Models",
                        "Generating Configuration": "Generating Configuration",
                        "Generating Build Files": "Generating Build Files",
                        "Building Generated Project": "Generating Build Files",
                    },
                    progress_start=35.0,
                    progress_end=70.0
                )

                if migration_agent_service.status == "failed":
                    err_msg = migration_agent_service.error_message or "Generation step failed."
                    # Heuristics for generator failures
                    if "offline" in self.provider_used.lower() or "unreachable" in err_msg.lower():
                        self.recovery_suggestion = f"AI Provider '{self.provider_used}' is unavailable. Start Ollama locally or verify API credentials."
                    else:
                        self.recovery_suggestion = "Verify your context limits, or reduce the migration scope to single files."
                    raise WorkflowError(err_msg)

                summary = migration_agent_service.get_status().summary
                self.files_generated = summary.files_generated
                self._log_terminal(f"\x1b[32m✓ Generation Complete. Generated {summary.files_generated} file(s) in staging.\x1b[0m\r\n")

                # ============================================================
                # Phase 4: MIGRATION CODE VALIDATION
                # ============================================================
                await self._pause_gate()
                self._log_terminal("\x1b[1;35m>>> Starting Phase 4: Code Validation...\x1b[0m")
                self._log_terminal("Validating code integrity and structure...")

                migration_validation_service.trigger_validation()

                await self._poll_sub_service(
                    service=migration_validation_service,
                    step_mapping={
                        "Loading Generated Files": "Validating Generated Code",
                        "Syntax Validation": "Validating Generated Code",
                        "Dependency Validation": "Validating Generated Code",
                        "Architecture Validation": "Validating Generated Code",
                        "Configuration Validation": "Validating Generated Code",
                        "Consistency Validation": "Validating Generated Code",
                        "Risk Analysis": "Validating Generated Code",
                        "Building Validation Report": "Generating Validation Report",
                    },
                    progress_start=70.0,
                    progress_end=90.0
                )

                if migration_validation_service.status == "failed":
                    err_msg = migration_validation_service.error_message or "Validation step failed."
                    self.recovery_suggestion = "Check syntax of target language stubs or build manifest configurations."
                    raise WorkflowError(err_msg)

                report = migration_validation_service.report
                if report:
                    self.files_validated = len(report.files)
                    self.warnings_count = report.summary.warnings
                    self.errors_count = report.summary.failed
                    self.risk_level = report.risk_level

                self._log_terminal(f"\x1b[32m✓ Validation Complete. Validation Score: {report.validation_score if report else 0}%\x1b[0m")
                self._log_terminal(f"Passed: {report.summary.passed if report else 0} | Warnings: {self.warnings_count} | Failed: {self.errors_count}\r\n")

                # ============================================================
                # Step 17: Waiting for User Approval (Pause Stage)
                # ============================================================
                self.status = "waiting_for_approval"
                self.progress = 90.0
                self._log_terminal("\x1b[1;33m>>> Awaiting Developer Validation Review & Approval...\x1b[0m")
                self._log_terminal("Verify generated code comparison tables before applying changes.")
                
                self._update_step_status("Waiting for User Approval", "running")

            except asyncio.CancelledError:
                self.status = "failed"
                self.error_message = "Workflow was cancelled."
                self._log_terminal("\r\n\x1b[31m[CANCELLED] Active task cancelled.\x1b[0m")
                self._update_current_step_status("failed")
            except WorkflowError as exc:
                self.status = "failed"
                self.error_message = str(exc)
                self._log_terminal(f"\r\n\x1b[31m[ERROR] Workflow failed: {exc}\x1b[0m")
                self._update_current_step_status("failed")
            except Exception as exc:
                self.status = "failed"
                self.error_message = f"Unexpected pipeline failure: {exc}"
                self.recovery_suggestion = "Consult backend logs for traceback info."
                self._log_terminal(f"\r\n\x1b[31m[ERROR] Unexpected error: {exc}\x1b[0m")
                self._update_current_step_status("failed")

    async def _poll_sub_service(
        self, service: Any, step_mapping: Dict[str, str], progress_start: float, progress_end: float
    ) -> None:
        """Polls sub-service progress and maps intermediate steps to timeline."""
        last_step = ""
        while service.status in ("running", "analyzing", "generating", "validating"):
            await asyncio.sleep(0.15)
            await self._pause_gate()
            
            # Recalculate elapsed time
            self.elapsed_time_ms = round((time.time() - self.start_time) * 1000, 1)

            # Interpolate progress percentage
            sub_progress = getattr(service, "progress", 0.0) / 100.0
            self.progress = progress_start + (sub_progress * (progress_end - progress_start))

            # Match active steps
            sub_step = getattr(service, "current_step", "")
            mapped_step = step_mapping.get(sub_step)

            if mapped_step and mapped_step != last_step:
                if last_step:
                    self._update_step_status(last_step, "completed")
                self._update_step_status(mapped_step, "running")
                last_step = mapped_step

            # Write logs to virtual PTY
            logs = getattr(service, "step_logs", [])
            if logs:
                last_log = logs[-1]
                detail = last_log.get("detail", "")
                step_name = last_log.get("step", "")
                mapped_name = step_mapping.get(step_name)
                # Avoid repeat printing
                if detail and getattr(self, "_last_printed_detail", "") != detail:
                    self._log_terminal(f"  \x1b[90m[{mapped_name or 'System'}]\x1b[0m {detail}")
                    self._last_printed_detail = detail

        # Mark final step as completed
        if last_step:
            self._update_step_status(last_step, "completed")

    # ------------------------------------------------------------------
    # Applying / Refresh / Rollback
    # ------------------------------------------------------------------

    async def apply_migration(self, applied_by: Optional[str] = None) -> FinalReport:
        """Transition and apply migration changes."""
        if self.status != "waiting_for_approval":
            raise WorkflowError("Migration can only be applied when in 'waiting_for_approval' state.")

        self.status = "applying"
        self._update_step_status("Waiting for User Approval", "completed")
        self._update_step_status("Applying Approved Files", "running")
        self._log_terminal("\x1b[1;35m>>> Starting Phase 5: Applying Approved Files...\x1b[0m")
        self._log_terminal("Backing up modified project files...")

        try:
            report = await asyncio.to_thread(migration_apply_service.apply, applied_by=applied_by)
            self.files_applied = len(report.applied_files)
            self._log_terminal(f"\x1b[32m✓ Applied approved files successfully. Record: {report.migration_id}\x1b[0m")
            self._update_step_status("Applying Approved Files", "completed")

            # Refresh project structures
            self._update_step_status("Refreshing Project", "running")
            self._log_terminal("Refreshing IDE components, indexers, and graphs...")
            
            # Synchronous refresh (rebuilds search, indexers, metadata)
            await asyncio.to_thread(self._refresh_components, self.project_root)
            self._update_step_status("Refreshing Project", "completed")
            self._log_terminal("\x1b[32m✓ Workspace refreshed successfully.\x1b[0m")

            # Final completed state
            self.status = "completed"
            self._update_step_status("Migration Completed Successfully", "completed")
            self._log_terminal("\r\n\x1b[1;32m[COMPLETE] Migration completed successfully! ✓\x1b[0m")
            
            # Kill log session gracefully
            if self.terminal_session_id:
                terminal_manager.kill_session(self.terminal_session_id)
                self.terminal_session_id = None

            # Persist workflow run history
            self._save_history_record(report)
            return report

        except Exception as exc:
            self.status = "failed"
            self.error_message = f"Apply migration failed: {exc}"
            self.recovery_suggestion = "Verify project filesystem write permissions or rollback the backup workspace."
            self._log_terminal(f"\r\n\x1b[31m[ERROR] Apply migration failed: {exc}\x1b[0m")
            self._update_step_status("Applying Approved Files", "failed")
            raise WorkflowError(self.error_message)

    def _refresh_components(self, project_root: str) -> None:
        """Call internal services to refresh search index, metadata, impact graphs."""
        migration_apply_service._refresh_workspace(project_root)

    async def rollback_migration(self, migration_id: str) -> Dict[str, Any]:
        """Rollback migration to original project backup."""
        self._log_terminal(f"\x1b[35m[ROLLBACK] Initiating rollback for record {migration_id}...\x1b[0m")
        try:
            res = await asyncio.to_thread(migration_apply_service.rollback, migration_id)
            self._log_terminal(f"\x1b[32m✓ Rollback complete. Restored: {res.get('restored', 0)} | Removed: {res.get('removed', 0)}\x1b[0m")
            
            # Update workflow history record to show it was rolled back
            for h in self._history:
                if h.get("migration_id") == migration_id:
                    h["rollback_available"] = False
                    h["rolled_back"] = True
            self._persist_history()

            return res
        except Exception as exc:
            self._log_terminal(f"\x1b[31m[ERROR] Rollback failed: {exc}\x1b[0m")
            raise WorkflowError(f"Rollback failed: {exc}")

    # ------------------------------------------------------------------
    # Status Helpers
    # ------------------------------------------------------------------

    def get_status(self) -> Dict[str, Any]:
        """Fetch current orchestrator status packet."""
        # Calculate active elapsed time
        if self.status in ("running", "applying"):
            self.elapsed_time_ms = round((time.time() - self.start_time) * 1000, 1)

        steps_list = [self.step_states[step] for step in TIMELINE_STEPS]

        # Gather diagnostic suggestion if failed
        sugg = self.recovery_suggestion
        if self.status == "failed" and not sugg:
            sugg = "Examine logs and configure alternative AI models/settings."

        return {
            "workflow_id": self.workflow_id,
            "status": self.status,
            "progress": round(self.progress, 1),
            "current_step": self.current_step,
            "error": self.error_message or None,
            "recovery_suggestion": sugg or None,
            "elapsed_time_ms": self.elapsed_time_ms,
            "terminal_session_id": self.terminal_session_id,
            
            # Stats & metadata
            "provider_used": self.provider_used,
            "model_used": self.model_used,
            "source_lang": self.source_lang,
            "target_lang": self.target_lang,
            "scope": self.scope,
            "warnings": self.warnings_count,
            "errors": self.errors_count,
            "risk_level": self.risk_level,
            "files_processed": self.files_processed,
            "files_generated": self.files_generated,
            "files_validated": self.files_validated,
            "files_applied": self.files_applied,
            
            # Timeline steps
            "steps": steps_list,
        }

    # ------------------------------------------------------------------
    # Step Status Mutators
    # ------------------------------------------------------------------

    def _update_step_status(self, step_name: str, status: str) -> None:
        if step_name not in self.step_states:
            return
        
        state = self.step_states[step_name]
        state["status"] = status
        
        if status == "running":
            state["timestamp"] = time.strftime("%H:%M:%S")
            state["_start"] = time.time()
            self.current_step = step_name
        elif status == "completed":
            start = state.pop("_start", None)
            if start:
                state["duration_ms"] = round((time.time() - start) * 1000, 1)
        elif status == "failed":
            start = state.pop("_start", None)
            if start:
                state["duration_ms"] = round((time.time() - start) * 1000, 1)

    def _update_current_step_status(self, status: str) -> None:
        self._update_step_status(self.current_step, status)

    def _log_terminal(self, text: str) -> None:
        """Pushes logs directly to PTY log stream."""
        if self.terminal_session_id:
            term = terminal_manager.get_session(self.terminal_session_id)
            if term and hasattr(term, "log"):
                term.log(text)

    # ------------------------------------------------------------------
    # Run History Storage
    # ------------------------------------------------------------------

    def get_history(self) -> List[Dict[str, Any]]:
        return list(reversed(self._history))

    def _load_history(self) -> None:
        try:
            if _WORKFLOW_HISTORY_FILE.exists():
                self._history = json.loads(_WORKFLOW_HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning(f"Could not load workflow history: {exc}")
            self._history = []

    def _save_history_record(self, report: FinalReport) -> None:
        duration = round((time.time() - self.start_time) * 1000, 1)
        record = {
            "migration_id": report.migration_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "provider": self.provider_used,
            "model": self.model_used,
            "source_language": self.source_lang,
            "target_language": self.target_lang,
            "scope": self.scope,
            "files_generated": len(report.new_files) + len(report.modified_files),
            "files_applied": len(report.applied_files),
            "validation_score": report.summary.get("validation_score", 100.0),
            "rollback_available": True,
            "rolled_back": False,
            "duration": duration,
        }
        self._history.append(record)
        self._persist_history()

    def _persist_history(self) -> None:
        try:
            _BASE.mkdir(parents=True, exist_ok=True)
            _WORKFLOW_HISTORY_FILE.write_text(
                json.dumps(self._history, indent=2), encoding="utf-8"
            )
        except Exception as exc:
            logger.error(f"Failed to write workflow history: {exc}")


class WorkflowError(Exception):
    """Raised for workflow orchestrator errors."""


# Global singleton instance
workflow_service = MigrationWorkflowService()
