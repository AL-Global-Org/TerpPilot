"""Eyes for windows without readable controls: Windows' own text recognition."""
import asyncio

class Eyes:
    """Reads the words in a picture, and points at things that have none."""

    def __init__(self, reader, pointer=None):
        self.reader, self.pointer = reader, pointer

    def words(self, picture):
        return self.reader.words(picture)

    def find(self, target, image):
        """Where the target is in this picture (rows of blue, green, red), or None."""
        if not self.pointer:
            return None
        from PIL import Image
        return self.pointer.point(Image.fromarray(image[:, :, ::-1]), f"Click {target}.")


class Reader:
    """Windows' own offline text recognition. Gives lines of words, each as (text, x, y, w, h) in image pixels."""

    def __init__(self):
        from winrt.windows.media.ocr import OcrEngine
        self.engine = OcrEngine.try_create_from_user_profile_languages()
        if not self.engine:
            raise RuntimeError("Windows text recognition is not installed")

    def words(self, picture):
        return asyncio.run(self._words(picture))

    async def _words(self, picture):
        from winrt.windows.graphics.imaging import BitmapDecoder
        from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream
        stream = InMemoryRandomAccessStream()
        writer = DataWriter(stream)
        writer.write_bytes(picture)
        await writer.store_async()
        writer.detach_stream()
        stream.seek(0)
        bitmap = await (await BitmapDecoder.create_async(stream)).get_software_bitmap_async()
        found = [[(word.text, *(getattr(word.bounding_rect, v) for v in ("x", "y", "width", "height"))) for word in line.words]
                 for line in (await self.engine.recognize_async(bitmap)).lines]
        bitmap.close()
        stream.close()
        return found
