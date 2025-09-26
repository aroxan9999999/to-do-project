# bot/main.py
import asyncio, os, sys, json
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "todo_project.settings")
import django
django.setup()
from django.conf import settings

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from aiogram.fsm.storage.memory import MemoryStorage

from aiogram_dialog import Dialog, DialogManager, setup_dialogs, Window
from aiogram_dialog.widgets.text import Const, Format
from aiogram_dialog.widgets.kbd import Row, Back, Cancel
from aiogram_dialog.widgets.input import TextInput, ManagedTextInput

from aiohttp import ClientSession
from dateutil import parser as dtparser

from .token_store import TokenStore

# ===== Конфиг из Django settings.py =====
@dataclass
class Cfg:
    bot_token: str
    api_base: str
    api_token: str  # дефолтный токен (если юзер не логинился)

CFG = Cfg(
    bot_token=getattr(settings, "BOT_TOKEN", ""),
    api_base=getattr(settings, "API_BASE", "http://127.0.0.1:8000/api"),
    api_token=getattr(settings, "DEFAULT_API_TOKEN", ""),
)

# ===== API-клиент: подставляет токен конкретного tg-пользователя =====
class API:
    def __init__(self, base: str, default_token: str, session: ClientSession, store: TokenStore):
        self.base = base.rstrip("/")
        self.session = session
        self.default_token = default_token
        self.store = store

    def _headers(self, tg_user_id: int):
        user_token = self.store.get_token(tg_user_id)
        user_token = (user_token or "").strip()
        token = user_token or (self.default_token or "").strip()
        tail = (token[-6:] if token else "EMPTY")
        print(f"[API] base={self.base} token_used=...{tail}")

        return {"Authorization": f"Token {token}", "Content-Type": "application/json"}

    async def _read(self, r):
        text = await r.text()
        try:
            data = json.loads(text)
        except Exception:
            data = None
        return data, text

    async def list_tasks(self, tg_user_id: int):
        url = f"{self.base}/tasks/?ordering=-created_at"
        async with self.session.get(url, headers=self._headers(tg_user_id)) as r:
            data, text = await self._read(r)
            if r.status >= 400:
                return {"ok": False, "status": r.status, "error": text}
            return {"ok": True, "data": data or []}

    async def list_tags(self, tg_user_id: int):
        url = f"{self.base}/tags/?ordering=name"
        async with self.session.get(url, headers=self._headers(tg_user_id)) as r:
            data, text = await self._read(r)
            if r.status >= 400:
                return {"ok": False, "status": r.status, "error": text}
            return {"ok": True, "data": data or []}

    async def create_task(self, tg_user_id: int, title: str, description: str | None, due_iso: str | None, tag_ids: list[int]):
        payload = {"title": title, "description": description or "", "status": "todo", "due_at": due_iso, "tags": tag_ids}
        url = f"{self.base}/tasks/"
        async with self.session.post(url, headers=self._headers(tg_user_id), data=json.dumps(payload)) as r:
            data, text = await self._read(r)
            if r.status >= 400:
                return {"ok": False, "status": r.status, "error": text}
            return {"ok": True, "data": data or {}}

# ===== Состояния диалога добавления =====
from aiogram.fsm.state import StatesGroup, State
class AddTaskSG(StatesGroup):
    title = State()
    descr = State()
    due   = State()
    tags  = State()
    done  = State()

# ===== Вспомогательная: парсинг даты =====
def parse_due_to_iso(s: str) -> str | None:
    """
    Поддерживает: "YYYY-MM-DD HH:MM", "YYYY-MM-DDTHH:MM:SSZ", "2025-12-31" и т.п.
    Если без TZ — считаем UTC (можешь сменить на America/Adak, если хочешь).
    """
    s = s.strip()
    if not s or s in ("-", "_"):
        return None
    dt = dtparser.parse(s)
    if not dt.tzinfo:
        from datetime import timezone
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()

# ===== on_success-хендлеры для TextInput (API aiogram-dialog 2.x) =====
async def on_title(message: Message, widget: ManagedTextInput, manager: DialogManager, value: str):
    manager.dialog_data["title"] = value.strip()
    await manager.next()

async def on_descr(message: Message, widget: ManagedTextInput, manager: DialogManager, value: str):
    v = value.strip()
    manager.dialog_data["descr"] = "" if v in ("-", "_", "") else v
    await manager.next()

async def on_due(message: Message, widget: ManagedTextInput, manager: DialogManager, value: str):
    try:
        manager.dialog_data["due"] = parse_due_to_iso(value)
        await manager.next()
    except Exception:
        await message.answer("Неверный формат даты. Пример: 2025-12-31 12:00 или 2025-12-31T12:00:00Z")

async def on_tags(message: Message, widget: ManagedTextInput, manager: DialogManager, value: str):
    v = value.strip()
    tag_ids = []
    if v and v not in ("-", "_"):
        try:
            tag_ids = [int(x.strip()) for x in v.split(",") if x.strip()]
        except:
            await message.answer("Теги должны быть ID через запятую, например: 1,2")
            return
    manager.dialog_data["tags"] = tag_ids

    api: API = manager.middleware_data["api"]
    store: TokenStore = manager.middleware_data["store"]
    tg_id = message.from_user.id

    # Если пользователь не логинился и дефолтного токена нет — подскажем.
    if not store.get_token(tg_id) and not CFG.api_token:
        await message.answer("Сначала авторизуйся: /login <username> <password> или зарегистрируйся: /register <u> <p> [email]")
        return

    res = await api.create_task(
        tg_id,
        manager.dialog_data.get("title", ""),
        manager.dialog_data.get("descr"),
        manager.dialog_data.get("due"),
        tag_ids
    )
    if not res["ok"]:
        await message.answer(f"Не удалось создать задачу (HTTP {res['status']}):\n{res['error']}\n"
                             "Подсказка: проверь, что такие ID тегов существуют. Список: /tags")
        return

    data = res["data"]
    manager.dialog_data["created_id"] = data.get("id")
    await manager.next()

# ===== Диалог =====
add_task_dialog = Dialog(
    Window(
        Const("Введите *заголовок* задачи:"),
        TextInput(id="title_inp", on_success=on_title),
        state=AddTaskSG.title,
        parse_mode="Markdown",
    ),
    Window(
        Const("Введите *описание* или '-' чтобы пропустить:"),
        TextInput(id="descr_inp", on_success=on_descr),
        state=AddTaskSG.descr,
        parse_mode="Markdown",
    ),
    Window(
        Const("Введите дедлайн (например `2025-12-31 12:00` или `2025-12-31T12:00:00Z`):"),
        TextInput(id="due_inp", on_success=on_due),
        state=AddTaskSG.due,
        parse_mode="Markdown",
    ),
    Window(
        Const("Введите ID тегов через запятую (напр. `1,2`) или '-' чтобы пропустить:"),
        TextInput(id="tags_inp", on_success=on_tags),
        Row(Back(Const("Назад")), Cancel(Const("Отмена"))),
        state=AddTaskSG.tags,
        parse_mode="Markdown",
    ),
    Window(
        Format("✅ Создана задача с ID: {dialog_data[created_id]}"),
        Row(Cancel(Const("Готово"))),
        state=AddTaskSG.done,
    ),
)

# ===== Команды =====
async def cmd_start(m: Message):
    await m.answer("Команды:\n/register <u> <p> [email]\n/login <u> <p>\n/logout\n/tags — список тегов (ID → имя)\n/tasks — список задач\n/add — добавить задачу")


async def cmd_tasks(m: Message, dialog_manager: DialogManager):
    api: API = dialog_manager.middleware_data["api"]
    res = await api.list_tasks(m.from_user.id)
    if not res["ok"]:
        if res["status"] == 401:
            await m.answer(
                "401 Unauthorized: сначала /login <username> <password> "
                "или /register <u> <p> [email]\n"
                "Или задайте DEFAULT_API_TOKEN в settings.py."
            )
        else:
            await m.answer(f"Ошибка ({res['status']}):\n{res['error']}")
        return

    tasks = res["data"]
    if not tasks:
        await m.answer("Задач пока нет.")
        return

    def fmt(ts: str | None) -> str:
        if not ts:
            return "—"
        return ts[:16].replace("T", " ")

    lines = []
    for t in tasks:
        tag_names = [tg["name"] for tg in t.get("tags", [])]
        due = fmt(t.get("due_at"))
        lines.append(
            f"• #{t['id']} {t['title']}  [{', '.join(tag_names) or '—'}]  🗓 due: {due}"
        )

    await m.answer("\n".join(lines))


async def cmd_list_tags(m: Message, dialog_manager: DialogManager):
    api: API = dialog_manager.middleware_data["api"]
    res = await api.list_tags(m.from_user.id)
    if not res["ok"]:
        if res["status"] == 401:
            await m.answer("401 Unauthorized: /login или /register.")
        else:
            await m.answer(f"Ошибка ({res['status']}):\n{res['error']}")
        return
    tags = res["data"]
    if not tags:
        await m.answer("Тегов нет. Создай через админку или API.")
        return
    lines = [f"#{t['id']} — {t['name']}" for t in tags]
    await m.answer("Теги:\n" + "\n".join(lines))

async def cmd_add(m: Message, dialog_manager: DialogManager):
    await dialog_manager.start(AddTaskSG.title)

# ===== Регистрация/логин/выход =====
async def cmd_register(m: Message, command: CommandObject, dialog_manager: DialogManager):
    api: API = dialog_manager.middleware_data["api"]
    store: TokenStore = dialog_manager.middleware_data["store"]
    args = (command.args or "").split()
    if len(args) < 2:
        await m.answer("Формат: /register <username> <password> [email]")
        return
    username, password = args[0], args[1]
    email = args[2] if len(args) > 2 else ""
    async with api.session.post(
        f"{CFG.api_base}/auth/register/",
        headers={"Content-Type": "application/json"},
        data=json.dumps({"username": username, "password": password, "email": email}),
    ) as r:
        if r.status not in (200, 201):
            await m.answer(f"Регистрация не удалась: {r.status} {await r.text()}")
            return
        data = await r.json()
        store.set_token(m.from_user.id, data["token"])
        await m.answer("✅ Зарегистрирован и вошёл. Токен сохранён.")

async def cmd_login(m: Message, command: CommandObject, dialog_manager: DialogManager):
    api: API = dialog_manager.middleware_data["api"]
    store: TokenStore = dialog_manager.middleware_data["store"]
    args = (command.args or "").split()
    if len(args) != 2:
        await m.answer("Формат: /login <username> <password>")
        return
    username, password = args
    async with api.session.post(
        f"{CFG.api_base}auth/token/",
        data={"username": username, "password": password},
    ) as r:
        if r.status != 200:
            text = await r.text()
            print(text)
            await m.answer(f"Логин не удался: {r.status} {text[:100]}")
            return
        data = await r.json()
        store.set_token(m.from_user.id, data["token"])
        await m.answer("✅ Вошёл. Токен сохранён.")

async def cmd_logout(m: Message, dialog_manager: DialogManager):
    store: TokenStore = dialog_manager.middleware_data["store"]
    store.del_token(m.from_user.id)
    await m.answer("🚪 Вы вышли. Будет использоваться дефолтный токен из settings.py (если он задан).")

# ===== Точка входа =====
async def main():
    if not CFG.bot_token:
        raise RuntimeError("BOT_TOKEN пуст в settings.py")

    bot = Bot(CFG.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    session = ClientSession()
    store = TokenStore("tokens.json")
    api = API(CFG.api_base, CFG.api_token, session, store)

    @dp.update.outer_middleware()
    async def deps(handler, event, data):
        data["api"] = api
        data["store"] = store
        return await handler(event, data)

    dp.message.register(cmd_start, Command("start"))
    dp.message.register(cmd_list_tags, Command("tags"))
    dp.message.register(cmd_tasks, Command("tasks"))
    dp.message.register(cmd_add,   Command("add"))
    dp.message.register(cmd_register, Command("register"))
    dp.message.register(cmd_login,    Command("login"))
    dp.message.register(cmd_logout,   Command("logout"))

    setup_dialogs(dp)
    dp.include_router(add_task_dialog)

    try:
        await dp.start_polling(bot)
    finally:
        await session.close()

if __name__ == "__main__":
    asyncio.run(main())
