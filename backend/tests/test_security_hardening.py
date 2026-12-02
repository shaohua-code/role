"""安全加固回归：服务端外呼目标校验（防 SSRF）与模型凭据引用白名单。

两者都是「低权限配置可让服务端把请求或密钥发到不该去的地方」的收口，这里用不联网的
最小输入覆盖拒绝与放行边界。
"""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services.backchannel_logout import BackchannelLogoutService
from app.services.model_channel import ChannelError, is_allowed_credential_env, resolve_credential


class BackchannelTargetTests(unittest.TestCase):
    """Back-Channel Logout 地址由应用管理员配置：非开发环境拒绝内网 / 环回 / 链路本地 / 保留目标。"""

    @patch("app.services.backchannel_logout.get_settings")
    def test_private_and_reserved_targets_rejected_outside_development(self, get_settings_mock) -> None:
        get_settings_mock.return_value = SimpleNamespace(app_env="production")
        for uri in (
            "https://127.0.0.1/logout",
            "https://[::1]/logout",
            "https://10.0.0.8/logout",
            "https://192.168.1.1/logout",
            "https://169.254.169.254/latest/meta-data",
            "https://100.64.0.1/logout",
        ):
            with self.subTest(uri=uri), self.assertRaises(ValueError):
                BackchannelLogoutService.assert_safe_target(uri)
        with self.assertRaises(ValueError):
            BackchannelLogoutService.assert_safe_target("https:///logout")

    @patch("app.services.backchannel_logout.get_settings")
    def test_development_allows_loopback_for_local_rp_debugging(self, get_settings_mock) -> None:
        get_settings_mock.return_value = SimpleNamespace(app_env="development")
        BackchannelLogoutService.assert_safe_target("https://127.0.0.1/logout")


class CredentialReferenceTests(unittest.TestCase):
    """凭据引用只能指向供应商密钥命名的环境变量，平台自身密钥一律拒绝。"""

    def test_only_provider_key_names_are_allowed(self) -> None:
        self.assertTrue(is_allowed_credential_env("DEEPSEEK_API_KEY"))
        self.assertTrue(is_allowed_credential_env("OPENAI_API_TOKEN"))
        # 多段下划线的供应商命名同样放行（如火山方舟、月之暗面等复合前缀）。
        self.assertTrue(is_allowed_credential_env("MOONSHOT_KIMI_API_KEY"))
        self.assertTrue(is_allowed_credential_env("VOLCENGINE_ARK_API_TOKEN"))
        for name in (
            "JWT_SECRET",
            "DATABASE_URL",
            "MODEL_USAGE_API_KEY",
            "BOOTSTRAP_ADMIN_PASSWORD",
            "SMTP_PASSWORD",
            "DEEPSEEK_API_KEY_EXTRA",
            "_API_KEY",
        ):
            with self.subTest(name=name):
                self.assertFalse(is_allowed_credential_env(name), name)

    def test_resolve_rejects_platform_secret_even_when_present(self) -> None:
        # 即便变量真实存在，解析也在读取环境变量之前拒绝，不给出「是否存在」的信号。
        with patch.dict(os.environ, {"JWT_SECRET": "should-never-leak", "MODEL_USAGE_API_KEY": "k" * 32}):
            for ref in ("secret://env/JWT_SECRET", "secret://env/MODEL_USAGE_API_KEY"):
                with self.subTest(ref=ref), self.assertRaises(ChannelError):
                    resolve_credential(ref)
            # 白名单内的供应商密钥照常解析。
            with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "provider-key"}):
                self.assertEqual(resolve_credential("secret://env/DEEPSEEK_API_KEY"), "provider-key")


if __name__ == "__main__":
    unittest.main()
