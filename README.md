# piece-table-editor

A piece table - built entirely from scratch - the text-editing
data structure behind VS Code's and many other modern editors'
buffers: editing never copies or rewrites the document's text,
only a short list of small `(buffer, start, length)` references
into two append-only sources.

## Decisions worth knowing

- **Two buffers, a list of references**: the "original" buffer
  holds the document exactly as loaded, never modified; the "add"
  buffer starts empty and only ever grows, by appending whatever
  text an insertion contributes. The document is an ordered list
  of pieces, each pointing into one of the two buffers.
- **Insert and delete only touch the piece list**: inserting
  splits whichever piece contains the insertion point into up to
  two pieces plus a new one for the inserted text - O(number of
  existing pieces), never O(document length). Deleting a range
  similarly only trims or drops the pieces it overlaps.
- **Snapshot-based undo/redo (an honest simplification)**: a real
  piece-table editor typically records just the inverse edit for
  undo. This implementation instead snapshots the whole piece list
  (not the document text) before every edit - simple and correct,
  still far cheaper than copying the document, but O(edits *
  pieces per edit) memory for the undo history rather than the
  minimal O(1) per edit a true inverse-operation log would use.

## Usage

```python
from piece_table_editor import PieceTableEditor

editor = PieceTableEditor("hello world")
editor.insert(5, ",")      # "hello, world"
editor.delete(0, 6)         # "world"
editor.undo()                # back to "hello, world"
editor.redo()                # forward to "world" again
```

## Tests

`pytest` (14 tests) plus an end-to-end demo: a word-processor-
style editing scenario (insert, delete, undo, redo on a sentence),
and 150 random edit/undo/redo sequences checked against a plain
Python string.

- `test_many_random_edit_sequences_match_plain_string_operations`
  is the strongest available correctness check - matching the
  editor's text against a plain string reference across many
  overlapping inserts, deletes, undos and redos, which is exactly
  what the piece-splitting logic must preserve.

## Known limitations

- Undo/redo snapshots the whole piece list per edit rather than
  logging a minimal inverse operation, as noted above.
- No piece-list compaction: a long editing session can accumulate
  many small pieces, which this implementation never merges back
  together even when they become adjacent and contiguous.
