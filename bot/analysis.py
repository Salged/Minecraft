from collections import Counter

# Русские названия наиболее распространённых блоков.
# Для неизвестных идентификаторов используется понятное преобразование ID.
RU_NAMES = {
    "deepslate_bricks": "Кирпичи из глубинного сланца",
    "spruce_planks": "Еловые доски",
    "stripped_spruce_log": "Обтёсанное еловое бревно",
    "dark_oak_leaves": "Листва тёмного дуба",
    "spruce_leaves": "Еловая листва",
    "spruce_slab": "Еловая плита",
    "deepslate_brick_stairs": "Ступени из глубинного сланца",
    "grass_block": "Блок травы",
    "spruce_stairs": "Еловые ступени",
    "oak_leaves": "Дубовая листва",
    "spruce_trapdoor": "Еловый люк",
    "spruce_log": "Еловое бревно",
    "spruce_fence": "Еловый забор",
    "dirt": "Земля",
    "short_grass": "Невысокая трава",
    "deepslate_brick_slab": "Плита из глубинного сланца",
    "deepslate_brick_wall": "Ограда из глубинного сланца",
    "moss_block": "Блок мха",
    "bookshelf": "Книжная полка",
    "podzol": "Подзол",
    "cobblestone": "Булыжник",
    "red_carpet": "Красный ковёр",
    "spruce_wood": "Еловая древесина",
    "lantern": "Фонарь",
    "farmland": "Пашня",
    "tuff": "Туф",
    "wheat": "Пшеница",
    "stripped_spruce_wood": "Обтёсанная еловая древесина",
    "spruce_door": "Еловая дверь",
    "stone": "Камень",
    "hay_block": "Сноп сена",
    "mossy_cobblestone": "Замшелый булыжник",
    "cobbled_deepslate": "Булыжный глубинный сланец",
    "oak_button": "Дубовая кнопка",
    "decorated_pot": "Декорированный горшок",
    "moss_carpet": "Моховой ковёр",
    "red_bed": "Красная кровать",
    "red_wool": "Красная шерсть",
    "cobblestone_stairs": "Булыжные ступени",
    "spruce_wall_sign": "Еловая настенная табличка",
    "cobblestone_slab": "Булыжная плита",
    "tall_grass": "Высокая трава",
    "potted_poppy": "Мак в горшке",
    "glowstone": "Светокамень",
    "barrel": "Бочка",
    "campfire": "Костёр",
    "potted_azure_bluet": "Хаустония голубая в горшке",
    "sweet_berry_bush": "Куст сладких ягод",
    "lily_of_the_valley": "Ландыш",
    "azalea": "Азалия",
    "piston": "Поршень",
    "chest": "Сундук",
    "azure_bluet": "Хаустония голубая",
    "oxeye_daisy": "Ромашка",
    "torch": "Факел",
    "red_mushroom": "Красный гриб",
    "potted_dandelion": "Одуванчик в горшке",
    "potted_oxeye_daisy": "Ромашка в горшке",
    "spruce_pressure_plate": "Еловая нажимная плита",
    "dandelion": "Одуванчик",
    "brown_mushroom": "Коричневый гриб",
    "spruce_sapling": "Саженец ели",
    "spruce_fence_gate": "Еловая калитка",
    "leaf_litter": "Опавшая листва",
    "chiseled_stone_bricks": "Резные каменные кирпичи",
    "allium": "Лук декоративный",
    "cauldron": "Котёл",
    "smoker": "Коптильня",
    "target": "Мишень",
    "tripwire_hook": "Крюк",
    "potted_oak_sapling": "Саженец дуба в горшке",
    "potted_azalea_bush": "Азалия в горшке",
    "potted_flowering_azalea_bush": "Цветущая азалия в горшке",
    "wall_torch": "Настенный факел",
    "enchanting_table": "Чародейский стол",
}

def block_name(block_id):
    namespace, _, name = block_id.partition(":")
    if name in RU_NAMES:
        return RU_NAMES[name]
    return name.replace("_", " ").capitalize()

def make_report(counts, dimensions, metadata, filename):
    total = sum(counts.values())
    lines = [
        "ОТЧЁТ АНАЛИЗА СХЕМЫ MINECRAFT",
        "=" * 38,
        f"Файл: {filename}",
        f"Формат: {metadata['format']}",
        "Размер(ы) региона(ов): " + "; ".join(f"{x} × {y} × {z}" for x, y, z in dimensions),
        f"Регионов: {len(dimensions)}",
        f"Непустых блоков: {total:,}".replace(",", " "),
        f"Разновидностей блоков: {len(counts)}",
        f"Сущностей в файле: {metadata.get('entities', 0)}",
        f"Блоков с дополнительными данными: {metadata.get('block_entities', 0)}",
        "",
        "МАТЕРИАЛЫ",
        "-" * 38,
    ]
    for block_id, amount in counts.most_common():
        stacks, remainder = divmod(amount, 64)
        lines.append(f"{block_name(block_id)} — {amount} шт. ({stacks} стаков + {remainder})")
    lines += [
        "",
        "Примечания:",
        "• Воздух не включён в список строительных материалов.",
        "• 1 стак принят равным 64 блокам.",
        "• Варианты одного блока с разными состояниями объединяются.",
        "• Сущности и содержимое контейнеров не прибавляются к строительным блокам.",
    ]
    return "\n".join(lines)

def _download_block_icon(block_id, cache_dir, size=96):
    """Скачивает изометрическую иконку блока и кэширует её локально."""
    import urllib.request
    from urllib.error import HTTPError, URLError
    from urllib.parse import quote

    name = block_id.partition(":")[2] or block_id
    # Не допускаем попадание произвольного пути в имя файла или URL.
    if not name or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789_-." for ch in name):
        return None

    cache_path = cache_dir / f"{name}.png"
    if cache_path.is_file() and cache_path.stat().st_size > 8:
        return cache_path

    url = f"https://blockrender.dev/render/block/{quote(name)}.png?size={size}&fit=block"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MinecraftMaterialBot/1.0", "Accept": "image/png"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            if response.status != 200 or "image/png" not in response.headers.get("Content-Type", ""):
                return None
            data = response.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return None
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(data)
        return cache_path
    except Exception:
        # Отсутствующая иконка или временная недоступность сервиса
        # не должны мешать формированию ведомости.
        return None


def make_xlsx(counts, dimensions, metadata, filename, output_path):
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.drawing.image import Image as XLImage

    wb = Workbook()
    ws = wb.active
    ws.title = "Материалы"
    ws.sheet_view.showGridLines = False

    # Колонка A отведена под настоящие PNG-рендеры блоков.
    ws.merge_cells("A1:F1")
    ws["A1"] = "ВЕДОМОСТЬ МАТЕРИАЛОВ MINECRAFT"
    ws["A1"].font = Font(name="Arial", size=16, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="243B53")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    total = sum(counts.values())
    info = [
        ("Файл", filename),
        ("Формат", metadata["format"]),
        ("Размер", "; ".join(f"{x} × {y} × {z}" for x, y, z in dimensions)),
        ("Всего блоков", total),
        ("Разновидностей", len(counts)),
    ]
    for row_idx, (label, value) in enumerate(info, start=3):
        ws.cell(row_idx, 1, label).font = Font(bold=True, color="243B53")
        ws.cell(row_idx, 2, value)

    header_row = 9
    headers = ["Иконка", "Название блока", "ID блока", "Количество", "Стаков", "Остаток"]
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(header_row, col, header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2874A6")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Кэш хранится рядом с проектом и переживает обычные перезапуски процесса.
    cache_dir = Path(__file__).resolve().parent.parent / "data" / "block_icons"
    block_ids = list(counts.keys())
    icon_paths = {}
    # Параллельная загрузка ускоряет первую обработку больших схем.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {block_id: pool.submit(_download_block_icon, block_id, cache_dir) for block_id in block_ids}
        for block_id, future in futures.items():
            try:
                icon_paths[block_id] = future.result()
            except Exception:
                icon_paths[block_id] = None

    for row_idx, (block_id, amount) in enumerate(counts.most_common(), start=header_row + 1):
        stacks, remainder = divmod(amount, 64)
        values = [None, block_name(block_id), block_id, amount, stacks, remainder]
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row_idx, col, value)
            cell.alignment = Alignment(vertical="center")
            if row_idx % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EAF2F8")
        for col in (4, 5, 6):
            ws.cell(row_idx, col).alignment = Alignment(horizontal="right", vertical="center")

        icon_path = icon_paths.get(block_id)
        if icon_path:
            try:
                image = XLImage(str(icon_path))
                image.width = 42
                image.height = 42
                ws.add_image(image, f"A{row_idx}")
            except Exception:
                pass
        ws.row_dimensions[row_idx].height = 38

    last_row = header_row + len(counts)
    if counts:
        table = Table(displayName="MaterialsTable", ref=f"A{header_row}:F{last_row}")
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2", showFirstColumn=False,
            showLastColumn=False, showRowStripes=True, showColumnStripes=False
        )
        ws.add_table(table)

    widths = {1: 11, 2: 36, 3: 40, 4: 16, 5: 12, 6: 12}
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = f"A{header_row + 1}"
    ws.auto_filter.ref = f"A{header_row}:F{last_row}"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.orientation = "landscape"
    ws.print_title_rows = f"1:{header_row}"
    wb.save(output_path)

def make_csv(counts):
    # Оставлено для совместимости; основной пользовательский отчёт — XLSX.
    rows = ["block_id,count,stacks,remainder"]
    for name, amount in counts.most_common():
        stacks, remainder = divmod(amount, 64)
        rows.append(f"{name},{amount},{stacks},{remainder}")
    return "\n".join(rows)
