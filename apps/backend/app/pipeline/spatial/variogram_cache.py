"""Per-neighbourhood variogram cache manager."""
class VariogramCache:
    def __init__(self):
        self._cache = {}

    def get(self, neighborhood_id: str):
        return self._cache.get(neighborhood_id)

    def set(self, neighborhood_id: str, params: dict):
        self._cache[neighborhood_id] = params
