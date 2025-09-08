from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, ContextTypes, filters

from src.presentation.di import build_container
from src.infrastructure.logging import get_logger 


ASK = 1

# Инициализируем логгер
logger = get_logger(__name__)


def menu_button():
    """Клавиатура быстрых действий для главного меню."""
    from telegram import ReplyKeyboardMarkup
    return ReplyKeyboardMarkup([["Фильтр"], ["Показать текущий фильтр"]], resize_keyboard=True)


async def start(update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик /start. Перенаправляет на установку фильтра."""
    logger.info(f"Пользователь {update.effective_user.id} запустил бота")
    return await filter_start(update, context)


async def show_filter(update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает текущий фильтр по названию вакансии из ConfigStore."""
    container = context.application.bot_data["container"]
    current = container["config"].get_title_filter()
    logger.info(f"Пользователь {update.effective_user.id} запросил текущий фильтр: {current}")
    await update.message.reply_text(f"Текущий фильтр по названию: {current}", reply_markup=menu_button())


async def filter_start(update, context: ContextTypes.DEFAULT_TYPE):
    """Запрашивает у пользователя ключевое слово для фильтрации вакансий."""
    from telegram import ReplyKeyboardRemove
    logger.info(f"Пользователь {update.effective_user.id} начал настройку фильтра")
    await update.message.reply_text(
        "Введи часть названия вакансии (например, Аналитик, Python):",
        reply_markup=ReplyKeyboardRemove(),
    )
    # Переводит диалог в состояние ожидание ответа
    return ASK


async def filter_save(update, context: ContextTypes.DEFAULT_TYPE):
    """Сохраняет фильтр, очищает чат и подтягивает свежую выдачу."""
    container = context.application.bot_data["container"]
    update_filter = container["update_filter"]
    fetch_vacancies = container["fetch_vacancies"]
    clear_chat = container["clear_chat"]

    title = (update.message.text or "").strip()
    if not title:
        logger.warning(f"Пользователь {update.effective_user.id} отправил пустое название")
        await update.message.reply_text("Название не распознано. Попробуй ещё раз.")
        return ASK

    logger.info(f"Пользователь {update.effective_user.id} установил фильтр: '{title}'")
    
    try:
        update_filter.execute(title)
        await update.message.reply_text(
            f"Готово! Фильтр по названию обновлён: {title}\nУдаляю старые сообщения и обновляю выдачу…",
            reply_markup=menu_button(),
        )
        
        await clear_chat.execute()
        sent_count = await fetch_vacancies.execute(title)
        
        logger.info(f"Обработка фильтра '{title}' завершена. Отправлено {sent_count} вакансий")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке фильтра '{title}': {e}")
        await update.message.reply_text(
            "Произошла ошибка при обработке запроса. Попробуйте ещё раз.",
            reply_markup=menu_button(),
        )
    
    return ConversationHandler.END


def build_app():
    """Собирает Telegram-приложение и регистрирует обработчики диалогов."""
    logger.info("Сборка Telegram-приложения")
    container = build_container()

    app = Application.builder().token(container["bot"].token).build()
    app.bot_data["container"] = container

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", filter_start),
            CommandHandler("filter", filter_start),
            MessageHandler(filters.Regex("^(Фильтр)$"), filter_start),
        ],
        states={
            ASK: [MessageHandler(filters.TEXT & ~filters.COMMAND, filter_save)],
        },
        fallbacks=[],
    )

    app.add_handler(MessageHandler(filters.Regex("^(Показать текущий фильтр)$"), show_filter))
    app.add_handler(conv)
    
    # Плановая проверка новых вакансий каждые 5 минут
    async def periodic_check(context: ContextTypes.DEFAULT_TYPE) -> None:
        try:
            c = context.application.bot_data["container"]
            title = c["config"].get_title_filter()
            sent = await c["fetch_vacancies"].execute(title)
            logger.debug(f"Плановая проверка: отправлено {sent} новых вакансий по фильтру '{title}'")
        except Exception as e:
            logger.error(f"Ошибка в плановой проверке вакансий: {e}")

    app.job_queue.run_repeating(periodic_check, interval=300, first=30)

    logger.info("Telegram-приложение собрано успешно")
    return app


def run():
    """Точка входа для запуска бота"""
    logger.info("Запуск бота")
    app = build_app()
    
    try:
        app.run_polling()
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки, завершаем работу")
    except Exception as e:
        logger.error(f"Критическая ошибка при работе бота: {e}")
        raise


if __name__ == "__main__":
    run()


