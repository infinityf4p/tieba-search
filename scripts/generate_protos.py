"""用 _proto/ 里的 .proto 生成 Python 代码。

用法：
    uv run python scripts/generate_protos.py          重新生成
    uv run python scripts/generate_protos.py --check  只检查已提交的代码是不是最新的

protoc 来自开发依赖 grpcio-tools。升级它以后，生成的代码会要求更新的 protobuf
运行库，要同步改 pyproject.toml 里 protobuf 的版本下限。
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import grpc_tools
from grpc_tools import protoc

SRC = Path(__file__).resolve().parent.parent / "src"
PROTO_DIR = SRC / "tieba_search" / "_proto"
SUFFIXES = ("_pb2.py", "_pb2.pyi")


def generate(output: Path) -> None:
    sources = sorted(path.relative_to(SRC).as_posix() for path in PROTO_DIR.glob("*.proto"))
    code = protoc.main(
        [
            "protoc",
            f"-I{SRC}",
            f"-I{Path(grpc_tools.__file__).parent / '_proto'}",
            f"--python_out={output}",
            f"--pyi_out={output}",
            *sources,
        ]
    )
    if code != 0:
        raise SystemExit(f"protoc 失败，退出码 {code}")


def generated_files(root: Path) -> dict[str, str]:
    directory = root / PROTO_DIR.relative_to(SRC)
    return {path.name: path.read_text(encoding="utf-8") for path in directory.iterdir() if path.name.endswith(SUFFIXES)}


def main() -> int:
    check = "--check" in sys.argv[1:]
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary)
        generate(output)
        fresh = generated_files(output)
        current = generated_files(SRC)
        if check:
            stale = sorted(name for name in fresh.keys() | current.keys() if fresh.get(name) != current.get(name))
            if stale:
                print("需要重新生成：" + "、".join(stale), file=sys.stderr)
                return 1
            return 0
        for name in current.keys() - fresh.keys():
            (PROTO_DIR / name).unlink()
        for name, text in fresh.items():
            (PROTO_DIR / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"生成了 {len(fresh)} 个文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
