from enum import Enum, StrEnum
from typing import Self

from filetype.types import archive, document, image


class FileCategory(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"


class FileType(Enum):
    JPEG = (
        FileCategory.IMAGE,
        image.Jpeg.EXTENSION,
        image.Jpeg.MIME,
        frozenset({image.Jpeg.EXTENSION, "jpeg"}),
        frozenset({image.Jpeg.MIME}),
    )
    PNG = (
        FileCategory.IMAGE,
        image.Png.EXTENSION,
        image.Png.MIME,
        frozenset({image.Png.EXTENSION}),
        frozenset({image.Png.MIME}),
    )
    WEBP = (
        FileCategory.IMAGE,
        image.Webp.EXTENSION,
        image.Webp.MIME,
        frozenset({image.Webp.EXTENSION}),
        frozenset({image.Webp.MIME}),
    )
    GIF = (
        FileCategory.IMAGE,
        image.Gif.EXTENSION,
        image.Gif.MIME,
        frozenset({image.Gif.EXTENSION}),
        frozenset({image.Gif.MIME}),
    )
    PDF = (
        FileCategory.DOCUMENT,
        archive.Pdf.EXTENSION,
        archive.Pdf.MIME,
        frozenset({archive.Pdf.EXTENSION}),
        frozenset({archive.Pdf.MIME}),
    )
    DOC = (
        FileCategory.DOCUMENT,
        document.Doc.EXTENSION,
        document.Doc.MIME,
        frozenset({document.Doc.EXTENSION}),
        frozenset({document.Doc.MIME, document.Xls.MIME, document.Ppt.MIME}),
    )
    DOCX = (
        FileCategory.DOCUMENT,
        document.Docx.EXTENSION,
        document.Docx.MIME,
        frozenset({document.Docx.EXTENSION}),
        frozenset({document.Docx.MIME, archive.Zip.MIME}),
    )
    XLS = (
        FileCategory.DOCUMENT,
        document.Xls.EXTENSION,
        document.Xls.MIME,
        frozenset({document.Xls.EXTENSION}),
        frozenset({document.Doc.MIME, document.Xls.MIME, document.Ppt.MIME}),
    )
    XLSX = (
        FileCategory.DOCUMENT,
        document.Xlsx.EXTENSION,
        document.Xlsx.MIME,
        frozenset({document.Xlsx.EXTENSION}),
        frozenset({document.Xlsx.MIME, archive.Zip.MIME}),
    )
    PPT = (
        FileCategory.DOCUMENT,
        document.Ppt.EXTENSION,
        document.Ppt.MIME,
        frozenset({document.Ppt.EXTENSION}),
        frozenset({document.Doc.MIME, document.Xls.MIME, document.Ppt.MIME}),
    )
    PPTX = (
        FileCategory.DOCUMENT,
        document.Pptx.EXTENSION,
        document.Pptx.MIME,
        frozenset({document.Pptx.EXTENSION}),
        frozenset({document.Pptx.MIME, archive.Zip.MIME}),
    )
    TXT = (
        FileCategory.DOCUMENT,
        "txt",
        "text/plain",
        frozenset({"txt"}),
        frozenset({"text/plain"}),
    )
    MD = (
        FileCategory.DOCUMENT,
        "md",
        "text/markdown",
        frozenset({"md"}),
        frozenset({"text/markdown"}),
    )
    CSV = (
        FileCategory.DOCUMENT,
        "csv",
        "text/csv",
        frozenset({"csv"}),
        frozenset({"text/csv"}),
    )

    def __init__(
        self,
        category: FileCategory,
        extension: str,
        mimetype: str,
        allowed_extensions: frozenset[str],
        allowed_mimetypes: frozenset[str],
    ) -> None:
        self.category = category
        self.extension = extension
        self.mimetype = mimetype
        self.allowed_extensions = allowed_extensions
        self.allowed_mimetypes = allowed_mimetypes

    @classmethod
    def from_ext(cls, ext: str) -> Self | None:
        return next((item for item in cls if ext in item.allowed_extensions), None)
