from enum import StrEnum


class RoleCode(StrEnum):
    INSTITUTE_OWNER = "INSTITUTE_OWNER"
    ADMINISTRATOR = "ADMINISTRATOR"
    ADMISSION_STAFF = "ADMISSION_STAFF"
    STUDENT = "STUDENT"
    PARENT_GUARDIAN = "PARENT_GUARDIAN"


class PermissionCode(StrEnum):
    INSTITUTE_READ = "institute:read"
    INSTITUTE_UPDATE = "institute:update"
    COURSE_READ = "course:read"
    COURSE_MANAGE = "course:manage"
    ENQUIRY_CREATE = "enquiry:create"
    ENQUIRY_READ_ALL = "enquiry:read_all"
    ENQUIRY_READ_ASSIGNED = "enquiry:read_assigned"
    ENQUIRY_READ_OWN = "enquiry:read_own"
    ENQUIRY_UPDATE = "enquiry:update"
    ENQUIRY_ASSIGN = "enquiry:assign"
    FOLLOWUP_MANAGE = "followup:manage"
    DEMO_MANAGE = "demo:manage"
    DEMO_READ_OWN = "demo:read_own"
    ADMISSION_APPROVE = "admission:approve"
    STAFF_MANAGE = "staff:manage"
    ADMIN_APPOINT_MANAGE = "admin_appoint:manage"
    SECURITY_PANEL_READ = "security_panel:read"
    SECURITY_SETTINGS_MANAGE = "security_settings:manage"
    AUDIT_READ = "audit:read"
    EXPORT_INSTITUTE_DATA = "export:institute_data"
    PRIVACY_MANAGE_OWN = "privacy:manage_own"
    GUARDIAN_LINK_MANAGE = "guardian:link_manage"
    AUTOPAY_OWNER_MANAGE = "autopay:owner_manage"
    ATTENDANCE_VERIFY = "attendance:verify"


DEFAULT_ROLE_PERMISSIONS: dict[RoleCode, set[PermissionCode]] = {
    RoleCode.INSTITUTE_OWNER: set(PermissionCode),
    RoleCode.ADMINISTRATOR: {
        PermissionCode.INSTITUTE_READ,
        PermissionCode.COURSE_READ,
        PermissionCode.COURSE_MANAGE,
        PermissionCode.ENQUIRY_CREATE,
        PermissionCode.ENQUIRY_READ_ALL,
        PermissionCode.ENQUIRY_UPDATE,
        PermissionCode.ENQUIRY_ASSIGN,
        PermissionCode.FOLLOWUP_MANAGE,
        PermissionCode.DEMO_MANAGE,
        PermissionCode.ADMISSION_APPROVE,
        PermissionCode.STAFF_MANAGE,
        PermissionCode.EXPORT_INSTITUTE_DATA,
        PermissionCode.ATTENDANCE_VERIFY,
    },
    RoleCode.ADMISSION_STAFF: {
        PermissionCode.INSTITUTE_READ,
        PermissionCode.COURSE_READ,
        PermissionCode.ENQUIRY_CREATE,
        PermissionCode.ENQUIRY_READ_ASSIGNED,
        PermissionCode.ENQUIRY_UPDATE,
        PermissionCode.FOLLOWUP_MANAGE,
        PermissionCode.DEMO_MANAGE,
        PermissionCode.ATTENDANCE_VERIFY,
    },
    RoleCode.STUDENT: {
        PermissionCode.INSTITUTE_READ,
        PermissionCode.COURSE_READ,
        PermissionCode.ENQUIRY_CREATE,
        PermissionCode.ENQUIRY_READ_OWN,
        PermissionCode.DEMO_READ_OWN,
        PermissionCode.PRIVACY_MANAGE_OWN,
    },
    RoleCode.PARENT_GUARDIAN: {
        PermissionCode.INSTITUTE_READ,
        PermissionCode.COURSE_READ,
        PermissionCode.ENQUIRY_CREATE,
        PermissionCode.ENQUIRY_READ_OWN,
        PermissionCode.DEMO_READ_OWN,
        PermissionCode.PRIVACY_MANAGE_OWN,
        PermissionCode.GUARDIAN_LINK_MANAGE,
    },
}


OWNER_ONLY_PERMISSIONS: set[PermissionCode] = {
    PermissionCode.INSTITUTE_UPDATE,
    PermissionCode.ADMIN_APPOINT_MANAGE,
    PermissionCode.SECURITY_PANEL_READ,
    PermissionCode.SECURITY_SETTINGS_MANAGE,
    PermissionCode.AUDIT_READ,
    PermissionCode.AUTOPAY_OWNER_MANAGE,
}
