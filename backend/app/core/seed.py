from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac import DEFAULT_ROLE_PERMISSIONS, PermissionCode, RoleCode
from app.models.entities import Permission, Role, RolePermission


async def seed_rbac(db: AsyncSession) -> None:
    existing_roles = {
        r.code: r for r in (await db.execute(select(Role))).scalars().all()
    }
    for role_code in RoleCode:
        if role_code.value not in existing_roles:
            role = Role(
                code=role_code.value,
                name=role_code.value.replace("_", " ").title(),
                is_system=True,
            )
            db.add(role)
            existing_roles[role_code.value] = role

    existing_perms = {
        p.code: p for p in (await db.execute(select(Permission))).scalars().all()
    }
    for perm_code in PermissionCode:
        if perm_code.value not in existing_perms:
            perm = Permission(
                code=perm_code.value,
                description=f"Permission for {perm_code.value}",
            )
            db.add(perm)
            existing_perms[perm_code.value] = perm

    await db.flush()

    existing_links = set(
        (rp.role_id, rp.permission_id)
        for rp in (await db.execute(select(RolePermission))).scalars().all()
    )

    for role_code, perms in DEFAULT_ROLE_PERMISSIONS.items():
        role_obj = existing_roles[role_code.value]
        for perm_code in perms:
            perm_obj = existing_perms[perm_code.value]
            if (role_obj.id, perm_obj.id) not in existing_links:
                db.add(RolePermission(role_id=role_obj.id, permission_id=perm_obj.id))

    await db.commit()
