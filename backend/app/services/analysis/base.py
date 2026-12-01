import shutil
import subprocess
from typing import List, Optional, Tuple
from app.core.config import settings


class BaseAnalyzer:
    """Base class for all external forensic analysis tools.

    Subclasses may define a class attribute ``SAFE_FLAGS`` – a set of command‑line flags
    that are explicitly allowed for that tool. ``run_safe_command`` will reject any
    argument that looks like a flag (starts with ``-``) and is not present in the
    whitelist. This prevents accidental command injection while still permitting
    legitimate tool flags.
    """

    tool_name: str = "base"
    supported_extensions: set[str] = set()
    # Subclasses can override this with a set of safe flags, e.g. {"-j", "-G"}
    SAFE_FLAGS: set[str] = set()

    def __init__(self, executable_override: Optional[str] = None):
        self.executable_override = executable_override

    def find_executable(self) -> Optional[str]:
        """Check if the external tool binary exists and is executable."""
        if self.executable_override:
            path = shutil.which(self.executable_override)
            if path:
                return path
        return shutil.which(self.tool_name)

    def is_available(self) -> bool:
        """Return True if tool binary is found on system."""
        return self.find_executable() is not None

    def is_format_supported(self, file_extension: str) -> bool:
        """Check if analyzer supports the given file extension (e.g. '.png')."""
        if not self.supported_extensions:
            return True
        return file_extension.lower() in self.supported_extensions

    def _validate_args(self, args: List[str]):
        """Validate that any flag‑style arguments are whitelisted.

        Flags are arguments that start with ``-``. If a flag is not present in the
        ``SAFE_FLAGS`` set of the concrete analyzer, a ``ValueError`` is raised.
        Non‑flag arguments (e.g. file paths or sub‑commands) are left untouched.
        """
        for a in args:
            if isinstance(a, str) and a.startswith("-") and a not in self.SAFE_FLAGS:
                raise ValueError(f"Argument '{a}' is not an allowed flag for tool '{self.tool_name}'.")

    def run_safe_command(
        self,
        args: List[str],
        cwd: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> Tuple[int, str, str]:
        """Safely execute an external tool using ``subprocess.run``.

        * ``shell=False`` is always enforced.
        * A timeout is applied (default from settings).
        * Output is truncated to ``settings.MAX_ANALYSIS_OUTPUT_BYTES``.
        * Flags are validated against ``SAFE_FLAGS``.
        """
        # Validate flag arguments before building the command line.
        self._validate_args(args)

        executable = self.find_executable() or self.tool_name

        cmd = [executable] + args
        effective_timeout = timeout or settings.ANALYSIS_TIMEOUT_SECONDS
        max_bytes = settings.MAX_ANALYSIS_OUTPUT_BYTES

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                shell=False,  # Strict security rule: never shell=True
                cwd=cwd,
                timeout=effective_timeout,
            )

            stdout = (result.stdout or "")[:max_bytes]
            stderr = (result.stderr or "")[:max_bytes]
            return result.returncode, stdout, stderr

        except subprocess.TimeoutExpired:
            return -1, "", f"Analysis command timed out after {effective_timeout} seconds."
        except Exception as e:
            return -1, "", f"Execution error running {self.tool_name}: {str(e)}"


