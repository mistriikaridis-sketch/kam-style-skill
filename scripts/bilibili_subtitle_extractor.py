#!/usr/bin/env python3
"""
B站视频字幕提取工具
输入B站视频URL，自动提取字幕并保存为Markdown文件
"""

import requests
import re
import os
import json
import sys
import argparse
from urllib.parse import urlparse
from datetime import datetime

# 配置
COOKIES = {
    "SESSDATA": "5901e191%2C1792721185%2Cba012%2A42CjB32Er_1quFYn8LZgnV-zgmwEVztunIxQ2mCvaTqyFyT7NjD0TgBqpagPdhlz5dP18SVnphTWhLb0lLSmJod3ZoLXA5VzJvcHVfVGN6LVR2NmsyUVJPMnlFWHM5U1Z0OHEyZlRsSWF2REVELVpfd01tbFRJVHVzakNHbkhDQ2xsckxVeWZkVjFRIIEC",
    "bili_jct": "8d44b39381ff68cb9187d5043685b69e",
    "DedeUserID": "406773292",
    "buvid3": "F028719A-FCE9-C3E5-D487-DA5F53945D4246833infoc",
    "bili_ticket": "eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3Nzc0MjgzODQsImlhdCI6MTc3NzE2OTEyNCwicGx0IjotMX0.dfmn7Op597cSNqLHoGlraAA7RTud-UhJUu0ZC44Bjf8",
    "lang": "zh-Hans",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.bilibili.com",
    "Origin": "https://www.bilibili.com",
}

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "付航字幕")


def extract_bvid(url: str) -> str:
    """从URL中提取BV号"""
    # 匹配 BV1xx411c7mD 格式
    bv_match = re.search(r'BV[a-zA-Z0-9]{10}', url)
    if bv_match:
        return bv_match.group()

    # 匹配 av12345678 格式
    av_match = re.search(r'av(\d+)', url, re.IGNORECASE)
    if av_match:
        return f"av{av_match.group(1)}"

    raise ValueError(f"无法从URL中提取视频ID: {url}")


def get_video_info(bvid: str) -> dict:
    """获取视频信息"""
    api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"

    response = requests.get(api_url, headers=HEADERS, cookies=COOKIES, timeout=10)
    response.raise_for_status()

    data = response.json()
    if data["code"] != 0:
        raise Exception(f"API返回错误: {data.get('message', '未知错误')}")

    return data["data"]


def get_subtitle_list(cid: int, bvid: str) -> list:
    """获取字幕列表"""
    api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"

    # 获取字幕列表的接口
    subtitle_api = f"https://api.bilibili.com/x/player/v2?bvid={bvid}&cid={cid}"

    response = requests.get(subtitle_api, headers=HEADERS, cookies=COOKIES, timeout=10)
    response.raise_for_status()

    data = response.json()
    if data["code"] != 0:
        return []

    subtitle_info = data.get("data", {}).get("subtitle", {})
    return subtitle_info.get("subtitles", [])


def download_subtitle(subtitle_url: str) -> dict:
    """下载字幕内容"""
    response = requests.get(subtitle_url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return response.json()


def format_timestamp(seconds: float) -> str:
    """将秒数转换为 MM:SS 格式"""
    total_seconds = int(seconds)
    minutes = total_seconds // 60
    secs = total_seconds % 60
    return f"{minutes:02d}:{secs:02d}"


def save_subtitle(subtitle_data: list, video_title: str, bvid: str, lang_code: str):
    """保存字幕到Markdown文件，格式化为适合AI阅读"""
    # 清理文件名
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', video_title)
    safe_title = safe_title[:100]  # 限制长度

    # 输出为.md文件
    filename = f"{safe_title}_{bvid}_{lang_code}.md"
    filepath = os.path.join(OUTPUT_DIR, filename)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"# {video_title}\n\n")
        f.write(f"**BV号:** {bvid}\n")
        f.write(f"**语言:** {lang_code}\n")
        f.write(f"**提取时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("---\n\n")

        # 提取字幕文本，只保留内容，不含时间戳和序号
        for item in subtitle_data:
            if isinstance(item, dict):
                content = item.get("content", "")
                if content:
                    # 清理内容中的HTML标签
                    content = re.sub(r'<[^>]+>', '', content)
                    f.write(content + "\n\n")

    return filepath


def extract_subtitles_from_url(url: str):
    """从URL提取字幕主流程"""
    print(f"\n解析URL: {url}")

    # 提取BV号
    bvid = extract_bvid(url)
    print(f"获取到BV号: {bvid}")

    # 获取视频信息
    print("获取视频信息...")
    video_info = get_video_info(bvid)
    video_title = video_info.get("title", "未知标题")
    cid = video_info.get("cid")
    print(f"视频标题: {video_title}")
    print(f"视频时长: {video_info.get('duration', 0)} 秒")

    if not cid:
        raise Exception("无法获取视频CID")

    # 获取字幕列表
    print("获取字幕列表...")
    subtitle_list = get_subtitle_list(cid, bvid)

    if not subtitle_list:
        print("没有找到字幕或字幕不可用")
        return None

    print(f"找到 {len(subtitle_list)} 个字幕")

    saved_files = []
    for sub in subtitle_list:
        lang_code = sub.get("lan", "unk")
        lang_doc = sub.get("lan_doc", "未知语言")
        subtitle_url = sub.get("subtitle_url", "")

        if not subtitle_url:
            print(f"  [{lang_doc}] 无字幕URL，跳过")
            continue

        # 补全URL
        if not subtitle_url.startswith("http"):
            subtitle_url = "https:" + subtitle_url

        print(f"  下载字幕: {lang_doc}...")

        try:
            subtitle_data = download_subtitle(subtitle_url)
            body = subtitle_data.get("body", [])

            if body:
                filepath = save_subtitle(body, video_title, bvid, lang_code)
                print(f"    已保存: {filepath}")
                saved_files.append(filepath)
            else:
                print(f"    字幕内容为空")

        except Exception as e:
            print(f"    下载失败: {e}")

    return saved_files


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="B站视频字幕提取工具")
    parser.add_argument("--url", "-u", help="单个B站视频URL")
    parser.add_argument("--urls", "-f", help="包含多行URL的文件路径")
    args = parser.parse_args()

    urls = []

    if args.url:
        urls = [args.url]
    elif args.urls:
        with open(args.urls, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    else:
        # 交互模式
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        print("=" * 50)
        print("B站视频字幕提取工具")
        print("=" * 50)

        while True:
            url = input("\n请输入B站视频URL (输入 q 退出): ").strip()

            if url.lower() == 'q':
                print("再见!")
                break

            if not url:
                continue

            try:
                result = extract_subtitles_from_url(url)
                if result:
                    print(f"\n成功提取 {len(result)} 个字幕文件!")
                else:
                    print("\n未能提取到字幕")

            except Exception as e:
                print(f"\n错误: {e}")
        return

    # 批量处理模式
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("=" * 50)
    print(f"B站视频字幕提取工具 - 批量模式")
    print(f"输出目录: {OUTPUT_DIR}")
    print("=" * 50)

    success_count = 0
    fail_count = 0

    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] 处理中...")
        try:
            result = extract_subtitles_from_url(url)
            if result:
                print(f"  成功提取 {len(result)} 个字幕文件!")
                success_count += 1
            else:
                print(f"  未能提取到字幕")
                fail_count += 1
        except Exception as e:
            print(f"  错误: {e}")
            fail_count += 1

    print("\n" + "=" * 50)
    print(f"批量处理完成！成功: {success_count}, 失败: {fail_count}")
    print("=" * 50)


if __name__ == "__main__":
    main()
