from neo4j import GraphDatabase
import os

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "your_password")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

def create_production_indexes():
    # Câu lệnh Cypher thiết lập chỉ mục hiệu năng cao
    queries = [
        "CREATE CONSTRAINT unique_user_id IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE;",
        "CREATE INDEX device_id_index IF NOT EXISTS FOR (d:Device) ON (d.id);",
        "CREATE INDEX token_id_index IF NOT EXISTS FOR (t:SecureToken) ON (t.token_id);"
    ]
    
    with driver.session() as session:
        for q in queries:
            session.run(q)
            print(f"[SUCCESS] Đã thực thi tối ưu: {q}")

if __name__ == "__main__":
    create_production_indexes()