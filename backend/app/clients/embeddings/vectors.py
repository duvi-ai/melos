import math

type Vector = list[float]


def to_unit(vector: Vector) -> Vector:
    length = math.hypot(*vector)
    return [value / length for value in vector] if length else vector


def move_average(
    average: Vector | None, count: int, vector: Vector, step: int
) -> tuple[Vector | None, int]:
    moved = count + step
    if moved <= 0:
        return None, 0
    if average is None:
        return vector, moved
    return [
        old + step * (new - old) / moved for old, new in zip(average, vector, strict=True)
    ], moved
