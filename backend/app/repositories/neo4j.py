"""Neo4j adapter and minimal demo graph for the single-greenhouse scenario."""

from neo4j import GraphDatabase

ZONES = [
    {"id": "zone-a", "name": "A区", "area_m2": 32.0, "crop": "cherry_tomato", "stage": "fruiting"},
    {"id": "zone-b", "name": "B区", "area_m2": 32.0, "crop": "cherry_tomato", "stage": "fruiting"},
    {"id": "zone-c", "name": "C区", "area_m2": 32.0, "crop": "cherry_tomato", "stage": "flowering"},
    {"id": "zone-d", "name": "D区", "area_m2": 32.0, "crop": "cherry_tomato", "stage": "flowering"},
]

MATURITY_STAGES = [
    {"id": "green", "name": "绿熟", "order": 1},
    {"id": "breaker", "name": "转色", "order": 2},
    {"id": "turning", "name": "粉红", "order": 3},
    {"id": "pink", "name": "浅红", "order": 4},
    {"id": "light_red", "name": "红熟", "order": 5},
    {"id": "red", "name": "完熟", "order": 6},
]

OPERATIONS = [
    {"id": "irrigation", "name": "灌溉"},
    {"id": "fertilization", "name": "施肥"},
    {"id": "harvest", "name": "采摘"},
]

RESOURCES = [
    {"id": "water", "name": "水"},
    {"id": "fertilizer", "name": "肥料"},
    {"id": "worker", "name": "工人"},
    {"id": "cold_chain", "name": "冷链"},
]

OPERATION_RESOURCES = {
    "irrigation": ["water"],
    "fertilization": ["fertilizer"],
    "harvest": ["worker", "cold_chain"],
}


class Neo4jRepository:
    def __init__(self, uri: str, user: str, password: str) -> None:
        self._driver = GraphDatabase.driver(uri, auth=(user, password))

    def verify_connectivity(self) -> bool:
        try:
            self._driver.verify_connectivity()
            with self._driver.session() as session:
                session.run("RETURN 1").consume()
            return True
        except Exception:
            return False

    def close(self) -> None:
        self._driver.close()

    def list_zones(self) -> list[dict]:
        with self._driver.session() as session:
            result = session.run(
                "MATCH (z:Zone) "
                "RETURN z.id AS id, z.name AS name, z.area_m2 AS area_m2, "
                "z.crop AS crop, z.stage AS stage ORDER BY z.id"
            )
            return [record.data() for record in result]

    def seed_demo(self) -> list[dict]:
        with self._driver.session() as session:
            session.run(
                "MERGE (g:Greenhouse {id: 'gh-1'}) "
                "SET g.name = $name",
                name="单棚多分区",
            )
            for zone in ZONES:
                session.run(
                    "MERGE (z:Zone {id: $id}) "
                    "SET z.name = $name, z.area_m2 = $area_m2, "
                    "z.crop = $crop, z.stage = $stage "
                    "WITH z MATCH (g:Greenhouse {id: 'gh-1'}) "
                    "MERGE (g)-[:HAS_ZONE]->(z)",
                    **zone,
                )
            for stage in MATURITY_STAGES:
                session.run(
                    "MERGE (m:MaturityStage {id: $id}) "
                    "SET m.name = $name, m.order = $order",
                    **stage,
                )
            for operation in OPERATIONS:
                session.run(
                    "MERGE (o:Operation {id: $id}) SET o.name = $name",
                    **operation,
                )
            for resource in RESOURCES:
                session.run(
                    "MERGE (r:Resource {id: $id}) SET r.name = $name",
                    **resource,
                )
            for operation_id, resource_ids in OPERATION_RESOURCES.items():
                session.run(
                    "MATCH (o:Operation {id: $operation_id}) "
                    "UNWIND $resource_ids AS resource_id "
                    "MATCH (r:Resource {id: resource_id}) "
                    "MERGE (o)-[:REQUIRES]->(r)",
                    operation_id=operation_id,
                    resource_ids=resource_ids,
                )
        return self.list_zones()
