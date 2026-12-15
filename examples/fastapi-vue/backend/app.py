"""从已登记应用接入 IAM 的最小业务服务，本地示例使用内存会话。"""

import os
import sqlite3
from fastapi import Depends, FastAPI

from iam_fastapi_auth import InMemorySessionStore
from iam_platform import IAM
from iam_authorization import compile_postgres_data_scope

app = FastAPI()
iam = IAM.from_env(session_store=InMemorySessionStore(), permission_map={
    "document.read": os.environ.get("IAM_PERMISSION_NAMESPACE", "demo") + ".document.read",
})
iam.init_app(app)


@app.get("/documents")
def list_documents(context=Depends(iam.require("document.read"))):
    # 最小示例每次重建临时数据，不修改 IAM 数据库。
    user = context.user
    predicate = compile_postgres_data_scope(
        context.decision.data_scope, tenant_id=user.tenant_id, subject_id=user.subject_id,
        columns={"tenant_id": "tenant_id", "owner_user_id": "owner_user_id"},
    )
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE documents(id TEXT, title TEXT, tenant_id TEXT, owner_user_id TEXT)")
        db.executemany("INSERT INTO documents VALUES(?,?,?,?)", [
            ("1", "我的文档", user.tenant_id, user.subject_id),
            ("2", "同租户其他人的文档", user.tenant_id, "other-user"),
            ("3", "其他租户的文档", "other-tenant", user.subject_id),
        ])
        # 示例模板使用 self，生成的命名参数条件可直接在 SQLite 中执行。
        rows = db.execute("SELECT id, title FROM documents WHERE " + predicate.sql, predicate.parameters).fetchall()
    return {"documents": [{"id": row[0], "title": row[1]} for row in rows]}
