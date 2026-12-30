from sqlalchemy import text

from app.database import transaction

RARELY_DELETED = ("organizations", "users")

FOREIGN_KEYS_WITHOUT_INDEX = text("""
SELECT c.conrelid::regclass || '.' || c.conname
FROM pg_constraint c
WHERE c.contype = 'f'
  AND c.confrelid::regclass::text != ALL(:rare)
  AND NOT EXISTS (
      SELECT 1
      FROM pg_index i
      JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = i.indkey[0]
      WHERE i.indrelid = c.conrelid
        AND a.attnum = ANY(c.conkey)
        AND (
            a.attname != 'organization_id'
            OR (i.indkey::int2[])[0:cardinality(c.conkey) - 1] @> c.conkey
        )
  )
""")

LINKS_THAT_MIX_ORGANIZATIONS = text("""
SELECT c.conrelid::regclass || '.' || c.conname
FROM pg_constraint c
JOIN pg_attribute child ON child.attrelid = c.conrelid AND child.attname = 'organization_id'
JOIN pg_attribute parent ON parent.attrelid = c.confrelid AND parent.attname = 'organization_id'
WHERE c.contype = 'f'
  AND NOT EXISTS (
      SELECT 1
      FROM unnest(c.conkey, c.confkey) AS pair(child, parent)
      WHERE pair.child = child.attnum AND pair.parent = parent.attnum
  )
""")

IDS_WITHOUT_TIME = text("""
SELECT table_name
FROM information_schema.columns
WHERE table_schema = 'public'
  AND column_name = 'id'
  AND column_default IS DISTINCT FROM 'uuidv7()'
""")


async def test_deleting_a_row_never_reads_a_whole_table() -> None:
    async with transaction() as session:
        missing = await session.scalars(FOREIGN_KEYS_WITHOUT_INDEX, {"rare": list(RARELY_DELETED)})

        assert missing.all() == []


async def test_no_link_can_reach_another_organization() -> None:
    async with transaction() as session:
        assert (await session.scalars(LINKS_THAT_MIX_ORGANIZATIONS)).all() == []


async def test_the_database_makes_every_id() -> None:
    async with transaction() as session:
        assert (await session.scalars(IDS_WITHOUT_TIME)).all() == []
