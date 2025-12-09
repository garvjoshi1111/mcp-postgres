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


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
