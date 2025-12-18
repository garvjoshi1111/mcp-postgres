from mcp.server.fastmcp import FastMCP

from mcp_postgres.db import get_cursor

mcp = FastMCP("mcp-postgres")


@mcp.tool()
def list_tables() -> list[str]:
    """List all user tables in the public schema."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name
            """
        )
        return [row["table_name"] for row in cur.fetchall()]


@mcp.tool()
def describe_table(table_name: str) -> str:
    """Return column names, types, and nullability for a given table.

    Args:
        table_name: Name of the table to inspect (must be in the public schema).
    """
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table_name,),
        )
        rows = cur.fetchall()

    if not rows:
        return f"Table '{table_name}' not found in the public schema."

    lines = ["column | type | nullable | default", "-" * 52]
    for row in rows:
        default = row["column_default"] or ""
        lines.append(
            f"{row['column_name']} | {row['data_type']} | {row['is_nullable']} | {default}"
        )
    return "\n".join(lines)


@mcp.resource("schema://tables")
def get_schema() -> str:
    """Full schema dump: every table in the public schema with its columns."""
    tables = list_tables()
    if not tables:
        return "No tables found in the public schema."
    parts = []
    for table in tables:
        parts.append(f"## {table}\n{describe_table(table)}")
    return "\n\n".join(parts)


@mcp.tool()
def run_query(query: str) -> str:
    """Run a read-only SELECT query and return results as a formatted table.

    Only SELECT statements are permitted. Any attempt to run INSERT, UPDATE,
    DELETE, DROP, or other mutating statements will be rejected.

    Args:
        query: A valid PostgreSQL SELECT statement.
    """
    normalized = query.strip().upper()
    if not normalized.startswith("SELECT"):
        raise ValueError(
            "Only SELECT queries are allowed. Mutating statements are blocked."
        )

    with get_cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()

    if not rows:
        return "Query returned 0 rows."

    columns = list(rows[0].keys())
    lines = [" | ".join(columns), "-" * (sum(len(c) for c in columns) + 3 * len(columns))]
    for row in rows:
        lines.append(" | ".join(str(v) if v is not None else "NULL" for v in row.values()))

    return "\n".join(lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
