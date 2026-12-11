"""一次性：把旧站（Hugo 生成）要导入的文件下到 _src/_old/：所有 HTML 页面和 Hugo 缩放好的 3000px 照片。

旧站仓库很大（原图约 280 MB），直接克隆太慢；新站的大图长边只要 2400，用 Hugo 的 3000px 版本就够了。
文件清单取自旧站最后一次提交（git ls-tree），从 raw.githubusercontent.com 并行下载，已下好的跳过。

用法：python _src/fetch_old.py [提交，默认 HEAD]
"""
import concurrent.futures as cf
import pathlib
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_src" / "_old"
REPO = "xiexianghua/xiexianghua.github.io"


def wanted(commit):
    names = subprocess.run(
        ["git", "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", commit],
        cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout.splitlines()
    return [n for n in names if n.endswith(".html") or "_3000x0_" in n]


def fetch(commit, name):
    dest = OUT / name
    if dest.exists() and dest.stat().st_size > 0:
        return name, "skip"
    url = f"https://raw.githubusercontent.com/{REPO}/{commit}/{urllib.parse.quote(name)}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 16):
                    f.write(chunk)
            tmp.replace(dest)
            return name, "ok"
        except OSError as e:
            err = e
    return name, f"FAILED {err}"


def main():
    commit = subprocess.run(["git", "rev-parse", sys.argv[1] if len(sys.argv) > 1 else "HEAD"],
                            cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    names = wanted(commit)
    print(f"{len(names)} 个文件，提交 {commit[:7]}", flush=True)
    failed = 0
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for k, (name, status) in enumerate(pool.map(lambda n: fetch(commit, n), names), 1):
            if status.startswith("FAILED"):
                failed += 1
                print(f"{name}: {status}", flush=True)
            elif k % 20 == 0:
                print(f"{k}/{len(names)}", flush=True)
    print("完成" if not failed else f"{failed} 个失败，再跑一次会只补这些", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
