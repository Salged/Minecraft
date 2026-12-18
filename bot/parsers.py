from collections import Counter
from .nbt import load_nbt

def _block_name(state):
    if isinstance(state, dict):
        return state.get("Name", "unknown:unknown")
    return str(state).split("[", 1)[0]

def _litematic(root):
    regions = root.get("Regions")
    if not isinstance(regions, dict) or not regions:
        raise ValueError("В Litematic не найдены регионы")
    counts = Counter()
    dimensions = []
    region_names = []

    for region_name, region in regions.items():
        size = region.get("Size", {})
        sx, sy, sz = abs(int(size.get("x", 0))), abs(int(size.get("y", 0))), abs(int(size.get("z", 0)))
        volume = sx * sy * sz
        if not volume:
            continue
        palette = region.get("BlockStatePalette", [])
        packed = region.get("BlockStates", [])
        if not palette or not packed:
            raise ValueError(f"Регион {region_name}: отсутствует палитра или массив блоков")

        bits = max(2, (len(palette) - 1).bit_length())
        per_long = 64 // bits
        mask = (1 << bits) - 1
        for index in range(volume):
            long_index = index // per_long
            if long_index >= len(packed):
                raise ValueError("Массив BlockStates короче ожидаемого")
            offset = (index % per_long) * bits
            palette_index = ((packed[long_index] & 0xFFFFFFFFFFFFFFFF) >> offset) & mask
            if palette_index >= len(palette):
                raise ValueError("Индекс палитры выходит за границы")
            name = _block_name(palette[palette_index])
            if name != "minecraft:air" and name != "minecraft:cave_air" and name != "minecraft:void_air":
                counts[name] += 1

        dimensions.append((sx, sy, sz))
        region_names.append(region_name)

    if not dimensions:
        raise ValueError("В файле нет непустых регионов")
    return counts, dimensions, {
        "format": "Litematic",
        "regions": region_names,
        "entities": sum(len(r.get("Entities", [])) for r in regions.values()),
        "block_entities": sum(len(r.get("TileEntities", [])) for r in regions.values()),
    }

def _read_varints(data, expected):
    values = []
    i = 0
    while i < len(data) and len(values) < expected:
        value = 0
        shift = 0
        while True:
            if i >= len(data):
                raise ValueError("Оборван массив VarInt в Schem")
            byte = data[i]
            i += 1
            value |= (byte & 0x7F) << shift
            if not (byte & 0x80):
                break
            shift += 7
            if shift > 35:
                raise ValueError("Некорректный VarInt в Schem")
        values.append(value)
    if len(values) != expected:
        raise ValueError(f"В Schem ожидалось {expected} блоков, прочитано {len(values)}")
    return values

def _schem(root):
    # Sponge Schematic v2/v3 обычно хранит данные внутри корневого Schematic.
    schematic = root.get("Schematic", root)
    width = int(schematic.get("Width", 0))
    height = int(schematic.get("Height", 0))
    length = int(schematic.get("Length", 0))
    volume = width * height * length
    if not volume:
        raise ValueError("В Schem не удалось определить размеры")

    blocks = schematic.get("Blocks", {})
    palette = blocks.get("Palette", {})
    data = blocks.get("Data")
    if not isinstance(palette, dict) or data is None:
        raise ValueError("В Schem отсутствуют Blocks.Palette или Blocks.Data")

    # Sponge v2/v3 хранит индекс блока как VarInt; значения палитры — индексы.
    reverse_palette = {int(index): name for name, index in palette.items()}
    indices = _read_varints(data, volume)
    counts = Counter()
    for palette_index in indices:
        name = reverse_palette.get(palette_index)
        if name is None:
            raise ValueError(f"В палитре Schem отсутствует индекс {palette_index}")
        name = _block_name(name)
        if name not in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
            counts[name] += 1

    return counts, [(width, height, length)], {
        "format": "Schem",
        "regions": ["Schematic"],
        "entities": len(schematic.get("Entities", [])),
        "block_entities": len(blocks.get("BlockEntities", [])),
        "schem_version": schematic.get("Version", "не указана"),
        "data_version": schematic.get("DataVersion", "не указана"),
    }

def parse_schematic(path):
    _, root = load_nbt(path)
    if "Regions" in root:
        return _litematic(root)
    if "Schematic" in root or ("Blocks" in root and "Width" in root):
        return _schem(root)
    raise ValueError("Формат NBT распознан, но это не Litematic и не Sponge Schem")
