import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE VIRTUAL TABLE docs USING fts5(title, body)")
con.executemany(
    "INSERT INTO docs(rowid, title, body) VALUES (?, ?, ?)",
    [
        (1, "notes", "apple apple apple banana"),
        (2, "apple", "cherry"),
        (3, "fruit", "apple"),
    ],
)

# bm25() returns lower values for better matches, so ascending order is best first.
# snippet() column 0 is title.
rowid, snip = con.execute(
    "SELECT rowid, snippet(docs, 0, '[', ']', '...', 10) FROM docs "
    "WHERE docs MATCH ? ORDER BY bm25(docs, 10.0, 1.0) LIMIT 1",
    ("apple",),
).fetchone()

print(rowid)
print(snip)
con.close()
