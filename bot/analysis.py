from collections import Counter

AIR_NAMES = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}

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
        f"{'Блок':42} {'Шт.':>9} {'Стаков':>8} {'Остаток':>8}",
        "-" * 72,
    ]
    for name, amount in counts.most_common():
        stacks, remainder = divmod(amount, 64)
        lines.append(f"{name:42.42} {amount:9,d} {stacks:8,d} {remainder:8,d}".replace(",", " "))
    lines += [
        "",
        "ПРИМЕЧАНИЯ",
        "- Воздух не включён в список строительных материалов.",
        "- 1 стак принят равным 64 предметам.",
        "- Подсчёт ведётся по идентификаторам блоков; состояния (поворот, половина ступени и т. п.) объединяются.",
        "- Сущности и содержимое контейнеров не прибавляются к количеству строительных блоков.",
    ]
    return "\n".join(lines)

def make_csv(counts):
    rows = ["block_id,count,stacks,remainder"]
    for name, amount in counts.most_common():
        stacks, remainder = divmod(amount, 64)
        rows.append(f"{name},{amount},{stacks},{remainder}")
    return "\n".join(rows)