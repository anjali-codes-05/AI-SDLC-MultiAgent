from __future__ import annotations

from pathlib import Path


class ArtifactManager:
    """Manages reading and writing of artifacts to a structured directory tree.

    The ArtifactManager is the single point of contact for all filesystem
    operations related to artifact persistence. It enforces a consistent
    directory layout, automatically creates missing directories on write,
    and provides a clean ``pathlib.Path``-based API that isolates callers
    from raw filesystem calls.

    Directory structure under the root is caller-defined via ``relative_path``
    arguments, enabling the convention ``artifacts/<category>/<filename>``
    without the manager itself encoding any business rules.

    Args:
        root_dir: Absolute or relative path to the root artifacts directory.
    """

    def __init__(self, root_dir: str | Path) -> None:
        self._root = Path(root_dir).resolve()

    @property
    def root(self) -> Path:
        """The resolved absolute path to the artifacts root directory."""
        return self._root

    def save(self, relative_path: str, content: str) -> Path:
        """Write content to an artifact file, creating directories as needed.

        Any missing parent directories along ``relative_path`` are created
        automatically. If the file already exists it will be overwritten.

        Args:
            relative_path: Path relative to the artifacts root
                (e.g. ``"02_requirements/prd.md"``).
            content: UTF-8 text content to write.

        Returns:
            The absolute ``Path`` of the written file.

        Raises:
            OSError: If the file cannot be written (permissions, disk full,
                etc.).
            ValueError: If ``relative_path`` is empty or resolves outside the
                root directory.
        """
        target = self._resolve(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def load(self, relative_path: str) -> str:
        """Read and return the contents of an artifact file.

        Args:
            relative_path: Path relative to the artifacts root.

        Returns:
            The file contents as a UTF-8 decoded string.

        Raises:
            FileNotFoundError: If the file does not exist.
            OSError: If the file cannot be read.
            ValueError: If ``relative_path`` is empty or resolves outside the
                root directory.
        """
        target = self._resolve(relative_path)
        return target.read_text(encoding="utf-8")

    def exists(self, relative_path: str) -> bool:
        """Check whether an artifact file exists on disk.

        Args:
            relative_path: Path relative to the artifacts root.

        Returns:
            ``True`` if the file exists and is a regular file, ``False``
            otherwise.
        """
        try:
            target = self._resolve(relative_path)
        except ValueError:
            return False
        return target.is_file()

    def list_files(self) -> list[Path]:
        """Recursively list all artifact files under the root directory.

        Only regular files are returned; directories are excluded.

        Returns:
            A list of absolute ``Path`` objects for every file found under
            the root.
        """
        if not self._root.is_dir():
            return []
        return [p for p in self._root.rglob("*") if p.is_file()]

    def _resolve(self, relative_path: str) -> Path:
        """Resolve a relative path and guard against directory traversal.

        Args:
            relative_path: A path relative to the root directory.

        Returns:
            The resolved absolute ``Path``.

        Raises:
            ValueError: If ``relative_path`` is empty or the resolved path
                falls outside the root directory (path traversal attempt).
        """
        if not relative_path or not relative_path.strip():
            raise ValueError("relative_path must not be empty.")

        target = (self._root / relative_path).resolve()

        if not str(target).startswith(str(self._root)):
            raise ValueError(
                f"Resolved path '{target}' is outside the root directory "
                f"'{self._root}'."
            )

        return target
