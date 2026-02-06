from abc import ABC, abstractmethod


class NodeAdapterBase(ABC):
    name: str

    @abstractmethod
    def validate(self, bundle: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def apply(self, bundle: dict) -> dict:
        raise NotImplementedError
