import asyncio
import telegram
import requests as r
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# Загружаем локальные переменные окружения токена и id чата
load_dotenv() 

# Токен Telegram-бота и ID чата, куда отправлять вакансии
TOKEN = os.getenv("TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Множество для хранения уже обработанных ID вакансий при запуске проекта
seen_ids = set()


SEEN_FILE = "seen_ids.json"  # путь к файлу со списком уже отправленных вакансий
MSG_FILE = "sent_messages.json"  # путь к файлу с отправленными ID сообщений

# Загружаем сохраненные данные
def load_json(path):
    """Загружает множество из JSON-файла."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

seen_ids = load_json(SEEN_FILE)
sent_messages = load_json(MSG_FILE)

def save_json(path, data):
    """Сохраняет множество в JSON-файл."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(list(data), f)

def message_bot(item):
    """Формирует текст сообщения о вакансии для Telegram. """
    salary = item['salary']  # информация о зарплате (может быть None)
    salary_from = ''
    salary_to = ''
    if salary != None:
        salary_from = f"От {salary['from']} {salary['currency']}" if salary['from'] != None else ""
        salary_to = f"До {salary['to']} {salary['currency']}" if salary['to'] != None else ""
    salary = f'\nЗарплата: {salary_from} {salary_to}' if salary != None else ''

    msg = f"{item['name']}\n\nОпыт: {item['experience']['name']}\n{salary}\n\n{item['alternate_url']}"
    return msg


async def check_vacantion(bot: telegram.Bot) -> None:
    """Ищет свежие вакансии и отправляет их в Telegram-чат.

    Фильтрует вакансии по ключевому слову 'Flutter' и сегодняшней дате публикации.
    Отправленные вакансии помечаются в `seen_ids`, а ID сообщений сохраняются в `sent_messages`.
    """
    base_url = "https://api.hh.ru/vacancies"  
    params = {
        'text': 'Flutter',
        'per_page': 100,  # максимум 100 вакансий на страницу
        'page': 0
    }
    today = datetime.now().date()
    
    page = 0
    total_found = 0
    
    while True:
        params['page'] = page
        response = r.get(base_url, params=params).json()
        
        if not response.get('items'):
            break  # больше нет вакансий
            
        print(f"Страница {page + 1}: найдено {len(response['items'])} вакансий")
        
        for item in response['items']:
            published_at = datetime.fromisoformat(item['published_at'][:-14]).date()
            if item['id'] not in seen_ids and published_at == today:
                seen_ids.add(item["id"])
                print(f"Сегодняшней публикации {item['name']} {item['published_at']}")
                message = await bot.send_message(chat_id=CHAT_ID, text=message_bot(item))
                sent_messages.add(message.message_id)
                total_found += 1
        
        # Проверяем, есть ли ещё страницы
        if page >= response.get('pages', 0) - 1:
            break
            
        page += 1
    
    print(f"Всего найдено сегодняшних вакансий: {total_found}")
    # сохраняем обновленные данные
    save_json(SEEN_FILE, seen_ids)
    save_json(MSG_FILE, sent_messages)


async def clear_chat(bot: telegram.Bot):
    """Удаляет ранее отправленные сообщения бота из чата.

    Проходит по сохранённым `sent_messages` и пытается удалить каждое сообщение.
    Недоступные/уже удалённые сообщения игнорируются.
    """
    global sent_messages
    for msg_id in list(sent_messages):
        try:
            await bot.delete_message(chat_id=CHAT_ID, message_id=msg_id)
            sent_messages.remove(msg_id)
        except Exception:
            pass  # если сообщение уже удалено или не найдено
    save_json(MSG_FILE, sent_messages)

async def run_periodic(interval_seconds: int, task_coro, *args, **kwargs):
    """Периодически запускает корутину с заданным интервалом.

    Args:
        interval_seconds: Интервал между запусками в секундах.
        task_coro: Корунтина (функция), которую нужно вызывать.
        *args, **kwargs: Позиционные и именованные аргументы для корутины.
    """
    while True:
        try:
            await task_coro(*args, **kwargs)
        finally:
            await asyncio.sleep(interval_seconds)

async def main():
    bot = telegram.Bot(token=TOKEN)
    # Проверяем новые вакансии раз в 5 минут
    check_task = asyncio.create_task(run_periodic(300, check_vacantion, bot))
    # Удаляем сообщения раз в 2 дня
    cleanup_task = asyncio.create_task(run_periodic(172800, clear_chat, bot))
    await asyncio.gather(check_task, cleanup_task)

if __name__ == "__main__":
    asyncio.run(main())