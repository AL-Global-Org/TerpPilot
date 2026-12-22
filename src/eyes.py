"""Eyes for windows without readable controls: Windows' own text recognition."""
import asyncio
import base64
import io

class Eyes:
    """One window picture, read as lines of text, plus the pointer for things that have no text."""

    def __init__(self, reader, pointer=None):
        self.reader, self.pointer = reader, pointer

    def look(self, png, stretch):
        from PIL import Image
        self.image = Image.open(io.BytesIO(png)).convert("RGB")
        self.scale = 1.0
        if stretch > 1.01:          # an app that ignores display scaling is captured small, in the top left corner
            w, h = (round(v / stretch) for v in self.image.size)
            rest = self.image.crop((w + 4, 0, self.image.width, self.image.height))
            if rest.width and all(a == b for a, b in rest.getextrema()):
                self.image, self.scale = self.image.crop((0, 0, w, h)), stretch
                out = io.BytesIO()
                self.image.save(out, "PNG", compress_level=1)
                png = out.getvalue()
        return self.reader.lines(png)

    def find(self, target):
        """Where the target is, in window pixels for the driver, or None."""
        if not self.pointer:
            return None
        at = self.pointer.point(self.image, f"Click {target}.")
        return at and (at[0] * self.scale, at[1] * self.scale)


class Reader:
    """Windows' own offline text recognition. Returns lines as (text, x, y, w, h) in image pixels."""

    def __init__(self):
        from winrt.windows.media.ocr import OcrEngine
        self.engine = OcrEngine.try_create_from_user_profile_languages()
        if not self.engine:
            raise RuntimeError("Windows text recognition is not installed")

    def lines(self, png):
        return asyncio.run(self._lines(png))

    async def _lines(self, png):
        from winrt.windows.graphics.imaging import BitmapDecoder
        from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream
        stream = InMemoryRandomAccessStream()
        writer = DataWriter(stream)
        writer.write_bytes(png)
        await writer.store_async()
        writer.detach_stream()
        stream.seek(0)
        bitmap = await (await BitmapDecoder.create_async(stream)).get_software_bitmap_async()
        found = []
        for line in (await self.engine.recognize_async(bitmap)).lines:
            r = [word.bounding_rect for word in line.words]
            x, y = min(a.x for a in r), min(a.y for a in r)
            found.append((line.text, x, y, max(a.x + a.width for a in r) - x, max(a.y + a.height for a in r) - y))
        bitmap.close()
        stream.close()
        return found
