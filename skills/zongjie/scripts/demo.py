#!/usr/bin/env python3
"""Run a deterministic local demo without reading a user's files or calling a model."""

import argparse
import sys


def build_parser():
    parser = argparse.ArgumentParser(
        description="Show the zongjie evidence-review workflow with fictional material"
    )
    parser.add_argument(
        "--confirmed",
        action="store_true",
        help="show the compact report after the fictional evidence map is confirmed",
    )
    return parser


def render_evidence_map():
    return """EVIDENCE_REVIEW_REQUIRED

## 体验范围
- 输入：完全虚构的工程工作记录
- 模式：本地演示，不读取文件，不联网，不调用模型

## 已完成的工作痕迹

| 来源 | 可核对内容 |
| --- | --- |
| `event:a1b2c3d` | 重构导出接口队列，拆分同步阻塞逻辑为异步任务 |
| `doc:notes/review.md` | 评审决定暂缓 PDF 渲染，优先保障 CSV 导出稳定性 |
| `event:e4f5g6h` | 补齐超时重试和 12 个边界单元测试 |

## 尚未证明的结果与待确认项

| 项目 | 状态 |
| --- | --- |
| 导出速度提升了好几倍 | 待确认，缺少压测基线 |
| 线上客诉减少 | 待确认，缺少监控或业务数据 |

演示停在这里，模拟用户检查证据地图后再继续生成总结。
"""


def render_report():
    return """# 本周工作总结

## 已完成

- 完成了导出接口队列重构，将同步阻塞逻辑拆分为异步任务。
- 根据评审决定暂缓 PDF 渲染，优先保障 CSV 导出稳定性。
- 补齐超时重试和 12 个边界单元测试。

## 仍需确认

- 导出速度的变化缺少压测基线，暂不写成性能提升结论。
- 线上客诉变化缺少监控数据，暂不判断业务效果。

## 下一步

- 补充压测环境、样本量和前后对比结果。
- 拉取客诉监控数据，再决定是否把相关结果写入正式复盘。
"""


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    print(render_report() if args.confirmed else render_evidence_map(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
