from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class AdapterStatus:
    adapter_name: str
    supported_data_layers: list[str]
    requires_api_key: bool
    is_free: bool
    is_manual: bool
    is_optional: bool
    limitations: str
    coverage_status: str = "unverified"
    warning: str = "Adapter declaration only; no data fetched."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SafeSourceAdapter:
    adapter_name = "base"
    supported_data_layers: list[str] = []
    requires_api_key = False
    is_free = True
    is_manual = False
    is_optional = True
    limitations = "No source-specific implementation."

    def status(self) -> AdapterStatus:
        return AdapterStatus(
            adapter_name=self.adapter_name,
            supported_data_layers=list(self.supported_data_layers),
            requires_api_key=self.requires_api_key,
            is_free=self.is_free,
            is_manual=self.is_manual,
            is_optional=self.is_optional,
            limitations=self.limitations,
        )

    def coverage_status(self) -> dict[str, Any]:
        return self.status().to_dict()


def make_adapter_class(adapter_name: str, layers: list[str], limitations: str,
                       *, requires_api_key: bool = False, is_manual: bool = False):
    class DeclaredAdapter(SafeSourceAdapter):
        pass

    DeclaredAdapter.adapter_name = adapter_name
    DeclaredAdapter.supported_data_layers = layers
    DeclaredAdapter.limitations = limitations
    DeclaredAdapter.requires_api_key = requires_api_key
    DeclaredAdapter.is_manual = is_manual
    return DeclaredAdapter

