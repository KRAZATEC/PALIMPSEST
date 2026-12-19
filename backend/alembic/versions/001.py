from alembic import op

revision = "001"
down_revision = None


def upgrade():
    for ddl in [
        "\n    CREATE TABLE principals(id TEXT PRIMARY KEY,role TEXT,token TEXT UNIQUE,expiry INTEGER,enabled INTEGER)",
        "\n    CREATE TABLE sources(id TEXT PRIMARY KEY,body TEXT)",
        "\n    CREATE TABLE versions(id TEXT PRIMARY KEY,memory TEXT,number INTEGER,source TEXT REFERENCES sources(id),writer TEXT REFERENCES principals(id),body TEXT,signature TEXT,state TEXT,UNIQUE(memory,number))",
        "\n    CREATE TABLE edges(parent TEXT REFERENCES versions(id),child TEXT REFERENCES versions(id),kind TEXT,PRIMARY KEY(parent,child))",
        "\n    CREATE INDEX inbound ON edges(child)",
        "\n    CREATE TABLE objects(kind TEXT,id TEXT,body TEXT,PRIMARY KEY(kind,id))",
        "\n    CREATE TABLE audit(seq INTEGER PRIMARY KEY,body TEXT,hash TEXT)",
        "\n    CREATE VIRTUAL TABLE search USING fts5(id UNINDEXED,content)\n    ",
    ]:
        op.execute(ddl.strip())
    for table in ("versions", "audit", "edges", "sources"):
        for verb in ("UPDATE", "DELETE"):
            clause = (
                " OF id,memory,number,source,writer,body,signature"
                if table == "versions" and verb == "UPDATE"
                else ""
            )
            op.execute(
                f"CREATE TRIGGER lock_{table}_{verb} BEFORE {verb}{clause} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END"
            )
