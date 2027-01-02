# Memory of JARVIS, exported

A readable copy of what JARVIS remembers, as far as the exporting credential may see it. Private: keep it out of every repository.

## Where things live

| Folder | What it holds |
|---|---|
| `personal/` | what concerns the owner only |
| `shared/` | copies the owner released to named projects |
| `projects/<project>/project/` | facts and decisions of that project |
| `projects/<project>/operational/` | how work runs there, and improvements waiting |
| `projects/<project>/learning/` | what accepted work taught |

Each folder has a generated `_index.md`: one line per record. Read the index, then open only the records that bear on the question.

## The one rule

This is a copy. To correct, share or delete a record use `python -m jarvis.recall` in the JARVIS repository, then export again.
