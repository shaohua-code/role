"""应用声明文件，只接受业务目录与新角色模板。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ManifestEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ManifestPermission(ManifestEntry):
    code: str = Field(min_length=3, max_length=180, pattern=r"^[a-z0-9][a-z0-9._-]+$")
    resource_type: str = Field(min_length=1, max_length=100)
    scope: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)


class ManifestResource(ManifestEntry):
    code: str = Field(min_length=3, max_length=180)
    name: str = Field(min_length=1, max_length=160)
    resource_type: Literal["menu", "button"] = "menu"
    parent_code: str | None = None
    permission_code: str | None = None
    path: str | None = Field(default=None, max_length=300, pattern=r"^/[^?#]*$")
    icon: str | None = Field(default=None, max_length=120)
    sort: int = 0


class ManifestGrant(ManifestEntry):
    permission: str
    data_scope: Literal["self", "tenant", "organization", "organization_tree"] = "self"


class ManifestRole(ManifestEntry):
    key: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9][a-z0-9._-]*$")
    name: str = Field(min_length=1, max_length=120)
    grants: list[ManifestGrant] = Field(default_factory=list, max_length=256)
    resources: list[str] = Field(default_factory=list, max_length=512)


class ApplicationManifest(ManifestEntry):
    version: Literal[1] = 1
    permissions: list[ManifestPermission] = Field(default_factory=list, max_length=256)
    resources: list[ManifestResource] = Field(default_factory=list, max_length=512)
    role_templates: list[ManifestRole] = Field(default_factory=list, max_length=32)

    @model_validator(mode="after")
    def validate_links(self):
        for entries, field in (
            (self.permissions, "code"),
            (self.resources, "code"),
            (self.role_templates, "key"),
        ):
            values = [getattr(entry, field) for entry in entries]
            if len(values) != len(set(values)):
                raise ValueError(f"声明文件包含重复的 {field}")
        permissions = {entry.code for entry in self.permissions}
        resources = {entry.code: entry for entry in self.resources}
        for node in self.resources:
            if node.path and (node.path.startswith("//") or "\\" in node.path):
                raise ValueError("资源路径必须是本应用内的相对路由")
            if node.permission_code and node.permission_code not in permissions:
                raise ValueError("资源关联权限必须在同一声明文件中定义")
            if node.resource_type == "button" and not node.parent_code:
                raise ValueError("按钮必须挂在菜单下")
            seen = {node.code}
            parent = node.parent_code
            while parent:
                if (
                    parent in seen
                    or parent not in resources
                    or resources[parent].resource_type != "menu"
                ):
                    raise ValueError("资源树存在环形、缺失父级或非菜单父级")
                seen.add(parent)
                parent = resources[parent].parent_code
        for role in self.role_templates:
            if len(role.resources) != len(set(role.resources)) or len(
                role.grants
            ) != len({g.permission for g in role.grants}):
                raise ValueError("角色模板包含重复授权")
            if any(g.permission not in permissions for g in role.grants) or any(
                code not in resources for code in role.resources
            ):
                raise ValueError("角色模板只能引用同一声明文件的权限与资源")
            if role.key in {
                "platform.admin",
                "tenant.admin",
                "apps.admin",
                "app.admin",
                "app.member",
            }:
                raise ValueError("声明文件不能创建或覆盖平台预置角色")
        return self


class ManifestApply(ManifestEntry):
    manifest: ApplicationManifest
    expected_fingerprint: str = Field(min_length=64, max_length=64)
