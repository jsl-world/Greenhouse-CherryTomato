"""Seed the minimal demo graph (single greenhouse, four zones, stages, operations)."""

from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.repositories.neo4j import Neo4jRepository


def main() -> None:
    repository = Neo4jRepository(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
    )
    try:
        zones = repository.seed_demo()
        print(f"Seeded {len(zones)} zones")
        for zone in zones:
            print(zone)
    finally:
        repository.close()


if __name__ == "__main__":
    main()
