# Optimizer Lab

一个可调参的“优化流水线”示例项目，用来快速验证常见性能优化手段，参考了很多成熟项目中的通用思路（如批处理、并发池、缓存、重试、限流与降级）。

## 功能清单（本次继续优化新增）

- **批处理（Batch）**：控制每批任务量，降低调度开销。
- **并发执行（ThreadPool）**：通过 `max_workers` 提升吞吐。
- **去重（Dedupe）**：避免重复输入浪费资源。
- **缓存（Cache）**：对重复请求复用结果。
- **限流（Rate Limit）**：使用 QPS 保护下游服务。
- **重试 + 退避（Retry + Backoff）**：提升瞬时失败场景成功率。
- **降级（Fallback）**：失败返回默认值，保证流程不中断。
- **指标统计（Metrics）**：输出命中率、重试次数、耗时等。

---

## 安装与运行

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

准备输入文件：

```txt
hello
world
hello
bad #FAIL
```

执行：

```bash
optimizer-lab --input examples/input.txt --output examples/output.txt
```

你将看到一份 JSON 指标输出，并在输出文件中获得处理结果。

---

## 我要怎么调（调参指南）

> 建议一次只改 1~2 个参数，跑固定数据集，比较指标再继续。

### 1) 吞吐太低

优先尝试：

- 增大 `--max-workers`（例如 4 → 8）
- 适度增大 `--batch-size`（例如 20 → 50）
- 确认 `--rate-limit-qps` 不是瓶颈

命令示例：

```bash
optimizer-lab --input examples/input.txt --output examples/output.txt \
  --max-workers 8 --batch-size 50 --rate-limit-qps 100
```

### 2) 下游容易报错 / 网络抖动

优先尝试：

- 增大 `--retry-times`（2 → 3/4）
- 增大 `--retry-backoff`（0.05 → 0.1）
- 保持 `fallback` 打开（默认开启）

命令示例：

```bash
optimizer-lab --input examples/input.txt --output examples/output.txt \
  --retry-times 4 --retry-backoff 0.1
```

### 3) 资源占用过高（CPU/内存）

优先尝试：

- 减小 `--max-workers`
- 减小 `--batch-size`
- 若输入重复少，可关闭缓存：`--no-cache`

### 4) 结果一致性要求高（不要自动降级）

- 打开严格模式：`--no-fallback`
- 一旦失败会抛错，不会返回 `<FALLBACK>`

---

## CLI 参数总览

- `--input`：输入文件（`.txt` 或 `.jsonl`）
- `--output`：输出文件路径
- `--batch-size`：批大小（默认 20）
- `--max-workers`：并发线程数（默认 4）
- `--retry-times`：重试次数（默认 2）
- `--retry-backoff`：重试退避秒数（默认 0.05）
- `--rate-limit-qps`：限流 QPS（默认 40）
- `--no-cache`：关闭缓存
- `--no-dedupe`：关闭输入去重
- `--no-fallback`：关闭降级，失败直接抛错

---

## 使用手册（推荐流程）

1. **基线测试**：用默认参数跑一次，记录 `duration_s`、`failures`、`retries`。
2. **目标导向调参**：
   - 追求吞吐：先调 `max_workers/batch_size`。
   - 追求稳定：先调 `retry/backoff/rate_limit`。
3. **观察指标变化**：
   - `cache_hits` 高说明缓存策略有效。
   - `retries`/`failures` 高说明下游不稳定或限流偏低。
4. **固定配置并沉淀**：将最优参数写入你的部署脚本或配置中心。

---

## 示例：JSONL 输入

`examples/input.jsonl`:

```json
{"text": "hello"}
{"text": "hello"}
{"text": "world"}
{"text": "bad #FAIL"}
```

运行：

```bash
optimizer-lab --input examples/input.jsonl --output examples/output.txt
```
