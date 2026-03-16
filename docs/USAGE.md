# 使用手册

## 1. 快速开始

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
optimizer-lab --input examples/input.txt --output examples/output.txt
```

## 2. 输出说明

程序会输出一段 JSON 指标：

- `total_input`：原始输入条数
- `total_unique`：去重后条数
- `total_output`：输出条数
- `cache_hits`：缓存命中次数
- `retries`：重试总次数
- `failures`：最终失败次数
- `duration_s`：总耗时

## 3. 调参建议模板

### 场景 A：吞吐不足
- `max_workers`: +2 到 +4 增量试验
- `batch_size`: 20 → 50 → 100 梯度试验
- `rate_limit_qps`: 确保不小于目标吞吐

### 场景 B：失败率高
- `retry_times`: 2 → 4
- `retry_backoff`: 0.05 → 0.1
- `rate_limit_qps`: 下调 20% 观察稳定性

### 场景 C：成本/资源压力大
- 先降 `max_workers`
- 再降 `batch_size`
- 根据重复率决定是否 `--no-cache`

## 4. 常见问题

1. **为什么输出条数比输入少？**
   因为默认开启了去重，重复输入只处理一次。

2. **为什么有 `<FALLBACK>`？**
   任务重试后仍失败，且降级开关开启。

3. **如何强制失败立刻抛错？**
   使用 `--no-fallback`。
