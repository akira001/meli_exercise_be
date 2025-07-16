from collections import defaultdict
from tkinter.font import names
from typing import Callable, List, Sequence, Iterable, Dict, Any, Tuple

from pyexpat.errors import messages
from sqlalchemy import select, func, table, update, delete
from sqlalchemy.orm import Session, joinedload, load_only
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser, CurrentRole
from src.api.v1.cms.routes import get_related_permission
from src.api.v1.cms.schemas.account_setting_schema import FilterParams, AccountInfo, PermissionMapping, CreateAccount, \
    UpdateAccount
from src.core.commons.message_commons import PERMISSION_DENIED
from src.core.commons.response_commons import PaginatedResponse, Message
from src.core.enums.enums import Role, Feature, Action
from src.core.exception.application_exceptions import PermissionDeniedException
from src.core.models.models import UserModel, UserTenantModel, TenantModel, UserTenantPermissionModel, PermissionModel


def get_accounts_by_agency(request: FilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER,
                                    Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT]
    }

    related_tenant: List[str] = list(db.scalars(
        select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all())

    return __get_accounts(request, permission_mapping, related_tenant, current_user, db)

def get_accounts_by_service(request: FilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [Role.SERVICE_SUPER_ADMIN, Role.SERVICE_SUB_ADMIN, Role.USER_PLAYER,
                                            Role.USER_SUBSCRIBER, Role.CHANEL_ADMIN],
        Role.SERVICE_SUB_ADMIN.value[0]: [Role.USER_PLAYER, Role.CHANEL_ADMIN, Role.USER_SUBSCRIBER],
        Role.CHANEL_ADMIN.value[0]: [Role.USER_SUBSCRIBER]
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all())

    return __get_accounts(request, permission_mapping, related_tenant, current_user, db)

def get_permission_mapping_by_agency(current_user: CurrentUser, db: Session) -> List[PermissionMapping]:
    roles_default = [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER]
    secondary_roles = [Role.API_AGENT]
    return __get_permission_mapping(roles_default, secondary_roles, current_user, db)

def get_permission_mapping_by_service(current_user: CurrentUser, db: Session) -> List[PermissionMapping]:
    roles_default = [Role.SERVICE_SUPER_ADMIN, Role.SERVICE_SUB_ADMIN, Role.USER_PLAYER]
    secondary_roles = [Role.CHANEL_ADMIN, Role.USER_PLAYER]
    return __get_permission_mapping(roles_default, secondary_roles, current_user, db)

def update_account_by_agency(request: UpdateAccount, current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER,
                                    Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT]
    }

    related_tenant: List[str] = list(db.scalars(
        select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all())

    return __update_account(request, permission_mapping, related_tenant, current_user, db)

def __update_account(request: UpdateAccount, permission_mapping: dict[str, List[Role]], related_tenants: List[str], current_user: CurrentUser, db: Session):
    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    _, _, permission_key_map = get_related_permission(Feature.ACCOUNT_SETTING, Action.UPDATE, related_tenants, roles,
                                                      current_user, db)

    if not permission_key_map.get((request.belong, request.account_level, Action.UPDATE.name)):
        raise PermissionDeniedException(PERMISSION_DENIED.format(feature=Feature.ACCOUNT_SETTING.name, action=Action.UPDATE.name))

    stmt = (
        update(UserModel)
        .where(UserModel.id == request.id)
        .values({
            "phone": request.phone,
            "user_name": request.name,
            "is_active": request.status,
            "memo": request.memo,
        })
    )
    db.execute(stmt)

    is_changed = request.old_belong != request.belong or request.old_account_level != request.account_level

    if is_changed:
        delete(UserTenantModel).where(
            UserTenantModel.user_id == request.id
            , UserTenantModel.tenant_id == request.old_belong
        )

        db.bulk_insert_mappings(
            UserTenantModel
            ,
        )
    else:


    db.commit()
    return 1

def __create_account(request: CreateAccount, permission_mapping: dict[str, List[Role]], related_tenants: List[str], current_user: CurrentUser, db: Session):
    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    _, _, permission_key_map = get_related_permission(Feature.ACCOUNT_SETTING, Action.CREATE, related_tenants, roles, current_user, db)

    if not permission_key_map.get((request.belong, request.account_level, Action.CREATE.name)):
        raise PermissionDeniedException(PERMISSION_DENIED.format(feature=Feature.ACCOUNT_SETTING.name, action=Action.CREATE.name))

    # db.commit()
    return 1

def __get_accounts(request: FilterParams, permission_mapping: dict[str, List[Role]], related_tenants: List[str], current_user: CurrentUser, db: Session) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    if not roles:
        return PaginatedResponse(message=Message(code=status.HTTP_200_OK)
                          , page=page
                          , size=size
                          , data=[])

    valid_tenant, valid_roles, permission_key_map = get_related_permission(Feature.ACCOUNT_SETTING, Action.READ, related_tenants, roles, current_user, db)

    query = db.query(UserModel).join(UserTenantModel).filter(UserModel.id != current_user.user_id
                                                             , UserTenantModel.tenant_id.in_(valid_tenant)
                                                             , UserTenantModel.role_id.in_(valid_roles))

    if request.from_date and request.to_date:
        query = query.filter(func.date(UserModel.created_at).between(request.from_date, request.to_date))

    if request.is_activate:
        query = query.filter(UserModel.is_active == True)

    if request.belong_to:
        query = query.filter(UserTenantModel.tenant_id == request.belong_to)

    if request.levels:
        query = query.filter(UserTenantModel.role_id.in_([request.levels]))

    user_list = query.offset(skip).limit(size).all()
    total = query.count()

    return PaginatedResponse(message=Message(code=status.HTTP_200_OK)
        , page=page
        , size=size
        , total=total
        , data=[__to_account_info(user, permission_key_map) for user in user_list])

def __get_permission_mapping(roles_default: List[Role], secondary_roles: List[Role], current_user: CurrentUser, db: Session) -> List[PermissionMapping]:
    results : List[PermissionMapping] = [
        PermissionMapping(id=current_user.tenant.id, name=current_user.tenant.name, roles=[CurrentRole(id=role.value[0], name=role.value[1]) for role in roles_default])]

    related_tenant = db.query(TenantModel).filter(TenantModel.parent_id == current_user.tenant.id).all()

    for tenant in related_tenant:
        results.append(PermissionMapping(id=tenant.id, name=tenant.name, roles=[CurrentRole(id=role.value[0], name=role.value[1]) for role in secondary_roles]))

    return results


def __to_account_info(account: UserModel, permission_key_map: dict[tuple[str, str, str], bool]) -> AccountInfo:
    tenant = account.user_tenants[0] if account.user_tenants else None
    return AccountInfo(
        id=account.id,
        phone=account.phone,
        name=account.user_name,
        memo=account.memo,
        lastLogin=account.last_login,
        dateCreated=account.created_at,
        registrant=account.created_by_a.user_name if account.created_by_a else "",
        accountLevel=tenant.role_id if tenant else "",
        belong=tenant.tenant_id if tenant else "",
        status=account.is_active,
        updatable=permission_key_map.get((tenant.tenant_id, tenant.role_id, Action.UPDATE.name), False),
        deletable=permission_key_map.get((tenant.tenant_id, tenant.role_id, Action.DELETE.name), False)
    )
