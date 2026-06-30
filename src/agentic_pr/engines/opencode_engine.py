from __future__ import annotations

import time

from agentic_pr.command import run
from agentic_pr.config import AgentConfig
from agentic_pr.engines.base import CodingEngine, EngineDoctorResult, EngineRequest, EngineResult


class OpenCodeEngine(CodingEngine):
    """Experimental OpenCode engine implementation.

    OpenCode is a coding agent CLI that can run with various providers.
    The CLI surface may vary across versions, so this runner probes
    `opencode --help` and chooses a prompt file or prompt text mode
    defensively. The orchestrator still owns git, GitHub, validation, and PR
    creation.
    """

    def __init__(
        self,
        *,
        command: str = "opencode",
        extra_args: tuple[str, ...] = (),
        model: str | None = None,
        agent: str | None = None,
    ) -> None:
        self.command = command
        self.extra_args = extra_args
        self.model = model
        self.agent = agent

    @property
    def name(self) -> str:
        return "opencode"

    def run(self, request: EngineRequest) -> EngineResult:
        started_at = time.strftime("%Y-%m-%dT%H:%M:%S")

        request.repo_path.mkdir(parents=True, exist_ok=True)
        request.prompt_file.parent.mkdir(parents=True, exist_ok=True)
        request.prompt_file.write_text(request.prompt_text or "")
        if request.log_file:
            request.log_file.parent.mkdir(parents=True, exist_ok=True)

        help_text = self._read_help_text()
        args = self._build_command(request, help_text)
        env = dict(request.env or {})
        if request.model:
            env.setdefault("OPENCODE_MODEL", request.model)
        if self.model:
            env.setdefault("OPENCODE_MODEL", self.model)
        result = run(
            args,
            cwd=request.repo_path,
            check=False,
            timeout=request.timeout_seconds,
            env=env,
        )

        finished_at = time.strftime("%Y-%m-%dT%H:%M:%S")
        log_content = result.stdout + result.stderr
        if result.timed_out:
            log_content += f"\nOpenCode timed out after {request.timeout_seconds} seconds.\n"
        if request.log_file:
            request.log_file.write_text(log_content)

        error_summary = None
        if result.timed_out:
            error_summary = f"OpenCode timed out after {request.timeout_seconds} seconds"
        elif result.returncode != 0:
            detail = self._summarize_output(result.stderr or result.stdout)
            error_summary = detail or f"OpenCode exited with code {result.returncode}"

        return EngineResult(
            engine_name=self.name,
            ok=result.returncode == 0 and not result.timed_out,
            exit_code=result.returncode,
            timed_out=result.timed_out,
            log_file=request.log_file,
            stdout_tail=result.stdout[-2000:] if result.stdout else None,
            stderr_tail=result.stderr[-2000:] if result.stderr else None,
            error_summary=error_summary,
            started_at=started_at,
            finished_at=finished_at,
        )

    def doctor(self, config: AgentConfig) -> EngineDoctorResult:
        if not config.opencode_experimental:
            return EngineDoctorResult(
                name=self.name,
                status="warn",
                message="OpenCode is configured but OPENCODE_EXPERIMENTAL is false",
            )

        which_result = run(["which", config.opencode_command], check=False)
        if which_result.returncode != 0:
            return EngineDoctorResult(
                name=self.name,
                status="fail",
                message=f"OpenCode command not found: {config.opencode_command}",
            )

        probe = run([config.opencode_command, "--version"], check=False, timeout=10)
        if probe.returncode != 0:
            probe = run([config.opencode_command, "--help"], check=False, timeout=10)
        if probe.returncode != 0:
            detail = self._summarize_output(probe.stderr or probe.stdout)
            return EngineDoctorResult(
                name=self.name,
                status="fail",
                message=detail or f"OpenCode command check failed: {config.opencode_command}",
            )

        return EngineDoctorResult(
            name=self.name,
            status="ok",
            message=f"OpenCode available via {config.opencode_command} (experimental)",
        )

    def _read_help_text(self) -> str:
        result = run([self.command, "--help"], check=False, timeout=10)
        if result.returncode != 0:
            return ""
        return f"{result.stdout}\n{result.stderr}"

    def _build_command(self, request: EngineRequest, help_text: str) -> list[str]:
        args = [self.command]

        # Check for run subcommand support
        if "run" in help_text:
            args.append("run")

        # Add model if configured
        model = request.model or self.model
        if model and self._supports_flag(help_text, "--model"):
            args.extend(["--model", model])

        # Add agent if configured
        if self.agent and self._supports_flag(help_text, "--agent"):
            args.extend(["--agent", self.agent])

        # Add extra args
        args.extend(self.extra_args)

        prompt_text = request.prompt_text or request.prompt_file.read_text()

        # Check for prompt file flag
        if self._supports_flag(help_text, "--file") or self._supports_flag(help_text, "-f"):
            if self._supports_flag(help_text, "--file"):
                args.extend(["--file", str(request.prompt_file)])
            else:
                args.extend(["-f", str(request.prompt_file)])
        elif prompt_text:
            # If no file flag, pass prompt as argument
            args.extend([prompt_text])

        return args

    def _supports_flag(self, help_text: str, flag: str) -> bool:
        return flag in help_text

    def _summarize_output(self, output: str, max_length: int = 240) -> str:
        cleaned = " ".join((output or "").split())
        if len(cleaned) <= max_length:
            return cleaned
        return cleaned[: max_length - 3] + "..."