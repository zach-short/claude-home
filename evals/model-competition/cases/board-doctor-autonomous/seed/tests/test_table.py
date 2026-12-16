import unittest

from board.table import column_name, find_table

BOARD = """# Board

| id | lane | title | status |
|----|------|-------|--------|
| A-1 | web | First | OPEN |
| A-2 | web | Second | COMMITTED |

Trailing notes.
"""


class TableTests(unittest.TestCase):
    def test_reads_rows_and_lines(self):
        table = find_table(BOARD)
        self.assertEqual(table.columns, ["id", "lane", "title", "status"])
        self.assertEqual([r.cells["id"] for r in table.rows], ["A-1", "A-2"])
        self.assertEqual([r.line for r in table.rows], [5, 6])
        self.assertEqual(table.rows[1].cells["status"], "COMMITTED")

    def test_column_names(self):
        self.assertEqual(column_name(" Depends on "), "depends")
        self.assertEqual(column_name("Owner"), "owner")

    def test_no_table(self):
        self.assertIsNone(find_table("# Board\n\nNothing yet.\n"))


if __name__ == "__main__":
    unittest.main()
