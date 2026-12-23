"""Unit tests for the Contact Book application."""

from __future__ import annotations

import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from models import Contact, validate_contact_fields
from storage import ContactBook
from ui import ContactBookApp


class TestContactModel(unittest.TestCase):
    def test_validation_rules(self) -> None:
        self.assertEqual(validate_contact_fields("", "12345")[0], False)
        self.assertEqual(validate_contact_fields("Alice", "")[0], False)
        self.assertEqual(validate_contact_fields("Alice", "12")[0], False)
        self.assertEqual(validate_contact_fields("Alice", "1234567890", "bad-email")[0], False)
        self.assertEqual(validate_contact_fields("Alice", "+1 (555) 123-4567", "alice@example.com"), (True, ""))

    def test_initials(self) -> None:
        self.assertEqual(Contact(name="Alice", phone="12345").initials, "AL")
        self.assertEqual(Contact(name="Alice Bob Carol", phone="12345").initials, "AC")


class TestContactBookStorage(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.tmp_dir.name) / "contacts.json"
        self.book = ContactBook(data_file=self.data_file)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_add_persist_and_update(self) -> None:
        created = self.book.add_contact(
            name="John Doe",
            phone="+1 555-0100",
            email="john@example.com",
            address="123 Main St",
            category="Work",
            favorite=True,
            notes="Team lead",
        )
        reloaded = ContactBook(data_file=self.data_file)
        self.assertEqual(len(reloaded.contacts), 1)
        self.assertEqual(reloaded.contacts[0].name, "John Doe")
        self.assertTrue(reloaded.contacts[0].favorite)

        updated = reloaded.update_contact(
            created.id,
            name="Johnathan Doe",
            phone="+1 555-0101",
            email="john.doe@example.com",
            address="456 Elm St",
            category="Friends",
            favorite=False,
            notes="Updated note",
        )
        self.assertEqual(updated.name, "Johnathan Doe")
        self.assertEqual(updated.category, "Friends")
        self.assertFalse(updated.favorite)

    def test_search_filter_and_sort(self) -> None:
        self.book.add_contact("Zara", "999-111-2222", category="Friends", favorite=False)
        self.book.add_contact("Amy", "555-000-1234", category="Work", favorite=True)

        by_name = self.book.search_contacts("amy")
        self.assertEqual([c.name for c in by_name], ["Amy"])

        by_digits = self.book.search_contacts("999111")
        self.assertEqual([c.name for c in by_digits], ["Zara"])

        fav_only = self.book.search_contacts("", favorites_only=True)
        self.assertEqual([c.name for c in fav_only], ["Amy"])

        sorted_za = self.book.search_contacts("", sort_by="Name (Z-A)")
        self.assertEqual([c.name for c in sorted_za], ["Zara", "Amy"])

    def test_delete_and_undo(self) -> None:
        c = self.book.add_contact("Temp User", "123-456-7890")
        self.book.delete_contact(c.id)
        self.assertEqual(len(self.book.contacts), 0)
        self.assertTrue(self.book.can_undo_delete)

        restored = self.book.undo_delete()
        self.assertIsNotNone(restored)
        self.assertEqual(len(self.book.contacts), 1)
        self.assertFalse(self.book.can_undo_delete)

    def test_csv_export_and_import(self) -> None:
        self.book.add_contact("Alice", "111-222-3333", "alice@example.com", "1 Road", "Family", True, "Note")
        csv_path = Path(self.tmp_dir.name) / "export.csv"
        exported = self.book.export_csv(csv_path)
        self.assertEqual(exported, 1)

        other_book = ContactBook(data_file=Path(self.tmp_dir.name) / "other.json")
        imported, skipped = other_book.import_csv(csv_path)
        self.assertEqual((imported, skipped), (1, 0))
        self.assertEqual(other_book.contacts[0].name, "Alice")
        self.assertTrue(other_book.contacts[0].favorite)

    def test_ui_smoke(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            app = ContactBookApp(root, book=self.book)
            app.load_samples()
            self.assertEqual(len(self.book.contacts), 5)
            app.toggle_theme()
            self.assertEqual(app.theme_name, "dark")
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
