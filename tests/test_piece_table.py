import random
import string

import pytest

from piece_table_editor import PieceTableEditor


class TestPieceTableEditor:
    def test_starts_with_the_initial_text(self):
        editor = PieceTableEditor("hello")
        assert editor.text() == "hello"
        assert len(editor) == 5

    def test_an_empty_initial_document(self):
        editor = PieceTableEditor()
        assert editor.text() == ""
        assert len(editor) == 0

    def test_insert_in_the_middle(self):
        editor = PieceTableEditor("hello world")
        editor.insert(5, ",")
        assert editor.text() == "hello, world"

    def test_insert_at_the_start_and_end(self):
        editor = PieceTableEditor("bc")
        editor.insert(0, "a")
        editor.insert(len(editor), "d")
        assert editor.text() == "abcd"

    def test_insert_rejects_an_out_of_range_position(self):
        editor = PieceTableEditor("abc")
        with pytest.raises(IndexError):
            editor.insert(10, "x")
        with pytest.raises(IndexError):
            editor.insert(-1, "x")

    def test_delete_a_middle_range(self):
        editor = PieceTableEditor("hello world")
        editor.delete(5, 6)
        assert editor.text() == "hello"

    def test_delete_spanning_multiple_pieces(self):
        editor = PieceTableEditor("hello world")
        editor.insert(5, ",")
        assert editor.text() == "hello, world"
        editor.delete(4, 3)
        assert editor.text() == "hellworld"

    def test_delete_rejects_an_out_of_range_range(self):
        editor = PieceTableEditor("abc")
        with pytest.raises(IndexError):
            editor.delete(2, 5)
        with pytest.raises(ValueError):
            editor.delete(0, -1)

    def test_undo_reverts_the_last_edit(self):
        editor = PieceTableEditor("abc")
        editor.insert(1, "X")
        assert editor.text() == "aXbc"
        assert editor.undo() is True
        assert editor.text() == "abc"

    def test_undo_on_an_empty_history_returns_false(self):
        editor = PieceTableEditor("abc")
        assert editor.undo() is False

    def test_redo_reapplies_an_undone_edit(self):
        editor = PieceTableEditor("abc")
        editor.insert(1, "X")
        editor.undo()
        assert editor.redo() is True
        assert editor.text() == "aXbc"

    def test_a_new_edit_clears_the_redo_history(self):
        editor = PieceTableEditor("abc")
        editor.insert(1, "X")
        editor.undo()
        editor.insert(2, "Y")
        assert editor.redo() is False
        assert editor.text() == "abYc"

    def test_a_no_op_edit_does_not_push_undo_history(self):
        editor = PieceTableEditor("abc")
        editor.insert(1, "")
        assert editor.undo() is False


class TestRandomStressAgainstPlainStrings:
    def test_many_random_edit_sequences_match_plain_string_operations(self):
        """The core correctness property: the editor's text must
        always match a plain Python string reference undergoing
        the same inserts, deletes, undos and redos - exactly what
        the piece-splitting logic in insert/delete must preserve
        across many overlapping edits."""
        rng = random.Random(0)
        for _ in range(200):
            initial = "".join(rng.choices(string.ascii_lowercase, k=rng.randint(0, 20)))
            editor = PieceTableEditor(initial)
            reference = initial
            undo_history: list[str] = []
            redo_history: list[str] = []

            for _ in range(50):
                op = rng.choice(["insert", "delete", "undo", "redo"])
                if op == "insert":
                    pos = rng.randint(0, len(reference))
                    text = "".join(rng.choices(string.ascii_uppercase, k=rng.randint(0, 5)))
                    if text:
                        undo_history.append(reference)
                        redo_history.clear()
                    editor.insert(pos, text)
                    reference = reference[:pos] + text + reference[pos:]
                elif op == "delete":
                    if len(reference) == 0:
                        continue
                    pos = rng.randint(0, len(reference) - 1)
                    length = rng.randint(0, len(reference) - pos)
                    if length:
                        undo_history.append(reference)
                        redo_history.clear()
                    editor.delete(pos, length)
                    reference = reference[:pos] + reference[pos + length :]
                elif op == "undo":
                    if undo_history:
                        redo_history.append(reference)
                        reference = undo_history.pop()
                        assert editor.undo() is True
                    else:
                        assert editor.undo() is False
                else:
                    if redo_history:
                        undo_history.append(reference)
                        reference = redo_history.pop()
                        assert editor.redo() is True
                    else:
                        assert editor.redo() is False

                assert editor.text() == reference
