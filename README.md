# 呼叫中心服务知识检索

给多语种客服质检员复核双语召回、公告有效性与逐句证据。随包数据为模拟业务记录，可用不同场景对照候选与规则判定。

## 启动与复核

```sh
docker compose up -d --build --wait
```

打开 <http://localhost:18206>，选择业务场景并执行。可按左侧模块还原候选，点击条目查看判定依据，或下载 CSV。数据字段与算法见 [规格](docs/SPEC.md)，测试覆盖见 [边界登记](docs/DEPTH.md)。

```sh
docker compose exec -T app python -m relayaccess.cli scenarios
docker compose exec -T app python -m relayaccess.cli replay baseline
docker compose exec -T app python -m relayaccess.cli replay exception --format csv
docker compose exec -T app python -m pytest -q
docker compose down --remove-orphans
```

`GET /api/scenarios` 列出场景，`GET /api/replay/{id}` 返回各阶段结果与摘要校验值，`GET /api/evidence/{id}` 导出证据，`/docs` 提供接口说明。工作台只读取本地业务数据，回放不改写源记录。

## 来电追问工作台

打开 <http://localhost:18206/follow-up>，为证据不足的来电选择单次追问。`GET /api/follow-up/{id}` 返回首选追问、两侧答复覆盖与候选状态；`POST /api/follow-up/{id}/answer` 登记客户答有/答无并重算，答复后给获准原话，证据不足则转人工。越权公告与来电之后发布的公告都不会进入选题。
