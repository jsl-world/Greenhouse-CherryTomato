param([string]$Neo4jHome = $env:NEO4J_HOME)

if (-not $Neo4jHome) {
    $Neo4jHome = 'D:\Neo4j\neo4j-community-5.25.1'
}

& "$Neo4jHome\bin\neo4j.bat" console
