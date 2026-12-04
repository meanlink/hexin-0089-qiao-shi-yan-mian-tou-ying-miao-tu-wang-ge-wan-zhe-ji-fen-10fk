# 跷石 · 岩面投影描图网格弯折记分

桉溪景观绘制课使用桌面灰岩投影板练网格复制。描线在台面转折处会弯，助教以前看到弯线就记成网格断裂；更新原图后仍有拿旧参考版登记实物的情况。本后端学习模拟格线的相似度，区分正常折线和真裂口，再校对现场复制件的版对印记。岩面、图版和几何数据均为离线模拟。

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18518/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关、直连 API 和数据库端口是 18518、19518、18018，接口契约在 `/openapi.json`。Nginx、FastAPI、worker、PostgreSQL 和 Redis 均有探活。JWT、端口、数据库密码和 seed 开关在 `.env`。

| 角色 | 演示密码 | 操作 |
|---|---|---|
| operator | `operator-hexin-demo` | 按当前原图和参考图登记网格，记录现场印记 |
| admin | `admin-hexin-demo` | 更换配对图版并独立签归复制件 |
| viewer | `viewer-hexin-demo` | 查投影板、格线诊断、旧版见证和新回执 |

## 网格记录

1. 09:00，查看带 25 格的 `BOARD-STONE`，原图 `SRC-ROCK-1`、参考图 `REF-ROCK-1` 配套。
2. 09:10，看到 2、11、21 三格。第 11 格故意做折线，第 21 格留了断口供分类。
3. 后台对照 135 个模拟标注。折线保留，裂口停用，填错参考版的登记也被拒。
4. 09:25，另一张完整的 1 版复制件通过现场印记见证。管理员随后切换成配对版 2，旧印记不能签归。
5. 09:40，当前 2 版复制件完成现场见证，另一位管理员绑定回执 `RETURN-089-B`。

NCA 对角度、折口宽、边线偏移和连续度学习二维邻域度量，随后以距离加权五近邻推断正常、折线或裂口。结果记录留出平衡准确率、训练样本指纹和每格嵌入。投影板的物理复制件在见证和签归时都重新查当前版对。`/boards/{code}` 管版次，`/field-copies` 提供登记、见证、归还。四组数据库迁移定义投影板、图版、格线和签归。可用 `backend/requirements.txt`、`uvicorn main:app`、`python -m core.queue_worker` 进行本地开发。许可证见 `LICENSE`。
