"""
Compatibility patches for ChromaDB (old SQLite, Python 3.14).

ChromaDB's Settings class uses pydantic.v1.BaseSettings which fails to
infer types for fields without annotations on Python 3.14+. This patch
monkey-patches the pydantic.v1 ModelField._set_default_and_type to fall
back to `type(default)` when inference fails, rather than raising.

This module MUST be imported before `import chromadb`.
"""

from __future__ import annotations

import sys

# ChromaDB needs SQLite >= 3.35. Some hosts (Streamlit Community Cloud among
# them) ship an older one. If so, use the bundled pysqlite3-binary instead.
try:
    import sqlite3 as _sqlite3

    if _sqlite3.sqlite_version_info < (3, 35, 0):
        import pysqlite3  # type: ignore

        sys.modules["sqlite3"] = pysqlite3
except ImportError:
    pass

if sys.version_info >= (3, 14):
    try:
        from pydantic.v1 import fields as _pv1_fields

        _original_set_default_and_type = _pv1_fields.ModelField._set_default_and_type

        def _patched_set_default_and_type(self: _pv1_fields.ModelField) -> None:  # type: ignore
            try:
                _original_set_default_and_type(self)
            except Exception:
                # Fallback: infer type from default value
                if self.default is not None:
                    self.outer_type_ = type(self.default)
                    self.type_ = type(self.default)
                else:
                    self.outer_type_ = type(None)
                    self.type_ = type(None)

        _pv1_fields.ModelField._set_default_and_type = _patched_set_default_and_type  # type: ignore
    except ImportError:
        pass  # pydantic v1 not available, nothing to patch
