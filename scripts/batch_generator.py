#!/usr/bin/env python3
"""
Kam Style Skill 批次生成器
输入话题列表，批量输出卡姆风格段子
"""

import subprocess
import argparse
import os
from datetime import datetime
from pathlib import Path

# 输出目录
OUTPUT_DIR = Path(__file__).parent.parent / "batch_outputs"

# Claude命令
CLAUDE_CMD = "claude"


def generate_joke(topic: str) -> tuple:
    """生成单个段子"""
    print(f"  正在生成: {topic}...", end=" ", flush=True)

    prompt = f'请用卡姆风格写一个关于"{topic}"的脱口秀段子，500字以上，附带详细表演指导'

    try:
        result = subprocess.run(
            [CLAUDE_CMD, prompt],
            capture_output=True,
            text=True,
            timeout=180,
            shell=True,
        )

        output = result.stdout if result.stdout else result.stderr
        print("✓ 完成")
        return (True, output)

    except subprocess.TimeoutExpired:
        print("✗ 超时")
        return (False, "生成超时")
    except Exception as e:
        print(f"✗ 错误: {e}")
        return (False, str(e))


def save_joke(topic: str, content: str, output_dir: Path):
    """保存段子到文件"""
    # 清理文件名
    safe_topic = topic.replace("/", "-").replace("\\", "-").replace(":", "-")
    safe_topic = safe_topic.replace("*", "-").replace("?", "-").replace('"', "-")
    safe_topic = safe_topic.replace("<", "-").replace(">", "-").replace("|", "-")

    filename = f"{safe_topic}.md"
    filepath = output_dir / filename

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# 卡姆风格脱口秀: {topic}\n\n")
        f.write(f"**生成时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")
        f.write(content)

    return filepath


def process_topics_file(topics_file: str, output_dir: Path) -> dict:
    """从文件读取话题列表并处理"""
    with open(topics_file, "r", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    return process_topics_list(topics, output_dir)


def process_topics_list(topics: list, output_dir: Path) -> dict:
    """处理话题列表"""
    os.makedirs(output_dir, exist_ok=True)

    print(f"\n{'='*60}")
    print("Kam Style Skill 批次生成器")
    print(f"{'='*60}")
    print(f"话题数量: {len(topics)}")
    print(f"输出目录: {output_dir}")
    print(f"{'='*60}\n")

    results = []
    start_time = datetime.now()

    for i, topic in enumerate(topics, 1):
        print(f"[{i}/{len(topics)}] ", end="")
        success, content = generate_joke(topic)
        results.append({"topic": topic, "success": success})
        if success:
            filepath = save_joke(topic, content, output_dir)
            print(f"    -> 已保存: {filepath.name}")

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # 统计
    success_count = sum(1 for r in results if r["success"])
    fail_count = len(results) - success_count

    print(f"\n{'='*60}")
    print(f"批次生成完成！")
    print(f"成功: {success_count}/{len(results)}")
    print(f"失败: {fail_count}/{len(results)}")
    print(f"总耗时: {duration:.1f}秒")
    print(f"输出目录: {output_dir}")
    print(f"{'='*60}")

    return {
        "total": len(results),
        "success": success_count,
        "failed": fail_count,
        "duration": duration,
        "output_dir": str(output_dir),
    }


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="Kam Style Skill 批次生成器")
    parser.add_argument("--topics", "-t", nargs="+", help="话题列表（空格分隔）")
    parser.add_argument("--file", "-f", help="包含话题列表的文件路径")
    parser.add_argument("--output", "-o", help="输出目录路径")
    args = parser.parse_args()

    # 设置输出目录
    output_dir = Path(args.output) if args.output else OUTPUT_DIR

    if args.file:
        # 从文件读取
        process_topics_file(args.file, output_dir)
    elif args.topics:
        # 从命令行参数
        process_topics_list(args.topics, output_dir)
    else:
        # 交互模式
        print("请输入话题（输入 q 退出）:")
        topics = []
        while True:
            topic = input("话题: ").strip()
            if topic.lower() == "q":
                break
            if topic:
                topics.append(topic)

        if topics:
            process_topics_list(topics, output_dir)


if __name__ == "__main__":
    main()
