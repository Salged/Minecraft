import os
import tempfile
from pathlib import Path
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, FSInputFile
from .parsers import parse_schematic
from .analysis import make_report, make_csv

router = Router()
ALLOWED = (".litematic", ".schem")
MAX_FILE_SIZE = 20 * 1024 * 1024

@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я анализирую схемы Minecraft Java.\n\n"
        "Отправь файл .litematic или .schem — я посчитаю блоки, "
        "количество материалов, стаки и остатки.\n\n"
        "Воздух в строительные материалы не включается."
    )

@router.message(Command("help"))
async def help_command(message: Message):
    await message.answer("Поддерживаются файлы .litematic и .schem размером до 20 МБ. Просто отправь файл документом.")

@router.message(F.document)
async def document_handler(message: Message, bot):
    doc = message.document
    filename = doc.file_name or "schematic"
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED:
        await message.answer("Неизвестный формат. Пришли файл с расширением .litematic или .schem.")
        return
    if doc.file_size and doc.file_size > MAX_FILE_SIZE:
        await message.answer("Файл больше допустимого лимита 20 МБ.")
        return

    status = await message.answer("Получил файл. Анализирую схему…")
    with tempfile.TemporaryDirectory() as tmp:
        input_path = os.path.join(tmp, filename)
        file = await bot.get_file(doc.file_id)
        await bot.download_file(file.file_path, input_path)
        try:
            counts, dimensions, metadata = parse_schematic(input_path)
            report = make_report(counts, dimensions, metadata, filename)
            txt_path = os.path.join(tmp, "analysis_report.txt")
            csv_path = os.path.join(tmp, "materials.csv")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(report)
            with open(csv_path, "w", encoding="utf-8-sig") as f:
                f.write(make_csv(counts))
            await status.edit_text(
                f"Готово!\nФормат: {metadata['format']}\n"
                f"Непустых блоков: {sum(counts.values()):,}\n"
                f"Разновидностей материалов: {len(counts)}".replace(",", " ")
            )
            await message.answer_document(FSInputFile(txt_path, filename="analysis_report.txt"), caption="Полный отчёт")
            await message.answer_document(FSInputFile(csv_path, filename="materials.csv"), caption="Материалы в CSV")
        except Exception as exc:
            await status.edit_text(f"Не удалось обработать файл: {exc}")

@router.message()
async def fallback(message: Message):
    await message.answer("Отправь мне файл .litematic или .schem либо используй /help.")