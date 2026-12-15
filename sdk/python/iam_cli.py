"""声明文件初始化、预览与同步工具。管理令牌仅从环境读取。"""

import argparse
import json
import os
import sys
from pathlib import Path

from iam_permission_sync import IamAdminClient, IamAdminError


def example_manifest(namespace="demo"):
    return {
        "version": 1,
        "permissions": [
            {
                "code": f"{namespace}.document.read",
                "resource_type": "document",
                "scope": "read",
                "description": "查看文档",
            }
        ],
        "resources": [
            {
                "code": f"{namespace}.documents",
                "name": "文档",
                "path": "/documents",
                "permission_code": f"{namespace}.document.read",
            }
        ],
        "role_templates": [
            {
                "key": "reader",
                "name": "文档阅读者",
                "grants": [
                    {"permission": f"{namespace}.document.read", "data_scope": "self"}
                ],
                "resources": [f"{namespace}.documents"],
            }
        ],
    }


def read_manifest(path):
    raw = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError:
            raise ValueError(
                "YAML support requires the cli extra, or use iam.json"
            ) from None
        value = yaml.safe_load(raw)
    else:
        value = json.loads(raw)
    if not isinstance(value, dict):
        raise TypeError("The manifest must be an object")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Initialize and synchronize an IAM application manifest"
    )
    parser.add_argument("command", choices=["init", "plan", "sync"])
    parser.add_argument("--file", default="iam.json")
    parser.add_argument("--namespace", default="demo")
    parser.add_argument(
        "--fingerprint", help="Fingerprint from a reviewed plan, required for sync"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            if not args.namespace.replace("_", "").replace("-", "").isalnum():
                raise ValueError("Use a single application namespace")
            # 独占创建避免覆盖已有项目声明。
            with Path(args.file).open("x", encoding="utf-8") as output:
                json.dump(
                    example_manifest(args.namespace),
                    output,
                    ensure_ascii=False,
                    indent=2,
                )
            print("Created " + args.file)
            return 0
        manifest = read_manifest(args.file)
        api_url = os.environ.get("IAM_API_URL", "")
        application_id = os.environ.get("IAM_APPLICATION_ID", "")
        token = os.environ.get("IAM_MANAGEMENT_TOKEN", "")
        if not all((api_url, application_id, token)):
            raise ValueError(
                "Set IAM_API_URL, IAM_APPLICATION_ID and IAM_MANAGEMENT_TOKEN"
            )
        client = IamAdminClient(api_url, application_id=application_id)
        endpoint = client.permissions_endpoint.removesuffix("permissions") + "manifest/"
        if args.command == "sync":
            if not args.fingerprint:
                raise ValueError(
                    "Review iam plan, then pass its --fingerprint to iam sync"
                )
            result = client._request(
                "POST",
                endpoint + "apply",
                token,
                {"manifest": manifest, "expected_fingerprint": args.fingerprint},
            )
        else:
            result = client._request("POST", endpoint + "plan", token, manifest)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("can_apply") else 1
    except (OSError, ValueError, TypeError, IamAdminError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
