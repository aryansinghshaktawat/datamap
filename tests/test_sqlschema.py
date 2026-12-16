from __future__ import annotations

from pathlib import Path

from datamap import sqlschema


def test_fixture_schema_parses_all_tables():
    result = sqlschema.parse_file(Path(__file__).resolve().parents[1] / "fixture" / "schema.sql")
    assert result.tables == [
        "users",
        "orders",
        "payments",
        "support_tickets",
        "event_attendees",
        "audit_log",
    ]
    assert result.ignored_statements == 1  # CREATE INDEX
    assert not result.warnings
    orders = {c.name: c for c in result.columns_for("orders")}
    assert orders["order_total"].sql_type == "numeric(10,2)"
    assert orders["created_at"].sql_type == "timestamp with time zone"
    assert orders["id"].is_pk is True
    assert orders["id"].nullable is False
    assert orders["user_id"].fk_target == "users.id"
    assert orders["updated_at"].nullable is True
    audit = {c.name: c for c in result.columns_for("audit_log")}
    assert "Action" in audit
    assert audit["ip_address"].sql_type == "inet"
    # public. prefix stripped
    assert "public.orders" not in result.tables


def test_parser_handles_quotes_constraints_comments_and_multiword_types():
    sql = '''
    -- line comment
    /* block
       comment */
    CREATE TABLE "Sales" (
        "Id" BIGSERIAL,
        "Amount" NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK ("Amount" >= 0),
        "Label" CHARACTER VARYING(20),
        "When" TIMESTAMP WITH TIME ZONE,
        "Tags" TEXT[],
        code CHAR(3) CHECK (code IN ('a', 'b')),
        PRIMARY KEY ("Id"),
        CONSTRAINT fk_other FOREIGN KEY (code) REFERENCES public.other (code)
    );
    CREATE TABLE foo (id INTEGER PRIMARY KEY);
    '''
    res = sqlschema.parse_schema(sql, filename="schema.sql")
    assert res.tables == ["Sales", "foo"]
    cols = {c.name: c for c in res.columns}
    assert cols["Amount"].sql_type == "numeric(10,2)"
    assert cols["Label"].sql_type == "character varying(20)"
    assert cols["When"].sql_type == "timestamp with time zone"
    assert cols["Tags"].sql_type == "text[]"
    assert cols["Id"].is_pk and not cols["Id"].nullable
    assert cols["code"].fk_target == "other.code"


def test_unparseable_table_warns_and_continues():
    sql = """
    CREATE TABLE broken (
        id BIGSERIAL;
    CREATE TABLE good (id BIGSERIAL PRIMARY KEY, name TEXT);
    """
    res = sqlschema.parse_schema(sql, filename="schema.sql")
    assert res.tables == ["good"]
    assert any("could not parse CREATE TABLE" in w for w in res.warnings)
    assert any("line" in w for w in res.warnings)


def test_zero_tables_cli_exits_2(tmp_path, run):
    schema = tmp_path / "empty.sql"
    schema.write_text("CREATE INDEX idx ON t (id);\nSELECT 1;\n", encoding="utf-8")
    result = run(schema=schema)
    assert result.code == 2
    assert "no CREATE TABLE" in result.stderr or "no CREATE TABLE" in result.stdout
