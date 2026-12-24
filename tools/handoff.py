"""Assemble a local stage snapshot from tracked text and reviewed evidence files."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["AGENTS.md", "PROJECT_PLAN.md", "PROJECT_STATUS.md", "REQUIREMENTS.md",
        "CHANGELOG.md", "README.md", "docs/ARCHITECTURE.md", "requirements.txt", "pytest.ini"]
UNSAFE = re.compile(r"(?i)private[ ]key-----|gh[pousr]_[a-z0-9]{20,}|github[_]pat_|"
                    r"(?:password|token|api_key)\s*[:=]\s*['\x22][^'\x22]{8}|"
                    r":\\Users\\|https?://[^/\s]+:[^/\s]+@")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE)


def query(*args):
    return git(*args).decode("utf-8").strip()


def inspect_text(text):
    if UNSAFE.search(text) or "\0" in text:
        raise ValueError("Review private or unexpected content")
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage")
    parser.add_argument("base", help="previous stage commit")
    parser.add_argument("--evidence", nargs="+", required=True, help="reviewed files under handoff/STAGE")
    parser.add_argument("--doc", action="append", default=[])
    args = parser.parse_args()
    stage = args.stage
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", stage):
        parser.error("Use a stage label like P1_1")
    out = ROOT / "handoff"
    local = out / stage
    if local.resolve() != local:
        raise ValueError("Expected a project-local evidence directory")
    head = query("rev-parse", "HEAD")
    base = query("rev-parse", "--verify", args.base + "^{commit}")
    branch = query("branch", "--show-current")
    status = query("status", "--short", "--branch", "-uall")
    cached = query("rev-parse", "--verify", "origin/main")
    counts = query("rev-list", "--left-right", "--count", "HEAD...origin/main")
    try:
        live = query("ls-remote", "--exit-code", "--heads", "origin", "refs/heads/main").split()[0]
    except subprocess.CalledProcessError:
        live = "UNKNOWN（远端实时查询失败，须复核网络或 SSH 认证）"

    files = {}
    evidence = {}
    summary = f"docs/{stage}_VALIDATION.md"
    manual = f"docs/{stage}_MANUAL.md"
    names = DOCS + [summary, manual] + args.doc
    names += query("ls-tree", "-r", "--name-only", head, "src", "tests", "tools").splitlines()
    for name in sorted(set(names)):
        if name not in DOCS and not re.fullmatch(
                r"docs/[\w.-]+\.md|(?:src|tests|tools)/[\w/]+\.py", name):
            raise ValueError(name)
        data = git("show", f"{head}:{name}")
        inspect_text(data.decode("utf-8"))
        files[name] = data
    for name in args.evidence:
        path = local / name
        if not re.fullmatch(r"(?:[\w -]+/)?[\w -]+\.(?:txt|png|jpg|jpeg)", name):
            raise ValueError(name)
        if path.resolve() != path or path.stat().st_size > 8 << 20:
            raise ValueError(name)
        data = path.read_bytes()
        if path.suffix == ".txt":
            inspect_text(data.decode("utf-8"))
            evidence[name] = data.decode("utf-8").strip()
        files[path.relative_to(ROOT).as_posix()] = data

    if existing := [p for p in (out / f"{stage}_HANDOFF_FOR_GPT.md", out / f"{stage}_EVIDENCE.zip") if p.exists()]:
        raise FileExistsError(f"Keep previous handoff: {existing[0].name}")
    report = files[summary].decode("utf-8")
    report += "\n\n## 本次运行原文（逐文件摘入，原始字节见 ZIP）\n"
    for name, output in evidence.items():
        report += f"\n\n### {name}\n\n~~~text\n{output}\n~~~\n"
    report += "\n## 人工验收附录\n\n" + files[manual].decode("utf-8")
    report += "\n\n## C. Git 快照\n\n"
    report += f"分支 {branch}，本次基线 {base}。完整 HEAD 为 {head}。\n\n"
    report += f"本地缓存 origin/main 为 {cached}。本地领先和落后数为 {counts}。\n\n"
    report += f"实时 git ls-remote --heads origin refs/heads/main 返回 {live}。\n\n"
    if "push.txt" in evidence and head == live == cached:
        report += "本次正常推送已核实，HEAD、本地跟踪引用和 GitHub main 一致。推送摘要见 push.txt。\n\n"
    else:
        report += "本次推送结果未确认，请核查实际推送证据和远端状态。\n\n"
    report += "工作区、阶段提交与实际变更文件如下。被忽略的交接包独立交付。\n\n~~~text\n"
    report += status + "\n" + query("log", "--reverse", "--format=%H %s", base + ".." + head)
    report += "\n" + query("diff", "--name-status", base, head) + "\n~~~\n"
    if query("rev-parse", "HEAD") != head or query("status", "-sb", "-uall") != status:
        raise RuntimeError("Repository changed during packaging")
    inspect_text(report)
    md = out / f"{stage}_HANDOFF_FOR_GPT.md"
    archive = out / f"{stage}_EVIDENCE.zip"
    files[md.relative_to(ROOT).as_posix()] = report.encode("utf-8")
    index = [f"# {stage} · MANIFEST", "", f"HEAD = {head}", "",
             "仓库文件直接读取上述提交。handoff/ 下为外部运行证据及本次交接快照，"
             "取证版本和归属据验收记录、运行日志及 Git 提交列表判断。清单自身不参与自校验。",
             "", "| 项目相对路径 | 字节 | SHA-256 |", "| --- | ---: | --- |"]
    for name, data in sorted(files.items()):
        index.append(f"| {name} | {len(data)} | {hashlib.sha256(data).hexdigest()} |")
    files["MANIFEST.md"] = ("\n".join(index) + "\n").encode("utf-8")
    with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
        for name, data in files.items():
            bundle.writestr(name, data)
    with ZipFile(archive) as check:
        assert check.testzip() is None and set(check.namelist()) == set(files)
        for name, data in files.items():
            assert check.read(name) == data
    with md.open("xb") as f:
        f.write(report.encode("utf-8"))
    print(head, "remote matches:", head == live, "verified files:", len(files))


if __name__ == "__main__":
    main()
