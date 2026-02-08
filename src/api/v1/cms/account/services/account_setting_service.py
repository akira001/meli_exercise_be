import uuid as uuid_pkg
from collections import defaultdict
from typing import List

from psycopg2.errors import UniqueViolation
from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentUser
from src.api.v1.cms.account.routes import get_related_permission
from src.api.v1.cms.account.schemas.account_setting_schema import (
    AccountInfo,
    CreateAccount,
    FilterParams,
    PermissionMapping,
    UpdateAccount,
)
from src.api.v1.cms.account.services import get_web_url
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import DUPLICATE_PHONE_NUMBER
from src.core.commons.message_commons import (
    PERMISSION_DENIED,
    SMS_REGISTER_MESSAGE_AGENCY,
    SMS_REGISTER_MESSAGE_SERVICE,
)
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.configs import settings
from src.core.constants.data_constants import ROOT_PHONE
from src.core.enums.enums import (
    Action,
    CountryCode,
    Feature,
    FeatureDetail,
    Role,
    WebType,
)
from src.core.exception.application_exceptions import (
    PermissionDeniedException,
    ValidationException,
)
from src.core.models.models import (
    PermissionModel,
    TenantModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
)
from src.core.utils.function_utils import validate_phone_number_exists
from src.wrs.api import wrs_auth


def get_accounts_by_agency(request: FilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER, Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __get_accounts(request, permission_mapping, related_tenant, current_user, db)


def get_user_agency_by_id(user_id: str, tenant_id: str, current_user: CurrentUser, db: Session) -> CommonResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER, Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __get_account_by_id(user_id, tenant_id, permission_mapping, related_tenant, current_user, db)


def get_user_service_by_id(user_id: str, tenant_id: str, current_user: CurrentUser, db: Session) -> CommonResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [
            Role.SERVICE_SUPER_ADMIN,
            Role.SERVICE_SUB_ADMIN,
            Role.USER_PLAYER,
            Role.USER_SUBSCRIBER,
            Role.CHANEL_ADMIN,
        ],
        Role.SERVICE_SUB_ADMIN.value[0]: [Role.SERVICE_SUB_ADMIN, Role.USER_PLAYER, Role.CHANEL_ADMIN, Role.USER_SUBSCRIBER],
        Role.CHANEL_ADMIN.value[0]: [Role.USER_SUBSCRIBER],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __get_account_by_id(user_id, tenant_id, permission_mapping, related_tenant, current_user, db)


def get_accounts_by_service(request: FilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    permission_mapping: dict[str, List[Role]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [
            Role.SERVICE_SUPER_ADMIN,
            Role.SERVICE_SUB_ADMIN,
        ],
        Role.SERVICE_SUB_ADMIN.value[0]: [Role.SERVICE_SUB_ADMIN],
        Role.CHANEL_ADMIN.value[0]: [Role.USER_SUBSCRIBER],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __get_accounts(request, permission_mapping, related_tenant, current_user, db)


def get_permission_mapping_by_agency(current_user: CurrentUser, db: Session) -> dict[str, List[PermissionMapping]]:
    roles_default = [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER]
    secondary_roles = [Role.API_AGENT]
    actions = [Action.READ, Action.CREATE, Action.UPDATE]

    return __get_permission_mapping(roles_default, secondary_roles, actions, current_user, db)


def get_permission_mapping_by_service(current_user: CurrentUser, db: Session) -> dict[str, List[PermissionMapping]]:
    roles_default = [Role.SERVICE_SUPER_ADMIN, Role.SERVICE_SUB_ADMIN]
    secondary_roles = []
    actions = [Action.READ, Action.CREATE, Action.UPDATE]
    return __get_permission_mapping(roles_default, secondary_roles, actions, current_user, db)


def update_account_by_agency(user_id: str, request: UpdateAccount, current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER, Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __update_account(user_id, request, permission_mapping, related_tenant, current_user, db)


def update_account_by_service(user_id: str, request: UpdateAccount, current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[Role]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [
            Role.SERVICE_SUPER_ADMIN,
            Role.SERVICE_SUB_ADMIN,
            Role.USER_PLAYER,
            Role.USER_SUBSCRIBER,
            Role.CHANEL_ADMIN,
        ],
        Role.SERVICE_SUB_ADMIN.value[0]: [Role.USER_PLAYER, Role.CHANEL_ADMIN, Role.USER_SUBSCRIBER],
        Role.CHANEL_ADMIN.value[0]: [Role.USER_SUBSCRIBER],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __update_account(user_id, request, permission_mapping, related_tenant, current_user, db)


def create_account_by_agency(request: CreateAccount, current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[Role]] = {
        Role.SUPER_ADMIN.value[0]: [Role.SUPER_ADMIN, Role.GENERAL_SERVICE_MANAGER, Role.GENERAL_CONTENT_MANAGER, Role.API_AGENT],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [Role.API_AGENT],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __create_account(request, permission_mapping, related_tenant, current_user, db, WebType.AGENCY)


def create_account_by_service(request: CreateAccount, current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[Role]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [
            Role.SERVICE_SUPER_ADMIN,
            Role.SERVICE_SUB_ADMIN,
        ],
        Role.SERVICE_SUB_ADMIN.value[0]: [Role.USER_PLAYER, Role.CHANEL_ADMIN, Role.USER_SUBSCRIBER],
    }

    related_tenant: List[str] = list(
        db.scalars(select(TenantModel.id).where(TenantModel.parent_id == current_user.tenant.id)).all()
    )

    return __create_account(request, permission_mapping, related_tenant, current_user, db, WebType.SERVICE)


def __update_account(
    user_id: str,
    request: UpdateAccount,
    permission_mapping: dict[str, List[Role]],
    related_tenants: List[str],
    current_user: CurrentUser,
    db: Session,
):
    validate_phone_number_exists(request.phone, db)

    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    _, _, permission_key_map = get_related_permission(
        Feature.ACCOUNT_SETTING, Action.UPDATE, related_tenants, roles, current_user, db
    )

    if not permission_key_map.get((request.belong, request.account_level, Action.UPDATE.name)):
        raise PermissionDeniedException(PERMISSION_DENIED.format(feature=Feature.ACCOUNT_SETTING.name, action=Action.UPDATE.name))

    try:
        db.execute(
            update(UserModel)
            .where(UserModel.id == user_id)
            .values(
                {
                    "phone": request.phone,
                    "user_name": request.name,
                    "is_active": request.status,
                    "memo": request.memo,
                }
            )
        )

        is_changed_tenant = request.old_belong != request.belong
        is_changed_role = request.old_account_level != request.account_level

        if is_changed_tenant or is_changed_role:

            if is_changed_tenant:
                db.execute(
                    delete(UserTenantModel).where(
                        UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == request.old_belong
                    )
                )

                db.execute(
                    insert(UserTenantModel).values(user_id=user_id, tenant_id=request.belong, role_id=request.account_level)
                )

            if is_changed_role:
                db.execute(
                    update(UserTenantModel)
                    .where(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == request.belong)
                    .values(role_id=request.account_level)
                )

            db.execute(
                delete(UserTenantPermissionModel).where(
                    UserTenantPermissionModel.user_id == user_id, UserTenantPermissionModel.tenant_id == request.old_belong
                )
            )

            db.execute(
                insert(UserTenantPermissionModel).values(
                    [{"user_id": user_id, "tenant_id": request.belong, "permission_id": p.id} for p in request.permissions]
                )
            )

        else:
            __update_without_change_perms(db, request, user_id)

        db.commit()
    except IntegrityError as e:
        db.rollback()
        if isinstance(e.orig, UniqueViolation):
            raise ValidationException(message=DUPLICATE_PHONE_NUMBER)

    return 1


def __update_without_change_perms(db, request, user_id):
    perms_removed = []
    perms_new = []
    for permission in request.permissions:
        if permission.is_new:
            perms_new.append({"user_id": user_id, "tenant_id": request.belong, "permission_id": permission.id})
            continue

        if permission.is_delete:
            perms_removed.append((user_id, request.belong, permission.id))
    if perms_removed:
        db.execute(
            delete(UserTenantPermissionModel).where(
                tuple_(
                    UserTenantPermissionModel.user_id,
                    UserTenantPermissionModel.tenant_id,
                    UserTenantPermissionModel.permission_id,
                ).in_(perms_removed)
            )
        )
    if perms_new:
        db.execute(
            insert(UserTenantPermissionModel)
            .values(perms_new)
            .on_conflict_do_nothing(index_elements=["user_id", "tenant_id", "permission_id"])
        )


def __create_account(
    request: CreateAccount,
    permission_mapping: dict[str, List[Role]],
    related_tenants: List[str],
    current_user: CurrentUser,
    db: Session,
    web_type: WebType,
):
    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    validate_phone_number_exists(request.phone, db)

    _, _, permission_key_map = get_related_permission(
        Feature.ACCOUNT_SETTING, Action.CREATE, related_tenants, roles, current_user, db
    )

    if not permission_key_map.get((request.belong, request.account_level, Action.CREATE.name)):
        raise PermissionDeniedException(PERMISSION_DENIED.format(feature=Feature.ACCOUNT_SETTING.name, action=Action.CREATE.name))

    user_id = str(uuid_pkg.uuid4())

    try:

        db.execute(
            insert(UserModel).values(
                id=user_id,
                phone=request.phone,
                user_name=request.name,
                memo=request.memo,
                is_active=True,
                created_by=current_user.user_id,
            )
        )

        db.execute(insert(UserTenantModel).values(user_id=user_id, tenant_id=request.belong, role_id=request.account_level))

        if request.permissions:
            db.execute(
                insert(UserTenantPermissionModel)
                .values(
                    [
                        {"user_id": user_id, "tenant_id": request.belong, "permission_id": permission}
                        for permission in request.permissions
                    ]
                )
                .on_conflict_do_nothing(index_elements=["user_id", "tenant_id", "permission_id"])
            )

        if not settings.IS_SANDBOX and request.phone not in ROOT_PHONE.values():
            send_message_to_user(request.name, request.phone, request.account_level, request.country_code, web_type)

        create_admin_permission_default(user_id, request.belong, request.account_level, db)
        db.commit()

    except IntegrityError as e:
        db.rollback()
        if isinstance(e.orig, UniqueViolation):
            raise ValidationException(message=DUPLICATE_PHONE_NUMBER, error_code=ErrorCode.DUPLICATE_PHONE_NUMBER)

    return 1


def __get_accounts(
    request: FilterParams,
    permission_mapping: dict[str, List[Role]],
    related_tenants: List[str],
    current_user: CurrentUser,
    db: Session,
) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    if not roles:
        return PaginatedResponse(message=Message(code=status.HTTP_200_OK), page=page, size=size, data=[])

    valid_tenant, valid_roles, permission_key_map = get_related_permission(
        Feature.ACCOUNT_SETTING, Action.READ, related_tenants, roles, current_user, db
    )

    query = (
        db.query(UserModel)
        .join(UserTenantModel)
        .filter(
            UserModel.id != current_user.user_id,
            UserTenantModel.tenant_id.in_(valid_tenant),
            UserTenantModel.role_id.in_(valid_roles),
        )
        .order_by(UserModel.created_at.desc())
    )

    if request.from_date and request.to_date:
        query = query.filter(func.date(UserModel.created_at).between(request.from_date, request.to_date))

    if request.is_activate:
        query = query.filter(UserModel.is_active)

    if request.belong_to:
        query = query.filter(UserTenantModel.tenant_id == request.belong_to)

    if request.levels:
        query = query.filter(UserTenantModel.role_id.in_([request.levels]))

    user_list = query.offset(skip).limit(size).all()
    total = query.count()

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=[__to_account_info(user, [], permission_key_map, db) for user in user_list],
    )


def __get_account_by_id(
    user_id: str,
    tenant_id: str,
    permission_mapping: dict[str, List[Role]],
    related_tenants: List[str],
    current_user: CurrentUser,
    db: Session,
) -> CommonResponse:

    roles: List[Role] = permission_mapping.get(current_user.role.id, [])

    related_tenants.append(current_user.tenant.id)

    valid_tenant, _, permission_key_map = get_related_permission(
        Feature.ACCOUNT_SETTING, Action.READ, related_tenants, roles, current_user, db
    )

    if tenant_id not in valid_tenant:
        raise PermissionDeniedException(PERMISSION_DENIED.format(feature=Feature.ACCOUNT_SETTING.name, action=Action.READ.name))

    query = db.query(UserModel).join(UserTenantModel).filter(UserModel.id == user_id, UserTenantModel.tenant_id == tenant_id)

    user = query.first()

    permissions = (
        db.query(UserTenantPermissionModel.permission_id)
        .filter(UserTenantPermissionModel.user_id == user_id, UserTenantPermissionModel.tenant_id == tenant_id)
        .all()
    )

    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=__to_account_info(user, [p.permission_id for p in permissions], permission_key_map, db),
        success=True,
    )


def __get_permission_mapping(
    roles_default: List[Role], secondary_roles: List[Role], actions: List[Action], current_user: CurrentUser, db: Session
) -> dict[str, List[PermissionMapping]]:

    response: dict[str, List[PermissionMapping]] = {}

    for action in actions:
        final_roles = []

        _, valid_roles, _ = get_related_permission(
            Feature.ACCOUNT_SETTING, action, [current_user.tenant.id], roles_default, current_user, db
        )

        for rd in roles_default:
            if rd.value[0] in valid_roles:
                final_roles.append(rd)

        results: List[PermissionMapping] = [
            PermissionMapping(
                id=current_user.tenant.id,
                name=current_user.tenant.name,
                roles=[CurrentRole(id=role.value[0], name=role.value[1]) for role in final_roles],
            )
        ]

        response[action.name] = results

    return response


def __to_account_info(
    account: UserModel, permissions: List[str], permission_key_map: dict[tuple[str, str, str], bool], db: Session
) -> AccountInfo:
    tenant = account.user_tenants[0] if account.user_tenants else None

    registrant: List[str] = []
    if account.created_by:
        created_by_user = db.execute(
            select(UserModel.user_name, UserModel.phone).where(UserModel.id == account.created_by)
        ).first()
        if created_by_user:
            registrant.extend([created_by_user.user_name, created_by_user.phone])

    return AccountInfo(
        id=account.id,
        phone=account.phone,
        name=account.user_name or "",
        memo=account.memo or "",
        last_login=account.last_login,
        date_created=account.created_at,
        registrant=registrant,
        account_level=tenant.role_id if tenant else "",
        account_level_name=tenant.role.name if tenant else "",
        belong=tenant.tenant_id if tenant else "",
        status=account.is_active,
        updatable=permission_key_map.get((tenant.tenant_id, tenant.role_id, Action.UPDATE.name), False),
        deletable=permission_key_map.get((tenant.tenant_id, tenant.role_id, Action.DELETE.name), False),
        permissions=permissions,
    )


def init_permission_table_mapping_by_agency(current_user: CurrentUser, db: Session):
    permission_mapping: dict[str, List[str]] = {
        Role.SUPER_ADMIN.value[0]: [
            FeatureDetail.ACCOUNT_SETTING_SUPER_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_GENERAL_SERVICE_MANAGER.value,
            FeatureDetail.ACCOUNT_SETTING_GENERAL_CONTENT_MANAGER.value,
            FeatureDetail.ACCOUNT_SETTING_AGENT_ADMIN.value,
            FeatureDetail.QUESTIONNAIRE_SUPER_ADMIN.value,
            FeatureDetail.EXERCISE_CONTENT_SUPER_ADMIN.value,
            FeatureDetail.WORKOUT_PROTOCOL_SUPER_ADMIN.value,
            FeatureDetail.ADDITION_CONTENT_SUPER_ADMIN.value,
        ],
        Role.GENERAL_CONTENT_MANAGER.value[0]: [
            FeatureDetail.QUESTIONNAIRE_GENERAL_CONTENT_MANAGER.value,
            FeatureDetail.EXERCISE_CONTENT_GENERAL_CONTENT_MANAGER.value,
            FeatureDetail.WORKOUT_PROTOCOL_GENERAL_CONTENT_MANAGER.value,
            FeatureDetail.ADDITION_CONTENT_GENERAL_CONTENT_MANAGER.value,
        ],
        Role.GENERAL_SERVICE_MANAGER.value[0]: [
            FeatureDetail.ACCOUNT_SETTING_AGENT_ADMIN.value,
            FeatureDetail.AGENT_CONSULTANT_GENERAL_SERVICE_MANAGER.value,
        ],
    }

    return __init_permission_table_mapping([WebType.AGENCY.name, WebType.API_AGENT.name], permission_mapping, current_user, db)


def init_permission_table_mapping_by_service(current_user: CurrentUser, db: Session):
    permission_mapping_test: dict[str, List[str]] = {
        Role.SERVICE_SUPER_ADMIN.value[0]: [
            FeatureDetail.ACCOUNT_SETTING_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_SERVICE_SUB_ADMIN.value,
            FeatureDetail.MEMBER_SETTING_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.INQUIRY_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_CHANNEL_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_CHANNEL_SUBSCRIBER.value,
            FeatureDetail.SUBSCRIBER_CONSULTANT_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.NOTIFICATION_CHANNEL_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.NOTIFICATION_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.CUSTOM_PROTOCOL_CHANNEL_SERVICE_SUPER_ADMIN.value,
            FeatureDetail.FAQ_SERVICE_SUPER_ADMIN.value,
        ],
        Role.SERVICE_SUB_ADMIN.value[0]: [
            FeatureDetail.MEMBER_SETTING_SERVICE_SUB_ADMIN.value,
            FeatureDetail.INQUIRY_SERVICE_SUB_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_CHANNEL_ADMIN.value,
            FeatureDetail.ACCOUNT_SETTING_CHANNEL_SUBSCRIBER.value,
            FeatureDetail.SUBSCRIBER_CONSULTANT_SERVICE_SUB_ADMIN.value,
            FeatureDetail.NOTIFICATION_CHANNEL_SERVICE_SUB_ADMIN.value,
            FeatureDetail.NOTIFICATION_SERVICE_SUB_ADMIN.value,
            FeatureDetail.CUSTOM_PROTOCOL_CHANNEL_SERVICE_SUB_ADMIN.value,
            FeatureDetail.FAQ_SERVICE_SUB_ADMIN.value,
        ],
    }

    return __init_permission_table_mapping([WebType.SERVICE.name], permission_mapping_test, current_user, db)


def __init_permission_table_mapping(
    belong_to: List[str], permission_mapping: dict[str, List[str]], current_user: CurrentUser, db: Session
):
    permissions = (
        db.query(
            PermissionModel.role_id, PermissionModel.label, PermissionModel.id, PermissionModel.action, PermissionModel.feature
        )
        .filter(PermissionModel.belong_to.in_(belong_to))
        .all()
    )

    grouped = defaultdict(lambda: defaultdict(list))
    grouped_label = defaultdict(set)

    for perm in permissions:
        key = perm.feature + ":" + perm.role_id
        grouped[key][key].append({"id": perm.id, "action": perm.action})
        grouped_label[key].add(perm.label) if perm.label else None

    result = {}
    for key, values in grouped.items():
        result[key] = []
        for feature, perms in values.items():
            feature_final = list(grouped_label.get(feature, set()))[0] if grouped_label.get(feature) else ""
            result[key].append({"feature": feature_final, "permissions": perms})

    final_result = {}
    for key, value in permission_mapping.items():
        final_result[key] = []

        for v in value:
            if v in result:
                final_result[key].extend(result[v])

    return final_result


def send_message_to_user(
    user_name: str,
    phone: str,
    role: str,
    country_code: str,
    web_type: WebType,
):
    if country_code and country_code != CountryCode.KOREAN.value:
        return

    MESSAGE_FORMATS = {WebType.AGENCY: SMS_REGISTER_MESSAGE_AGENCY, WebType.SERVICE: SMS_REGISTER_MESSAGE_SERVICE}

    web_url = get_web_url(web_type)
    body = MESSAGE_FORMATS.get(web_type, "").format(user_name=user_name, role=role, web_url=web_url)
    params = {
        "body": body,
        "recipientNo": phone,
    }
    wrs_auth.send_message(params)


def create_admin_permission_default(user_id: str, tenant_id: str, role_id: str, db: Session):
    permissions_stmt = select(PermissionModel).where(
        PermissionModel.feature.in_(
            [
                Feature.BASIC_INFORMATION.name,
            ]
        ),
        PermissionModel.role_id == role_id,
    )
    permissions = db.execute(permissions_stmt).scalars().all()

    if permissions:
        db.execute(
            insert(UserTenantPermissionModel)
            .values([{"user_id": user_id, "tenant_id": tenant_id, "permission_id": p.id} for p in permissions])
            .on_conflict_do_nothing(index_elements=["user_id", "tenant_id", "permission_id"])
        )
        db.commit()
