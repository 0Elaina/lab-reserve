from lab_reserve.core.database import SessionDep
from lab_reserve.modules.lab.services.category_service import LabCategoryService
from lab_reserve.modules.lab.services.lab_service import LabService


def get_lab_category_service(session: SessionDep) -> LabCategoryService:
    return LabCategoryService(session)


def get_lab_service(session: SessionDep) -> LabService:
    return LabService(session)
