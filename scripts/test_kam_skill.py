#!/usr/bin/env python3
"""
Kam Style Skill 测试脚本
自动跑多个话题，验证skill输出质量
"""

import subprocess
import json
import os
from datetime import datetime
from pathlib import Path

# 测试话题列表
TEST_TOPICS = [
    "AI替代工作",
    "打工人加班",
    "相亲吐槽",
    "直播带货",
    "社恐日常",
    "职场PUA",
    "租房踩坑",
    "减肥失败",
]

# 输出目录
OUTPUT_DIR = Path(__file__).parent.parent / "test_outputs"

# Claude命令
CLAUDE_CMD = "claude"


def run_test(topic: str) -> dict:
    """运行单个测试"""
    print(f"\n{'='*50}")
    print(f"测试话题: {topic}")
    print(f"{'='*50}")

    prompt = f'请用卡姆风格写一个关于"{topic}"的脱口秀段子，500字以上，附带详细表演指导'

    try:
        result = subprocess.run(
            [CLAUDE_CMD, prompt],
            capture_output=True,
            text=True,
            timeout=120,
            shell=True,
        )

        output = result.stdout if result.stdout else result.stderr

        # 基础质量检查
        checks = {
            "has_content": len(output) > 500,
            "has_performance_guide": "表演指导" in output or "情绪" in output,
            "has_kam_style": any(word in output for word in ["一顿暴", "太不像话了", "Banjitino"]),
        }

        passed = sum(checks.values())
        total = len(checks)

        return {
            "topic": topic,
            "success": result.returncode == 0,
            "output_length": len(output),
            "checks": checks,
            "passed_ratio": f"{passed}/{total}",
            "output_preview": output[:200] if output else "",
        }

    except subprocess.TimeoutExpired:
        return {
            "topic": topic,
            "success": False,
            "error": "超时",
        }
    except Exception as e:
        return {
            "topic": topic,
            "success": False,
            "error": str(e),
        }


def main():
    """主入口"""
    OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = OUTPUT_DIR / f"test_report_{timestamp}.md"

    print(f"\n{'='*60}")
    print("Kam Style Skill 自动化测试")
    print(f"{'='*60}")
    print(f"测试话题数: {len(TEST_TOPICS)}")
    print(f"输出目录: {OUTPUT_DIR}")
    print(f"{'='*60}\n")

    results = []
    start_time = datetime.now()

    for i, topic in enumerate(TEST_TOPICS, 1):
        print(f"[{i}/{len(TEST_TOPICS)}] ", end="", flush=True)
        result = run_test(topic)
        results.append(result)
        print(f"结果: {'✓ 通过' if result['success'] else '✗ 失败'}")

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 生成报告
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(f"# Kam Style Skill 测试报告\n\n")
        f.write(f"**测试时间:** {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**测试话题数:** {len(TEST_TOPICS)}\n\n")
        f.write(f"**总耗时:** {duration:.1f}秒\n\n")
        f.write("---\n\n")
        f.write("## 测试结果\n\n")
        f.write("| 话题 | 状态 | 输出长度 | 质量检查 | 预览 |\n")
        f.write("|------|------|----------|----------|------|\n")

        for r in results:
            status = "✓ 通过" if r["success"] else "✗ 失败"
            output_len = r.get("output_length", "-")
            checks = r.get("passed_ratio", "-")
            preview = r.get("output_preview", "")[:50].replace("|", "\\|").replace("\n", " ")
            f.write(f"| {r['topic']} | {status} | {output_len} | {checks} | {preview}... |\n")

        f.write(f"\n---\n\n")
        f.write("## 质量检查说明\n\n")
        f.write("- `has_content`: 输出长度是否超过500字\n")
        f.write("- `has_performance_guide`: 是否包含表演指导\n")
        f.write("- `has_kam_style`: 是否包含卡姆风格词汇\n")

    print(f"\n{'='*60}")
    print(f"测试完成！")
    print(f"成功: {sum(1 for r in results if r['success'])}/{len(results)}")
    print(f"报告已保存: {report_file}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
