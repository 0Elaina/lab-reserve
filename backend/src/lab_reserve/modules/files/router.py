from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile

from lab_reserve.common.response import ApiResponse
from lab_reserve.core.auth import get_auth_context
from lab_reserve.core.config import settings
from lab_reserve.core.storage.service import storage_service
from lab_reserve.core.storage.types import FileCategory
from lab_reserve.modules.files.schemas import FileUploadResponse

router = APIRouter(prefix="/files", tags=["文件接口"])


@router.post(
    "/upload",
    summary="上传文件",
    dependencies=[Depends(get_auth_context)],
    max_body_size=settings.STORAGE_MAX_FILE_SIZE_MB * 1024 * 1024 + 64 * 1024,
)
async def upload_file(
    file: Annotated[UploadFile, File(description="待上传文件")],
    category: Annotated[FileCategory, Form(description="文件大类")],
) -> ApiResponse[FileUploadResponse]:
    stored = await storage_service.save_upload(file, directory=category.value, category=category)
    return ApiResponse.success(FileUploadResponse.of(stored))
