import gzip
import struct

class NBTReader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def take(self, n):
        chunk = self.data[self.pos:self.pos+n]
        if len(chunk) != n:
            raise ValueError("Повреждённый NBT: неожиданный конец файла")
        self.pos += n
        return chunk

    def u8(self): return self.take(1)[0]
    def i8(self): return struct.unpack(">b", self.take(1))[0]
    def i16(self): return struct.unpack(">h", self.take(2))[0]
    def i32(self): return struct.unpack(">i", self.take(4))[0]
    def i64(self): return struct.unpack(">q", self.take(8))[0]

    def string(self):
        length = struct.unpack(">H", self.take(2))[0]
        return self.take(length).decode("utf-8", errors="replace")

    def payload(self, tag):
        if tag == 1: return self.i8()
        if tag == 2: return self.i16()
        if tag == 3: return self.i32()
        if tag == 4: return self.i64()
        if tag == 5: return struct.unpack(">f", self.take(4))[0]
        if tag == 6: return struct.unpack(">d", self.take(8))[0]
        if tag == 7:
            n = self.i32()
            if n < 0: raise ValueError("Некорректный размер NBT-массива")
            return self.take(n)
        if tag == 8: return self.string()
        if tag == 9:
            child_tag, n = self.u8(), self.i32()
            if n < 0: raise ValueError("Некорректный размер NBT-списка")
            return [self.payload(child_tag) for _ in range(n)]
        if tag == 10:
            result = {}
            while True:
                child_tag = self.u8()
                if child_tag == 0: break
                name = self.string()
                result[name] = self.payload(child_tag)
            return result
        if tag == 11:
            n = self.i32()
            if n < 0: raise ValueError("Некорректный размер int-массива")
            return [self.i32() for _ in range(n)]
        if tag == 12:
            n = self.i32()
            if n < 0: raise ValueError("Некорректный размер long-массива")
            return [self.i64() for _ in range(n)]
        raise ValueError(f"Неизвестный тип NBT: {tag}")

def load_nbt(path):
    raw = open(path, "rb").read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    reader = NBTReader(raw)
    root_type = reader.u8()
    if root_type != 10:
        raise ValueError("Корневой тег файла должен быть NBT Compound")
    root_name = reader.string()
    return root_name, reader.payload(root_type)
