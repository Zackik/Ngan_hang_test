from neo4j import GraphDatabase

uri = "bolt://localhost:7687"
username = "neo4j"
password = "your_password"

driver = GraphDatabase.driver(uri, auth=(username, password))

def create_user(tx, name):
    tx.run(
        "CREATE (u:User {name: $name})",
        name=name
    )

with driver.session() as session:
    session.execute_write(create_user, "Thanh")

print("Data imported successfully!")

driver.close()