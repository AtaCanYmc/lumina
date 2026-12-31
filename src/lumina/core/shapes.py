from abc import ABC, abstractmethod

import numpy as np


class ShapeStrategy(ABC):
    @abstractmethod
    def create_mask(self, height: int, width: int) -> np.ndarray:
        pass


class RectShape(ShapeStrategy):
    def create_mask(self, height: int, width: int) -> np.ndarray:
        return np.ones((height, width), dtype=bool)


class CircleShape(ShapeStrategy):
    def create_mask(self, height: int, width: int) -> np.ndarray:
        ny, nx = np.ogrid[-1 : 1 : height * 1j, -1 : 1 : width * 1j]
        return nx**2 + ny**2 <= 1


class HeartShape(ShapeStrategy):
    # Bounding box of the curve below, so the heart fills the requested size
    HALF_WIDTH = 1.1390
    BOTTOM, TOP = -1.0, 1.2361

    def create_mask(self, height: int, width: int) -> np.ndarray:
        ny, nx = np.ogrid[
            self.BOTTOM : self.TOP : height * 1j,
            -self.HALF_WIDTH : self.HALF_WIDTH : width * 1j,
        ]

        # Classic implicit heart equation
        heart = (nx**2 + ny**2 - 1) ** 3 - nx**2 * ny**3
        return heart <= 0


class ShapeFactory:
    @staticmethod
    def get_strategy(shape: str) -> ShapeStrategy:
        if shape == "circle":
            return CircleShape()
        elif shape == "heart":
            return HeartShape()
        elif shape == "rect":
            return RectShape()
        else:
            raise ValueError(f"Unsupported shape: {shape}")
