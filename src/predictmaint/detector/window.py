"""Bounded rolling windows for independent sensor measurement points."""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from math import isfinite


@dataclass(slots=True)
class RollingWindow:
    """Maintain the latest finite numeric values up to a fixed capacity."""

    capacity: int = 100
    _values: deque[float] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if (
            isinstance(self.capacity, bool)
            or not isinstance(self.capacity, int)
            or self.capacity <= 0
        ):
            raise ValueError("capacity must be a positive integer")

        self._values = deque(maxlen=self.capacity)

    def add(self, value: float) -> None:
        """Append one finite numeric observation."""
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
        ):
            raise ValueError("value must be a finite number")

        self._values.append(float(value))

    def extend(self, values: Iterable[float]) -> None:
        """Append multiple observations."""
        for value in values:
            self.add(value)

    @property
    def count(self) -> int:
        """Return the number of observations currently stored."""
        return len(self._values)

    @property
    def is_full(self) -> bool:
        """Return whether the window reached its configured capacity."""
        return self.count == self.capacity

    @property
    def values(self) -> tuple[float, ...]:
        """Return an immutable snapshot in chronological order."""
        return tuple(self._values)

    def clear(self) -> None:
        """Remove all observations."""
        self._values.clear()
