"""Phenotype observation module (功能二) - contract skeleton.

The traditional-CV implementation will be added in a later commit. The
module boundary is kept independent from the decision and scheduling modules.
"""


class PhenotypeService:
    def analyze(self, image_path: str) -> dict:
        raise NotImplementedError("Phenotype CV pipeline is not implemented yet")
