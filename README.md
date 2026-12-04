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

## 补测与代际签归

折线被初判误成裂口时，助教只对指定格发起补测，不必重交整件：

- `POST /field-copies/{id}/rechecks`（operator；`supplements`、`retests`、`recheck` 等别名同效）提交 `{cells:[{cell_no, angle_deg, gap_mm, edge_offset_mm, continuity, version}]}`，`version` 是查件接口 `GET /field-copies/{id}` 中该格当前读数版本。也接受 `Idempotency-Key` 头、`idempotency_key` 体字段或 `?idempotency_key=` 做超时重试去重，重试返回同一补测单（200，`replayed:true`）。
- 服务端在板行锁与格行锁内逐格比对版本：两人改不同格会先后都收下；任一格的原读数版本已被更新，整份补测 409 退回且不落任何数据。同一格并发提交只有一份成功。
- 收下补测即把复制件 `generation` 加一、更新被补测格读数与版本、作废旧现场见证（原件留 `witness_history`），并登记新一代 `copy_judgments` 与重判任务。重判仍沿用初判那 135 个标注样本的指纹批次，对整件所有格重判并替换诊断；出现 `crack` 或置信度/留出准确率不足时状态回到 `hold`，暂缓签归。
- 旧代际晚算完的任务只把对应判记为 `stale`，不覆盖现行读数与诊断；签归接口额外校验见证代际、当前判读已落 `inspect`，并按现行版对重新验印——原图或参考图版次已换即 409 停签。已 `signed` 的复制件不再接受补测（409）。
- `GET /field-copies/{id}` 现返回 `cells`（含 `version`）、`rechecks`（每单含提交格版本对照与 `judgment`）、`judgments`（各代判读）、`witness` 与 `witness_history`；`GET /field-copies/{id}/rechecks/{rid}` 还带任务结果里的整件逐格判读，补测与判读可直接对上。
