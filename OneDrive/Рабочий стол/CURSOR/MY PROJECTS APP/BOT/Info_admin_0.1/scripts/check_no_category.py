import asyncio
import argparse
import os
import sys

# Добавляем корень проекта в PYTHONPATH
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.info_bot.database.database import DatabaseService, get_database_url
from src.info_bot.core.config import InfoBotConfig
from src.info_bot.services.content_service import ContentService


async def main(section_id: int, page: int = 1, per_page: int = 5):
    database_url = get_database_url()
    config = InfoBotConfig(
        bot_token=os.getenv("TELEGRAM_TOKEN", "test_token"),
        super_admin_id=int(os.getenv("SUPER_ADMIN_ID", "0") or 0),
        admin_telegram_ids=[],
    )
    db = DatabaseService(database_url)
    await db.initialize()
    content_service = ContentService(db, config)

    items_nc, total_nc = await content_service.get_content_by_section_paginated(
        section_id, page=page, per_page=per_page, no_category=True
    )
    print(f"Section {section_id}: no-category total={total_nc}, page_items={len(items_nc)}")
    for c in items_nc:
        print(
            f"- id={c.id}, title={c.title}, category_id={c.category_id}, "
            f"is_active={c.is_active}, order_index={c.order_index}"
        )

    await db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Check no-category content pagination for a section"
    )
    parser.add_argument("--section-id", type=int, required=True)
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--per-page", type=int, default=5)
    args = parser.parse_args()
    asyncio.run(main(args.section_id, args.page, args.per_page))

