# Equipment source register

The non-magical equipment records in this release are based on the following
Russian reference pages, checked on 2026-12-06:

- Equipment index: https://next.dnd.su/equipment/
- Weapons and armor tables: https://next.dnd.su/inventory/weapons-and-armor
- Player's Handbook chapter 6: https://dndvault.ru/book-phb-2024/chapter-6-equipment
- Archive inventory article: https://5e14.dnd.su/articles/inventory/147-armor-arms-equipment-tools/
- Archive equipment article: https://5e14.dnd.su/articles/inventory/98-equipment/

The API deliberately does not include `price` or other cost fields in these
objects, per product requirement.  The current catalog keeps one canonical
record per item and uses the newer rules as its base; only non-duplicate
extensions are retained. Magical items and expansion sourcebooks are not mixed
into this non-magical core layer; they require a separate source-checked import
pass.
