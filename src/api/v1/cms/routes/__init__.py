from typing import List, Tuple

from sqlalchemy.orm import load_only, joinedload, Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.core.enums.enums import Feature, Role, Action


def get_related_permission(future: Feature
                           , action: Action
                           , related_tenants: List[str]
                           , roles: List[Role]
                           , current_user: CurrentUser
                           , db: Session) -> Tuple[List[str], List[str], dict[tuple[str, str, str], bool]]:
    permissions = (db.query(UserTenantPermissionModel)
                       .options(
                    load_only(UserTenantPermissionModel.tenant_id)
                        , joinedload(UserTenantPermissionModel.permission).load_only(PermissionModel.action, PermissionModel.role_id))
                       .filter(UserTenantPermissionModel.user_id == current_user.user_id
                               , UserTenantPermissionModel.tenant_id.in_(related_tenants)
                               , PermissionModel.role_id.in_([role.value[0] for role in roles])
                               , PermissionModel.feature == future.name
                               ))

    permission_key_map: dict[tuple[str, str, str], bool] = {
        (perm.tenant_id, perm.permission.role_id, perm.permission.action): True
        for perm in permissions
    }

    valid_tenant: List[str] = []
    valid_roles: List[str] = []
    for role in roles:
        for tenant in related_tenants:
            if permission_key_map.get((tenant, role.value[0], action.name)):
                valid_tenant.append(tenant)
                valid_roles.append(role.value[0])

    return valid_tenant, valid_roles, permission_key_map


from src.core.models.models import UserTenantPermissionModel, PermissionModel