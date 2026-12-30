from sqlalchemy import text

from app.database import transaction

RARELY_DELETED = ("organizations", "users")

FOREIGN_KEYS_WITHOUT_INDEX = text("""
SELECT c.conrelid::regclass || '.' || a.attname
FROM pg_constraint c
JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
WHERE c.contype = 'f'
  AND c.confrelid::regclass::text != ALL(:rare)
  AND NOT EXISTS (
      SELECT 1
      FROM pg_index i
      WHERE i.indrelid = c.conrelid
        AND (i.indkey::int2[])[0:cardinality(c.conkey) - 1] @> c.conkey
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


async def test_the_database_makes_every_id() -> None:
    async with transaction() as session:
        assert (await session.scalars(IDS_WITHOUT_TIME)).all() == []
