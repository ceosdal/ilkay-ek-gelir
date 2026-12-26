from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE_INIT = ROOT / 'core' / '__init__.py'

_SPEC = importlib.util.spec_from_file_location(
    '_ilkay_core_impl',
    CORE_INIT,
    submodule_search_locations=[str(ROOT / 'core')],
)
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f'Cannot load core package from {CORE_INIT}')

_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault('_ilkay_core_impl', _MODULE)
_SPEC.loader.exec_module(_MODULE)

LLMRouter = _MODULE.LLMRouter
LLMCallRecord = _MODULE.LLMCallRecord
RouterResponse = _MODULE.RouterResponse

__all__ = ['LLMRouter', 'LLMCallRecord', 'RouterResponse']
