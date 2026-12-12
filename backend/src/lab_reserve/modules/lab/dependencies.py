from lab_reserve.core.database import SessionDep
from lab_reserve.modules.lab.services.category_service import LabCategoryService


def get_lab_category_service(session: SessionDep) -> LabCategoryService:
    return LabCategoryService(session)
