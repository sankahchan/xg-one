from abc import ABC, abstractmethod


class AdapterBase(ABC):
    name: str

    @abstractmethod
    def render_config(self, profile: dict, inbound: dict, users: list[dict]) -> dict:
        raise NotImplementedError

    @abstractmethod
    def validate_config(self, bundle: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def apply(self, bundle: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def collect_metrics(self) -> dict:
        raise NotImplementedError
