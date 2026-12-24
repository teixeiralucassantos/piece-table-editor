"""Piece table - built from scratch - the text-editing data
structure behind VS Code's and many other modern editors' buffers:
editing never copies or rewrites the document's text itself, only
a short list of small (buffer, start, length) references into two
append-only sources.

## Two buffers, a list of references

The **original** buffer holds the document exactly as it was
loaded, never modified. The **add** buffer starts empty and only
ever grows, by appending whatever text any insertion contributes.
The document itself is represented as an ordered list of
**pieces**, each a `(buffer, start, length)` triple pointing into
one of the two buffers; concatenating every piece's slice, in
order, reconstructs the full text.

## Insert and delete only ever touch the piece list

Inserting text appends it to the add buffer (O(1) amortized) and
splits whichever piece contains the insertion point into up to two
pieces plus a new one for the inserted text in between - an O(k)
operation in the number of existing pieces, never in the
document's total length. Deleting a range similarly only trims or
drops the pieces it overlaps, splitting at most the two pieces at
the range's boundaries.

## Known simplification: snapshot-based undo/redo

A real piece-table editor typically records just the *inverse*
edit operation for undo, to stay cheap even for huge documents.
This implementation instead snapshots the whole piece list (not
the text itself, so still far cheaper than copying the document)
before every edit - simple and correct, at the cost of O(number of
edits * pieces per edit) memory for the undo history, rather than
the minimal O(1) per edit a true inverse-operation log would use.
"""

from __future__ import annotations

__all__ = ["PieceTableEditor"]


class PieceTableEditor:
    """A text buffer supporting O(pieces) insert/delete and
    snapshot-based undo/redo, without ever copying the document's
    text on an edit."""

    def __init__(self, initial_text: str = "") -> None:
        self._original = initial_text
        self._add = ""
        self._pieces: list[tuple[str, int, int]] = [("original", 0, len(initial_text))] if initial_text else []
        self._undo_stack: list[list[tuple[str, int, int]]] = []
        self._redo_stack: list[list[tuple[str, int, int]]] = []

    def _slice(self, buffer: str, start: int, length: int) -> str:
        source = self._original if buffer == "original" else self._add
        return source[start : start + length]

    def text(self) -> str:
        return "".join(self._slice(*piece) for piece in self._pieces)

    def __len__(self) -> int:
        return sum(length for _buffer, _start, length in self._pieces)

    def insert(self, position: int, text: str) -> None:
        if not text:
            return
        if position < 0 or position > len(self):
            raise IndexError(f"position {position} is out of range for a document of length {len(self)}")

        self._undo_stack.append(list(self._pieces))
        self._redo_stack.clear()

        add_start = len(self._add)
        self._add += text
        new_piece = ("add", add_start, len(text))

        new_pieces: list[tuple[str, int, int]] = []
        offset = 0
        inserted = False
        for buffer, start, length in self._pieces:
            if not inserted and offset <= position <= offset + length:
                local = position - offset
                if local > 0:
                    new_pieces.append((buffer, start, local))
                new_pieces.append(new_piece)
                if local < length:
                    new_pieces.append((buffer, start + local, length - local))
                inserted = True
            else:
                new_pieces.append((buffer, start, length))
            offset += length

        if not inserted:
            new_pieces.append(new_piece)

        self._pieces = new_pieces

    def delete(self, position: int, length: int) -> None:
        if length < 0:
            raise ValueError("length must not be negative")
        if position < 0 or position + length > len(self):
            raise IndexError(f"range [{position}, {position + length}) is out of range for a document of length {len(self)}")
        if length == 0:
            return

        self._undo_stack.append(list(self._pieces))
        self._redo_stack.clear()

        end = position + length
        new_pieces: list[tuple[str, int, int]] = []
        offset = 0
        for buffer, start, piece_length in self._pieces:
            piece_start = offset
            piece_end = offset + piece_length

            if piece_end <= position or piece_start >= end:
                new_pieces.append((buffer, start, piece_length))
            else:
                if piece_start < position:
                    new_pieces.append((buffer, start, position - piece_start))
                if piece_end > end:
                    right_start = start + (end - piece_start)
                    new_pieces.append((buffer, right_start, piece_end - end))

            offset += piece_length

        self._pieces = new_pieces

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append(self._pieces)
        self._pieces = self._undo_stack.pop()
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append(self._pieces)
        self._pieces = self._redo_stack.pop()
        return True
