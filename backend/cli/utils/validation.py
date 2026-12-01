from pathlib import Path


class CLIError(Exception):
    def __init__(self, message: str, exit_code: int = 2):
        super().__init__(message)
        self.exit_code = exit_code


def validate_input_path(value: str) -> Path:
    path = Path(value).expanduser()
    try:
        resolved = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise CLIError(f"Input path is not accessible: {path}") from exc

    if not resolved.is_file():
        raise CLIError(f"Input path is not a file: {resolved}")
    return resolved


def validate_output_path(value: str, *, force: bool = False) -> Path:
    path = Path(value).expanduser()
    try:
        resolved = path.resolve(strict=False)
    except (OSError, RuntimeError) as exc:
        raise CLIError(f"Output path is not valid: {path}") from exc

    if not resolved.parent.is_dir():
        raise CLIError(f"Output directory does not exist: {resolved.parent}")
    if resolved.is_symlink():
        raise CLIError(f"Output path must not be a symbolic link: {resolved}")
    if resolved.exists() and resolved.is_dir():
        raise CLIError(f"Output path is a directory: {resolved}")
    if resolved.exists() and not force:
        raise CLIError(f"Output file already exists (use --force to overwrite): {resolved}")
    return resolved


def write_output_file(path: Path, content: bytes, *, force: bool = False) -> None:
    mode = "wb" if force else "xb"
    try:
        with path.open(mode) as output_file:
            output_file.write(content)
    except FileExistsError as exc:
        raise CLIError(f"Output file already exists (use --force to overwrite): {path}") from exc
