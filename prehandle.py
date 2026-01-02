from pathlib import Path
from typing import List
import re


def is_invalid_line(line: str) -> bool:
    """判断是否为无效行（指令行）"""
    stripped = line.strip()
    if not stripped:  # 空行不是无效行
        return False

    # 长度小于15且只有ASCII字符（指令行）
    if len(stripped) < 15 and stripped.isascii():
        return True

    # 长度>6但不以「开头的，可能是旁白或角色名+对话的合并行
    # 只删除那些明显是指令的（比如全是字母数字下划线的）
    if len(stripped) > 6 and not stripped.startswith("「"):
        # 如果包含中文，很可能是旁白，保留
        if any("\u4e00" <= c <= "\u9fff" for c in stripped):
            return False
        # 纯ASCII且长的，才是指令
        return True

    return False


def merge_character_dialogues(lines: List[str]) -> List[str]:
    """合并角色名与对话内容到同一行

    如果当前行不以「开头，且下一行以「开头，则合并为一行
    """
    merged_lines: List[str] = []
    i = 0

    while i < len(lines):
        current = lines[i]

        # 检查是否需要合并：当前行非空 且 不以「开头 且 下一行存在且以「开头
        if (
            current.strip()
            and not current.strip().startswith("「")
            and i + 1 < len(lines)
            and lines[i + 1].strip().startswith("「")
        ):
            # 合并
            merged_lines.append(current.strip() + lines[i + 1].strip())
            i += 2
        else:
            # 不合并，保留原行
            merged_lines.append(current)
            i += 1

    return merged_lines


def clean_text(content: str) -> str:
    """合并对话，然后清除无效行"""
    lines = content.split("\n")

    # 先合并角色名和对话
    merged_lines = lines

    # 再清除无效行
    cleaned_lines = []
    for line in merged_lines:
        if not is_invalid_line(line):
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def split_scenes(content: str) -> List[str]:
    """按两个或更多连续空行切割场景"""
    # 匹配2个或更多连续换行（即2+个空行）
    scenes = re.split(r"\n\s*\n\s*\n+", content)
    return [scene.strip() for scene in scenes if scene.strip()]


def contains_rumi(scene: str) -> bool:
    """判断场景是否包含完整匹配"路美"的行"""
    lines = scene.split("\n")
    return any(line.strip() == "路美" for line in lines)


def process_file(input_path: Path, output_path: Path) -> dict:
    """处理单个文件"""
    # 读取文件
    with open(input_path, "r", encoding="utf-16-le") as f:
        content = f.read()

    original_lines = len(content.split("\n"))

    # 清除无效行
    cleaned_content = clean_text(content)
    cleaned_lines = len(cleaned_content.split("\n"))
    removed_lines = original_lines - cleaned_lines

    # 切割场景
    scenes = split_scenes(cleaned_content)
    total_scenes = len(scenes)

    # 过滤包含路美的场景
    filtered_scenes = [scene for scene in scenes if contains_rumi(scene)]
    kept_scenes = len(filtered_scenes)

    # 重新组合（用3个空行分隔场景）
    output_content = "\n\n\n".join(filtered_scenes)

    # 写入输出文件
    if filtered_scenes.__len__() == 0:
        print(f"文件 {input_path} 无有效场景，不生成输出文件")
        return {}

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(output_content)

    return {
        "original_lines": original_lines,
        "removed_lines": removed_lines,
        "total_scenes": total_scenes,
        "kept_scenes": kept_scenes,
        "output_lines": len(output_content.split("\n")),
    }


def main() -> None:
    """主函数"""
    dataset_dir = Path("dataset")
    output_dir = Path("dataset2")

    if not dataset_dir.exists():
        print(f"错误: {dataset_dir} 目录不存在")
        return

    # 获取所有txt文件
    txt_files = list(dataset_dir.glob("**/*.txt"))

    if not txt_files:
        print(f"在 {dataset_dir} 中没有找到.txt文件")
        return

    print(f"找到 {len(txt_files)} 个.txt文件\n")
    print("=" * 80)

    total_stats = {
        "files_processed": 0,
        "total_original_lines": 0,
        "total_removed_lines": 0,
        "total_scenes": 0,
        "total_kept_scenes": 0,
    }

    for txt_file in txt_files:
        # 保持相对路径结构
        relative_path = txt_file.relative_to(dataset_dir)
        output_path = output_dir / relative_path

        print(f"\n处理文件: {relative_path}")
        print("-" * 80)

        try:
            stats = process_file(txt_file, output_path)

            print(f"原始行数: {stats['original_lines']}")
            print(f"删除无效行: {stats['removed_lines']}")
            print(f"总场景数: {stats['total_scenes']}")
            print(f"保留场景数: {stats['kept_scenes']} (包含'路美')")
            print(f"输出行数: {stats['output_lines']}")
            print(f"输出路径: {output_path}")

            # 更新总统计
            total_stats["files_processed"] += 1
            total_stats["total_original_lines"] += stats["original_lines"]
            total_stats["total_removed_lines"] += stats["removed_lines"]
            total_stats["total_scenes"] += stats["total_scenes"]
            total_stats["total_kept_scenes"] += stats["kept_scenes"]

        except Exception as e:
            print(f"错误: {e}")

    print("\n" + "=" * 80)
    print("总结:")
    print(f"处理文件数: {total_stats['files_processed']}")
    print(f"总原始行数: {total_stats['total_original_lines']}")
    print(f"总删除行数: {total_stats['total_removed_lines']}")
    print(f"总场景数: {total_stats['total_scenes']}")
    print(f"保留场景数: {total_stats['total_kept_scenes']}")
    print(
        f"保留率: {total_stats['total_kept_scenes']/total_stats['total_scenes']*100:.2f}%"
    )


if __name__ == "__main__":
    main()
