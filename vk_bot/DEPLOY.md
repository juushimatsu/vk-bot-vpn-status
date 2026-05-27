# Инструкция по развёртыванию VK-бота управления доступом к VPN

## Требования

- Python 3.10+
- pip (менеджер пакетов Python)
- Группа ВКонтакте с включённым Long Poll API
- Сервер (VPS/VDS) с выходом в интернет (для постоянной работы бота)

---

## 1. Подготовка группы ВКонтакте

1. Создайте группу ВКонтакте (если ещё нет).
2. Перейдите в **Управление → Работа с API → Создать ключ** и получите токен доступа.
   - Нужны разрешения: **Сообщения сообщества** (отправка и чтение), **Фотографии** (для QR-кодов).
3. Включите **Long Poll API**: Управление → Работа с API → Long Poll API → Включён.
4. В настройках Long Poll API выберите версию **5.131** или выше.
5. В разделе **Сообщения сообщества** включите:
   - «Сообщения сообщества» — Включены
   - «Разрешить сообщения сообщества» — Да

---

## 2. Установка на Linux

### 2.1. Клонирование репозитория

```bash
git clone <url_репозитория>
cd vk-bot-vpn-status/vk_bot
```

### 2.2. Установка системных зависимостей

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-venv python3-pip -y

# CentOS/RHEL
sudo dnf install python3 python3-pip -y
```

### 2.3. Создание виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2.4. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 2.5. Настройка конфигурации

```bash
cp .env.example .env
nano .env
```

Заполните:

```
BOT_TOKEN=vk1.a.ваш_реальный_токен
ADMIN_IDS=123456789
```

### 2.6. Запуск (ручной, для тестирования)

```bash
source venv/bin/activate
python bot.py
```

### 2.7. Автозапуск через systemd

Создайте файл `/etc/systemd/system/vk-vpn-bot.service`:

```ini
[Unit]
Description=VK VPN Bot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/home/your_user/vk-bot-vpn-status/vk_bot
ExecStart=/home/your_user/vk-bot-vpn-status/vk_bot/venv/bin/python bot.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

Активация и запуск:

```bash
sudo systemctl daemon-reload
sudo systemctl enable vk-vpn-bot
sudo systemctl start vk-vpn-bot
```

Проверка:

```bash
sudo systemctl status vk-vpn-bot
sudo journalctl -u vk-vpn-bot -f    # логи в реальном времени
```

Остановка / перезапуск:

```bash
sudo systemctl stop vk-vpn-bot
sudo systemctl restart vk-vpn-bot
```

### 2.8. Автозапуск через cron (альтернатива)

Для простого варианта без systemd добавьте в crontab:

```bash
crontab -e
```

```
@reboot cd /home/your_user/vk-bot-vpn-status/vk_bot && /home/your_user/vk-bot-vpn-status/vk_bot/venv/bin/python bot.py >> /home/your_user/bot.log 2>&1
```

---

## 3. Установка на Windows

### 3.1. Клонирование репозитория

```powershell
git clone <url_репозитория>
cd vk-bot-vpn-status\vk_bot
```

### 3.2. Установка Python

Скачайте и установите Python 3.10+ с [python.org](https://www.python.org/downloads/).
При установке отметьте **"Add Python to PATH"**.

### 3.3. Создание виртуального окружения

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> Если PowerShell выдаёт ошибку выполнения скриптов, выполните:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

### 3.4. Установка зависимостей

```powershell
pip install -r requirements.txt
```

### 3.5. Настройка конфигурации

```powershell
copy .env.example .env
notepad .env
```

Заполните:

```
BOT_TOKEN=vk1.a.ваш_реальный_токен
ADMIN_IDS=123456789
```

### 3.6. Ручной запуск

```powershell
.\venv\Scripts\Activate.ps1
python bot.py
```

### 3.7. Автозапуск через Task Scheduler

1. Откройте **Task Scheduler** (Планировщик задач).
2. Нажмите **Create Task**.
3. Вкладка **General**:
   - Name: `VK VPN Bot`
   - Выберите **Run whether user is logged on or not**
   - Отметьте **Run with highest privileges**
4. Вкладка **Triggers**:
   - New → Begin the task: **At startup**
5. Вкладка **Actions**:
   - Action: **Start a program**
   - Program: `C:\path\to\vk-bot-vpn-status\vk_bot\venv\Scripts\python.exe`
   - Arguments: `bot.py`
   - Start in: `C:\path\to\vk-bot-vpn-status\vk_bot`
6. Нажмите **OK**, введите пароль пользователя.

### 3.8. Автозапуск через NSSM (альтернатива)

```powershell
# Установите NSSM: https://nssm.cc/download
nssm install VKVPNBot
```

В появившемся диалоге укажите:
- Path: `C:\path\to\vk-bot-vpn-status\vk_bot\venv\Scripts\python.exe`
- Arguments: `bot.py`
- Startup directory: `C:\path\to\vk-bot-vpn-status\vk_bot`

```powershell
nssm start VKVPNBot
```

---

## 4. Запуск через Docker (Linux / Windows)

### 4.1. Создайте `Dockerfile` в папке `vk_bot`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "bot.py"]
```

### 4.2. Сборка и запуск

```bash
# Linux
docker build -t vk-vpn-bot .
docker run -d \
  --name vk-vpn-bot \
  --restart=always \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/media:/app/media \
  --env-file .env \
  vk-vpn-bot

# Windows (PowerShell)
docker build -t vk-vpn-bot .
docker run -d `
  --name vk-vpn-bot `
  --restart=always `
  -v ${PWD}/data:/app/data `
  -v ${PWD}/media:/app/media `
  --env-file .env `
  vk-vpn-bot
```

Логи:

```bash
docker logs -f vk-vpn-bot
```

---

## 5. Первичная настройка

После запуска бота напишите ему в ЛС группы от имени администратора. Вы увидите админ-панель с кнопками.

### Создание ключей

Через кнопки (🔑 Управление ключами → ➕ Создать ключ) или команду:

```
/addkey Ключ для Ивана
```

Бот ответит:
```
✅ Ключ создан:
Название: Ключ для Ивана
Ключ: fb7fda91-7740-4b9b-b0d2-0e61756066ab
```

### Установка данных подключения

Через кнопки (📡 Данные подключений → выбираем ключ → выбираем сервис → задаём ссылку/QR) или команды:

```
/setvpnurl 1 olsfrt://example.com/config
/setbsurl 1 https://example.com/bypass
/sethysturl 1 hysteria2://example.com:443?auth=pass123
```

При установке ссылки бот предложит автоматически сгенерировать QR-код.

### Установка статусов

```
/setstatus vpn working
/setstatus bs working
/setstatus hyst working
```

Или через кнопки: 📊 Статусы → Статус VPN → ✅ Работает.

---

## 6. Резервное копирование

### Linux

```bash
# Бэкап БД
cp data/bot.db backup/bot_$(date +%Y%m%d).db

# Бэкап QR-изображений
tar -czf backup/qr_$(date +%Y%m%d).tar.gz media/qr/
```

Рекомендуется cron для ежедневного бэкапа:

```bash
# Добавьте в crontab:
0 3 * * * cp /path/to/vk_bot/data/bot.db /path/to/backup/bot_$(date +\%Y\%m\%d).db
```

### Windows

```powershell
# Бэкап БД
Copy-Item data\bot.db backup\bot_$(Get-Date -Format 'yyyyMMdd').db

# Бэкап QR
Compress-Archive -Path media\qr\ -DestinationPath backup\qr_$(Get-Date -Format 'yyyyMMdd').zip
```

---

## 7. Безопасность

- **Не коммитьте** файл `.env` — он содержит токен бота. Убедитесь, что `.env` добавлен в `.gitignore`.
- Ограничьте доступ к серверу по SSH (ключи, запрет парольной аутентификации).
- База данных SQLite хранится в открытом виде — обеспечьте защиту на уровне файловой системы.
- Регулярно обновляйте зависимости: `pip install --upgrade -r requirements.txt`.
- На Linux ограничьте права на файл `.env`: `chmod 600 .env`.

---

## 8. Обновление бота

```bash
cd vk-bot-vpn-status
git pull
cd vk_bot
source venv/bin/activate    # Linux
# или .\venv\Scripts\Activate.ps1  # Windows
pip install -r requirements.txt
sudo systemctl restart vk-vpn-bot   # Linux systemd
# или перезапустите вручную / через Task Scheduler на Windows
```

> При обновлении БД автоматически применяются миграции (добавление новых колонок). Данные сохраняются.

---

## 9. Устранение неполадок

| Проблема | Решение |
|----------|---------|
| Бот не отвечает | Проверьте токен в `.env`, убедитесь что Long Poll API включён |
| `VKAPIError_15: Access denied` | Пересоздайте токен с правами «Сообщения» и «Фотографии» |
| Ошибка при отправке QR | Убедитесь, что директория `media/qr/` доступна для записи |
| Флуд-бан VK API | Увеличьте задержку в `utils/notifications.py` (переменная `MESSAGE_DELAY`) |
| База данных заблокирована | Убедитесь, что запущен только один экземпляр бота |
| Команды админа не работают | Проверьте, что ваш VK ID указан в `ADMIN_IDS` в `.env` |
| Кнопки не срабатывают | Убедитесь, что бот зарегистрирован и перезапущен после изменений |
