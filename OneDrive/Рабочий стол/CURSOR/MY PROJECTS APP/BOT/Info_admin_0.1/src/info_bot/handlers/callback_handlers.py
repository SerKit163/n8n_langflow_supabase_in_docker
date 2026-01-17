"""
Обработчики для callback-шаблонов
"""

import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func, and_, text
from datetime import datetime, timedelta
from typing import List

logger = logging.getLogger(__name__)


def register_callback_handlers(router: Router, db_service, content_service):
    """Регистрация обработчиков callback-шаблонов"""
    
    # ============================================
    # 1. РЕАКЦИИ НА КОНТЕНТ
    # ============================================
    
    @router.callback_query(F.data.startswith("reaction:"))
    async def reaction_callback(callback: CallbackQuery):
        """Обработка реакций на контент"""
        try:
            # Парсим данные: reaction:type:content_id
            parts = callback.data.split(":")
            reaction_type = parts[1]  # like, useful, love
            content_id = int(parts[2]) if len(parts) > 2 else None
            
            user_id = callback.from_user.id
            
            if not content_id:
                await callback.answer("❌ Ошибка: контент не найден")
                return
            
            async with db_service.get_session() as session:
                # Проверяем, есть ли уже такая реакция
                result = await session.execute(
                    text("""
                        SELECT id FROM content_reactions 
                        WHERE user_id = :user_id AND content_id = :content_id 
                        AND reaction_type = :reaction_type
                    """),
                    {"user_id": user_id, "content_id": content_id, "reaction_type": reaction_type}
                )
                existing = result.fetchone()
                
                if existing:
                    # Удаляем реакцию
                    await session.execute(
                        text("DELETE FROM content_reactions WHERE id = :id"),
                        {"id": existing[0]}
                    )
                    await session.commit()
                    
                    # Получаем статистику
                    stats = await session.execute(
                        text("""
                            SELECT reaction_type, COUNT(*) as count 
                            FROM content_reactions 
                            WHERE content_id = :content_id 
                            GROUP BY reaction_type
                        """),
                        {"content_id": content_id}
                    )
                    stats_dict = {row[0]: row[1] for row in stats}
                    
                    await callback.answer(
                        f"Реакция убрана\n"
                        f"👍 Полезно: {stats_dict.get('useful', 0)} | "
                        f"❤️ Нравится: {stats_dict.get('like', 0)}"
                    )
                else:
                    # Добавляем реакцию
                    await session.execute(
                        text("""
                            INSERT INTO content_reactions (user_id, content_id, reaction_type)
                            VALUES (:user_id, :content_id, :reaction_type)
                        """),
                        {"user_id": user_id, "content_id": content_id, "reaction_type": reaction_type}
                    )
                    await session.commit()
                    
                    # Получаем статистику
                    stats = await session.execute(
                        text("""
                            SELECT reaction_type, COUNT(*) as count 
                            FROM content_reactions 
                            WHERE content_id = :content_id 
                            GROUP BY reaction_type
                        """),
                        {"content_id": content_id}
                    )
                    stats_dict = {row[0]: row[1] for row in stats}
                    
                    reaction_names = {
                        'useful': '👍 Полезно',
                        'like': '❤️ Нравится',
                        'love': '💖 Супер'
                    }
                    
                    await callback.answer(
                        f"{reaction_names.get(reaction_type, 'Реакция')} добавлена!\n"
                        f"👍 {stats_dict.get('useful', 0)} | ❤️ {stats_dict.get('like', 0)}",
                        show_alert=True
                    )
                
                # Логируем аналитику
                await session.execute(
                    text("""
                        INSERT INTO callback_analytics 
                        (user_id, content_id, callback_type, callback_data, success)
                        VALUES (:user_id, :content_id, :callback_type, :callback_data, 1)
                    """),
                    {
                        "user_id": user_id,
                        "content_id": content_id,
                        "callback_type": "reaction",
                        "callback_data": callback.data
                    }
                )
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error in reaction callback: {e}")
            await callback.answer("❌ Произошла ошибка", show_alert=True)
    
    
    # ============================================
    # 2. ПОДПИСКА НА КАТЕГОРИЮ
    # ============================================
    
    @router.callback_query(F.data.startswith("subscribe:category:"))
    async def subscribe_category_callback(callback: CallbackQuery):
        """Подписка на категорию"""
        try:
            category_id = int(callback.data.split(":")[2])
            user_id = callback.from_user.id
            
            async with db_service.get_session() as session:
                # Проверяем существующую подписку
                result = await session.execute(
                    text("""
                        SELECT id, is_active FROM category_subscriptions 
                        WHERE user_id = :user_id AND category_id = :category_id
                    """),
                    {"user_id": user_id, "category_id": category_id}
                )
                existing = result.fetchone()
                
                # Получаем название категории
                cat_result = await session.execute(
                    text("SELECT title FROM categories WHERE id = :id"),
                    {"id": category_id}
                )
                category = cat_result.fetchone()
                category_name = category[0] if category else "категорию"
                
                if existing:
                    # Переключаем подписку
                    new_status = not existing[1]
                    await session.execute(
                        text("""
                            UPDATE category_subscriptions 
                            SET is_active = :status, updated_at = :now
                            WHERE id = :id
                        """),
                        {"status": new_status, "now": datetime.utcnow(), "id": existing[0]}
                    )
                    
                    if new_status:
                        message = f"✅ Вы подписались на '{category_name}'!\nВы будете получать уведомления о новых постах."
                    else:
                        message = f"🔕 Вы отписались от '{category_name}'"
                else:
                    # Создаем новую подписку
                    await session.execute(
                        text("""
                            INSERT INTO category_subscriptions 
                            (user_id, category_id, is_active, notify_on_new_post)
                            VALUES (:user_id, :category_id, 1, 1)
                        """),
                        {"user_id": user_id, "category_id": category_id}
                    )
                    message = f"✅ Вы подписались на '{category_name}'!\nВы будете получать уведомления о новых постах."
                
                await session.commit()
                await callback.answer(message, show_alert=True)
                
                # Аналитика
                await session.execute(
                    text("""
                        INSERT INTO callback_analytics 
                        (user_id, callback_type, callback_data, success)
                        VALUES (:user_id, :callback_type, :callback_data, 1)
                    """),
                    {
                        "user_id": user_id,
                        "callback_type": "subscribe",
                        "callback_data": callback.data
                    }
                )
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error in subscribe callback: {e}")
            await callback.answer("❌ Ошибка подписки", show_alert=True)
    
    
    # ============================================
    # 3. НАПОМИНАНИЯ
    # ============================================
    
    @router.callback_query(F.data.startswith("remind:"))
    async def remind_callback(callback: CallbackQuery):
        """Установка напоминания"""
        try:
            # remind:1h:content_id или remind:24h:content_id
            parts = callback.data.split(":")
            time_period = parts[1]  # 1h, 24h
            content_id = int(parts[2])
            user_id = callback.from_user.id
            
            # Вычисляем время напоминания
            if time_period == "1h":
                remind_at = datetime.utcnow() + timedelta(hours=1)
                time_text = "через 1 час"
            elif time_period == "24h":
                remind_at = datetime.utcnow() + timedelta(hours=24)
                time_text = "завтра в это же время"
            elif time_period == "3d":
                remind_at = datetime.utcnow() + timedelta(days=3)
                time_text = "через 3 дня"
            else:
                await callback.answer("❌ Неверный период напоминания")
                return
            
            async with db_service.get_session() as session:
                # Получаем информацию о контенте
                content = await content_service.get_content_by_id(content_id)
                if not content:
                    await callback.answer("❌ Контент не найден")
                    return
                
                # Создаем напоминание
                await session.execute(
                    text("""
                        INSERT INTO content_reminders 
                        (user_id, content_id, remind_at, message_text)
                        VALUES (:user_id, :content_id, :remind_at, :message_text)
                    """),
                    {
                        "user_id": user_id,
                        "content_id": content_id,
                        "remind_at": remind_at,
                        "message_text": f"⏰ Напоминание: {content.title or 'Пост #' + str(content_id)}"
                    }
                )
                await session.commit()
                
                await callback.answer(
                    f"✅ Напоминание установлено!\n"
                    f"Я напомню вам {time_text}",
                    show_alert=True
                )
                
                # Аналитика
                await session.execute(
                    text("""
                        INSERT INTO callback_analytics 
                        (user_id, content_id, callback_type, callback_data, success)
                        VALUES (:user_id, :content_id, :callback_type, :callback_data, 1)
                    """),
                    {
                        "user_id": user_id,
                        "content_id": content_id,
                        "callback_type": "reminder",
                        "callback_data": callback.data
                    }
                )
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error in remind callback: {e}")
            await callback.answer("❌ Ошибка создания напоминания", show_alert=True)
    
    
    # ============================================
    # 4. ПОХОЖИЕ ПОСТЫ
    # ============================================
    
    @router.callback_query(F.data.startswith("related:category:"))
    async def related_posts_callback(callback: CallbackQuery):
        """Показать похожие посты из категории"""
        try:
            category_id = int(callback.data.split(":")[2])
            user_id = callback.from_user.id
            
            # Получаем посты из этой категории
            contents = await content_service.get_content_by_category(category_id, limit=5)
            
            if not contents:
                await callback.answer("📭 Похожих постов пока нет", show_alert=True)
                return
            
            # Создаем клавиатуру с похожими постами
            builder = InlineKeyboardBuilder()
            
            for content in contents:
                title = content.title or f"Пост #{content.id}"
                if len(title) > 40:
                    title = title[:37] + "..."
                
                builder.button(
                    text=f"📄 {title}",
                    callback_data=f"content_view:{content.id}"
                )
            
            builder.button(
                text="⬅️ Назад",
                callback_data="back_to_content"
            )
            
            builder.adjust(1)
            
            await callback.message.edit_text(
                f"📚 <b>Похожие материалы</b>\n\n"
                f"Выберите пост для просмотра:",
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            
            await callback.answer()
            
            # Аналитика
            async with db_service.get_session() as session:
                await session.execute(
                    text("""
                        INSERT INTO callback_analytics 
                        (user_id, callback_type, callback_data, success)
                        VALUES (:user_id, :callback_type, :callback_data, 1)
                    """),
                    {
                        "user_id": user_id,
                        "callback_type": "related_posts",
                        "callback_data": callback.data
                    }
                )
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error in related posts callback: {e}")
            await callback.answer("❌ Ошибка загрузки похожих постов", show_alert=True)
    
    
    # ============================================
    # 5. БОНУСЫ / ПРОМОКОДЫ
    # ============================================
    
    @router.callback_query(F.data.startswith("bonus:claim:"))
    async def bonus_claim_callback(callback: CallbackQuery):
        """Активация бонуса/промокода"""
        try:
            promo_code = callback.data.split(":")[2]
            user_id = callback.from_user.id
            
            async with db_service.get_session() as session:
                # Ищем промокод
                result = await session.execute(
                    text("""
                        SELECT id, description, bonus_type, bonus_value, 
                               max_uses, current_uses, expires_at, is_active
                        FROM bonus_codes 
                        WHERE code = :code
                    """),
                    {"code": promo_code}
                )
                bonus = result.fetchone()
                
                if not bonus:
                    await callback.answer("❌ Промокод не найден", show_alert=True)
                    return
                
                bonus_id, description, bonus_type, bonus_value, max_uses, current_uses, expires_at, is_active = bonus
                
                # Проверки
                if not is_active:
                    await callback.answer("❌ Промокод деактивирован", show_alert=True)
                    return
                
                if expires_at and datetime.fromisoformat(expires_at) < datetime.utcnow():
                    await callback.answer("❌ Срок действия промокода истек", show_alert=True)
                    return
                
                if max_uses and current_uses >= max_uses:
                    await callback.answer("❌ Промокод уже использован максимальное количество раз", show_alert=True)
                    return
                
                # Проверяем, не использовал ли пользователь уже этот промокод
                usage_check = await session.execute(
                    text("""
                        SELECT id FROM bonus_code_usage 
                        WHERE user_id = :user_id AND bonus_code_id = :bonus_id
                    """),
                    {"user_id": user_id, "bonus_id": bonus_id}
                )
                if usage_check.fetchone():
                    await callback.answer("❌ Вы уже использовали этот промокод", show_alert=True)
                    return
                
                # Активируем промокод
                await session.execute(
                    text("""
                        INSERT INTO bonus_code_usage (user_id, bonus_code_id)
                        VALUES (:user_id, :bonus_id)
                    """),
                    {"user_id": user_id, "bonus_id": bonus_id}
                )
                
                # Обновляем счетчик использований
                await session.execute(
                    text("""
                        UPDATE bonus_codes 
                        SET current_uses = current_uses + 1 
                        WHERE id = :id
                    """),
                    {"id": bonus_id}
                )
                
                await session.commit()
                
                # Формируем сообщение о бонусе
                bonus_messages = {
                    'points': f"🎁 Вы получили {int(bonus_value)} бонусных баллов!",
                    'discount': f"🎁 Вы получили скидку {int(bonus_value)}%!",
                    'premium': f"🎁 Вы получили Premium на {int(bonus_value)} дней!"
                }
                
                message = bonus_messages.get(bonus_type, f"🎁 Бонус активирован!")
                if description:
                    message += f"\n\n{description}"
                
                await callback.answer(message, show_alert=True)
                
                # Отправляем подтверждение
                await callback.message.answer(
                    f"✅ <b>Промокод активирован!</b>\n\n"
                    f"📌 Код: <code>{promo_code}</code>\n"
                    f"{message}",
                    parse_mode="HTML"
                )
                
                # Аналитика
                await session.execute(
                    text("""
                        INSERT INTO callback_analytics 
                        (user_id, callback_type, callback_data, success)
                        VALUES (:user_id, :callback_type, :callback_data, 1)
                    """),
                    {
                        "user_id": user_id,
                        "callback_type": "bonus",
                        "callback_data": callback.data
                    }
                )
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error in bonus callback: {e}")
            await callback.answer("❌ Ошибка активации промокода", show_alert=True)
    
    
    # ============================================
    # ВСПОМОГАТЕЛЬНЫЙ ОБРАБОТЧИК ДЛЯ ПРОСМОТРА КОНТЕНТА
    # ============================================
    
    @router.callback_query(F.data.startswith("content_view:"))
    async def content_view_callback(callback: CallbackQuery):
        """Просмотр конкретного контента"""
        try:
            content_id = int(callback.data.split(":")[1])
            content = await content_service.get_content_by_id(content_id)
            
            if not content:
                await callback.answer("❌ Контент не найден")
                return
            
            # Здесь используем существующую функцию отображения контента
            from ..handlers.content import display_content
            await display_content(callback.message, content, callback.from_user.id)
            await callback.answer()
            
        except Exception as e:
            logger.error(f"Error in content view: {e}")
            await callback.answer("❌ Ошибка загрузки контента")
    
    
    logger.info("✅ Callback handlers registered successfully")

