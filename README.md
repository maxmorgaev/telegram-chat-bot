# Telegram Chat Summary Bot

Telegram-бот, который автоматически собирает сообщения из групповых чатов и создает ежедневные саммари переписки с помощью AI.

## Возможности

- 📊 **Ежедневные саммари**: Автоматическая генерация краткого содержания обсуждений за день
- 🔍 **Анализ тем**: Определение основных тем, которые обсуждались в чате
- 🔗 **Ссылки на сообщения**: Прямые ссылки на первое сообщение каждой темы
- 👥 **Список участников**: Информация о том, кто участвовал в каждом обсуждении
- 🤖 **AI-анализ**: Использование Claude AI для интеллектуального анализа переписки

## Требования

- Python 3.9+
- Telegram Bot Token (получить у [@BotFather](https://t.me/botfather))
- Anthropic API Key (получить на [console.anthropic.com](https://console.anthropic.com))

## Установка

1. Клонируйте репозиторий:
```bash
git clone <repository-url>
cd telegram-chat-bot
```

2. Установите зависимости:
```bash
pip install -r requirements.txt
```

3. Создайте файл `.env` на основе `.env.example`:
```bash
cp .env.example .env
```

4. Отредактируйте `.env` и добавьте свои ключи:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
SUMMARY_HOUR=18
SUMMARY_MINUTE=0
TIMEZONE=Europe/Moscow
```

## Как получить токены

### Telegram Bot Token

1. Откройте Telegram и найдите [@BotFather](https://t.me/botfather)
2. Отправьте команду `/newbot`
3. Следуйте инструкциям: введите имя и username для бота
4. Получите токен и скопируйте его в `.env`
5. Рекомендуется также выполнить:
   - `/setjoingroups` - разрешить боту присоединяться к группам
   - `/setprivacy` - отключить privacy mode, чтобы бот видел все сообщения

### Anthropic API Key

1. Зарегистрируйтесь на [console.anthropic.com](https://console.anthropic.com)
2. Перейдите в раздел API Keys
3. Создайте новый ключ и скопируйте его в `.env`

## Запуск

```bash
python bot.py
```

Бот запустится и будет работать в фоновом режиме, собирая сообщения из групповых чатов.

## Добавление бота в группу

1. Найдите вашего бота в Telegram по username
2. Добавьте его в групповой чат
3. Убедитесь, что бот имеет права на чтение сообщений
4. Бот автоматически начнет собирать сообщения

## Команды

- `/start` - Показать приветственное сообщение
- `/help` - Показать справку
- `/summary` - Получить саммари за вчерашний день
- `/summary_today` - Получить саммари за сегодняшний день (текущее состояние)

## Как это работает

1. **Сбор сообщений**: Бот слушает все текстовые сообщения в групповых чатах и сохраняет их в локальную SQLite базу данных

2. **Планирование**: По расписанию (по умолчанию в 18:00) бот генерирует саммари за предыдущий день

3. **AI-анализ**: Сообщения отправляются в Claude AI, который:
   - Определяет основные темы обсуждения
   - Группирует сообщения по темам
   - Выделяет участников каждого обсуждения

4. **Отправка саммари**: Бот отправляет форматированное саммари в чат со ссылками на первые сообщения каждой темы

5. **Очистка**: Старые сообщения (старше 7 дней) автоматически удаляются из базы данных

## Пример саммари

```
📊 Саммари за 28.10.2024

👥 Участники: @alice, @bob, @charlie

📝 Обсуждаемые темы:

1. Планирование встречи
   Обсуждение времени и места для встречи команды в пятницу.
   🔗 Перейти к началу: https://t.me/c/1234567/890
   👤 Участники: @alice, @bob

2. Обсуждение проекта
   Разбор технических деталей нового функционала и распределение задач.
   🔗 Перейти к началу: https://t.me/c/1234567/912
   👤 Участники: @alice, @bob, @charlie

3. Общение
   Неформальная беседа и обмен мнениями.
   🔗 Перейти к началу: https://t.me/c/1234567/945
   👤 Участники: @bob, @charlie
```

## Настройка расписания

Вы можете изменить время отправки саммари в файле `.env`:

```env
SUMMARY_HOUR=20      # Час (0-23)
SUMMARY_MINUTE=30    # Минута (0-59)
TIMEZONE=Europe/Moscow
```

Доступные часовые пояса можно посмотреть [здесь](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones).

## Структура проекта

```
telegram-chat-bot/
├── bot.py              # Основная логика бота
├── config.py           # Конфигурация и настройки
├── database.py         # Работа с базой данных
├── ai_summarizer.py    # AI-анализ и генерация саммари
├── scheduler.py        # Планировщик задач
├── requirements.txt    # Зависимости Python
├── .env.example        # Пример файла конфигурации
├── .gitignore         # Git ignore файл
└── README.md          # Документация
```

## Деплой

### Запуск как системный сервис (systemd)

Создайте файл `/etc/systemd/system/telegram-chat-bot.service`:

```ini
[Unit]
Description=Telegram Chat Summary Bot
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/telegram-chat-bot
ExecStart=/usr/bin/python3 /path/to/telegram-chat-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Запустите сервис:
```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-chat-bot
sudo systemctl start telegram-chat-bot
sudo systemctl status telegram-chat-bot
```

### Docker (опционально)

Вы можете создать Dockerfile для контейнеризации:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "bot.py"]
```

Запуск:
```bash
docker build -t telegram-chat-bot .
docker run -d --name chat-bot --env-file .env telegram-chat-bot
```

## Безопасность

⚠️ **Важно:**
- Никогда не коммитьте файл `.env` в Git
- Храните API ключи в безопасности
- Регулярно обновляйте зависимости
- Убедитесь, что база данных защищена от несанкционированного доступа

## Лицензия

MIT

## Поддержка

Если у вас возникли вопросы или проблемы:
1. Проверьте, что все ключи правильно указаны в `.env`
2. Убедитесь, что бот имеет права на чтение сообщений в группе
3. Проверьте логи на наличие ошибок

## Roadmap

- [ ] Поддержка нескольких языков
- [ ] Веб-интерфейс для просмотра статистики
- [ ] Экспорт саммари в различные форматы
- [ ] Настраиваемые шаблоны саммари
- [ ] Поддержка медиа-файлов в анализе
